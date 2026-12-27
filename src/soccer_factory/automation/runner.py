"""Automatic prediction, immutable decisions, settlement and reporting."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import sports_model
from .calibration import (
    COMBO_MARKETS,
    Calibration,
    compatible_version,
    frozen_observations,
    frozen_raw_probability,
    merge_observations,
)
from .calibration import VERSION as CALIBRATION_VERSION
from .espn import EspnData, add_history, discover, raw_paths
from .model import (
    MODEL_STATUS,
    MODEL_VERSION,
    benchmark,
    calibration_observations,
    combo_forecasts,
    forecast,
    outcome,
    pick,
)
from .source import (
    DEFAULT_LEAGUES,
    ESPN_API_ROOT,
    SAST,
    Client,
    Final,
    Fixture,
    League,
    Snapshot,
    SourceError,
    espn_url,
    filter_leagues,
    league_from_path,
    parse_espn,
    team_matches,
)
from .sports import SPORTS, league_sport, requested_sports, sport_label

STATE_VERSION = 1
DEFAULT_STATE = Path("data/automation/ledger.json")
DEFAULT_OUTPUT = Path("data/automation/reports")
DEFAULT_PICKS_DIR = Path("data")
DEFAULT_FREEZE_BEFORE_MINUTES = 60
PICKS_PATTERN = "PICKS_????-??-??.txt"
PICKS_RESET_NOTE = "Only decisions from the current ESPN model are published; an empty ledger is not backfilled from old files."


def utc_text(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def local_text(value: datetime) -> str:
    return value.astimezone(SAST).strftime("%Y-%m-%d %H:%M SAST")


def _freeze_window(minutes: int) -> str:
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


def atomic_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def _prior_dynamic_soccer_label(value: object) -> bool:
    if not isinstance(value, str):
        return False
    return value.startswith("soccer-dynamic-") or bool(re.fullmatch(r"soccer-dc-[A-Za-z]\d+\.[1-9]\d*", value))


def load_state(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": STATE_VERSION, "fixtures": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != STATE_VERSION or not isinstance(data.get("fixtures"), dict):
        raise ValueError(f"invalid prediction ledger: {path}")
    if "ticket_days" in data and (not isinstance(data["ticket_days"], dict) or any(not isinstance(value, dict) for value in data["ticket_days"].values())):
        raise ValueError(f"invalid auto-ticket scan evidence: {path}")
    required = {"league", "fixture_id", "home", "away", "kickoff_utc", "market", "selection", "probability", "baseline", "result"}
    for key, record in list(data["fixtures"].items()):
        if not isinstance(record, dict) or not required.issubset(record) or key != f"{record['league']}:{record['fixture_id']}":
            raise ValueError(f"invalid prediction ledger record: {key}")
        sport = record.get("sport") or league_sport(record["league"])
        if not record["league"].startswith("espn:"):
            del data["fixtures"][key]
            continue
        if sport == "soccer" and record.get("model_version") != MODEL_VERSION:
            if not (_prior_dynamic_soccer_label(record.get("model_version")) and isinstance(record.get("form"), dict) and isinstance(record.get("selection_evidence"), dict)):
                del data["fixtures"][key]
                continue
            record["model_version"] = MODEL_VERSION
        if sport in SPORTS and str(record.get("model_version", "")).startswith("espn-winner-"):
            record["model_version"] = sports_model.MODEL_VERSION
        calibration = record.get("calibration")
        if isinstance(calibration, dict) and compatible_version(calibration.get("version")):
            calibration["version"] = CALIBRATION_VERSION
    if isinstance(data.get("calibration"), dict):
        summary = data["calibration"]
        if compatible_version(summary.get("version")):
            summary["version"] = CALIBRATION_VERSION
        scopes = summary.get("scopes", {})
        scopes = scopes if isinstance(scopes, dict) else {}
        dynamic = any(key.startswith(("soccer:1x2_over25", "soccer:1x2_btts")) for key in scopes if isinstance(key, str))
        if not any(isinstance(key, str) and key.startswith("soccer:") for key in scopes):
            summary.pop("soccer_model_version", None)
        elif summary.get("soccer_model_version") != MODEL_VERSION:
            if dynamic:
                summary["soccer_model_version"] = MODEL_VERSION
            else:
                summary["scopes"] = {key: value for key, value in scopes.items() if not key.startswith("soccer:")}
                summary.pop("soccer_model_version", None)
        if summary.get("soccer_model_version") != MODEL_VERSION and isinstance(summary.get("restored_scopes"), list):
            summary["restored_scopes"] = [key for key in summary["restored_scopes"] if not key.startswith("soccer:")]
    if isinstance(data.get("ticket_days"), dict):
        tickets = {}
        for key, value in data["ticket_days"].items():
            if not value.get("sports") or "soccer" not in value["sports"] or value.get("soccer_model_version") == MODEL_VERSION:
                tickets[key] = value
            elif _prior_dynamic_soccer_label(value.get("soccer_model_version")):
                value["soccer_model_version"] = MODEL_VERSION
                tickets[key] = value
        data["ticket_days"] = tickets
    return data


class FixtureClient:
    """Serve offline ESPN-shaped events through the same discovery and history path."""

    def __init__(self, directory: Path, now: datetime):
        path = directory / "events.json"
        self.events = []
        self.finals = {}
        self.now = now
        self.error = None
        if not path.exists():
            self.error = f"missing ESPN fixture snapshot: {path}"
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            self.error = f"invalid ESPN fixture snapshot: {path}: {exc}"
            return
        if not isinstance(data, dict) or not isinstance(data.get("events"), list):
            self.error = f"ESPN fixture snapshot has no events array: {path}"
            return
        self.events = data["events"]
        self.finals = {str(event.get("id")): event for event in data.get("finals", []) if isinstance(event, dict)}

    def get(self, url: str) -> Snapshot:
        if self.error:
            raise SourceError(self.error)
        if urlparse(url).hostname not in {"site.api.espn.com", "site.web.api.espn.com"}:
            raise SourceError("only ESPN scoreboard endpoints are supported")
        value = parse_qs(urlparse(url).query).get("dates", [""])[0]
        sport = "nba" if "/basketball/nba/" in url else "nfl" if "/football/nfl/" in url else "soccer"
        events = []
        for event in self.events:
            if not isinstance(event, dict) or event.get("sport", "soccer") != sport:
                continue
            raw = event.get("date") or (event.get("competitions") or [{}])[0].get("date")
            try:
                kickoff = datetime.fromisoformat(raw)
            except (TypeError, ValueError):
                continue
            day = kickoff.astimezone(SAST).date()
            if len(value) == 8 and day.strftime("%Y%m%d") != value or len(value) == 6 and day.strftime("%Y%m") != value:
                continue
            final = self.finals.get(str(event.get("id")))
            if final and self.now >= kickoff + timedelta(hours=2):
                event = final
            events.append(event)
        content = json.dumps({"events": events}, separators=(",", ":")).encode()
        return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())


def _espn(day: date, mode: str, fixture_dir: Path | None, client: Client | None, as_of: datetime, sport: str = "soccer") -> list[Final]:
    url = espn_url(day, sport)
    if client is None:
        client = FixtureClient(fixture_dir, as_of) if mode == "fixture" and fixture_dir else Client()
    snapshot = client.get(url)
    try:
        payload = json.loads(snapshot.content)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SourceError(f"ESPN {sport} scoreboard {day}: invalid JSON") from exc
    return parse_espn(payload, day, snapshot.url, sport)


def _record(fixture: Fixture, league: League, selection, value, snapshot: Snapshot, now: datetime, freeze_before_minutes: int = DEFAULT_FREEZE_BEFORE_MINUTES) -> dict:
    if fixture.kickoff is None:
        raise ValueError("cannot freeze a fixture with no kickoff")
    deadline = fixture.kickoff - timedelta(minutes=freeze_before_minutes)
    record = {
        "league": fixture.league,
        "league_name": league.name,
        "league_path": league.path,
        "fixture_id": fixture.fixture_id,
        "home": fixture.home,
        "away": fixture.away,
        "kickoff_utc": utc_text(fixture.kickoff),
        "original_kickoff_utc": utc_text(fixture.kickoff),
        "kickoff_sast": local_text(fixture.kickoff),
        "kickoff_confidence": fixture.kickoff_confidence,
        "neutral_site": fixture.neutral_site,
        "issued_at": utc_text(now),
        "feature_cutoff": utc_text(now),
        "freeze_before_minutes": freeze_before_minutes,
        "freeze_deadline_utc": utc_text(deadline),
        "freeze_deadline_sast": local_text(deadline),
        "model_version": sports_model.MODEL_VERSION if league_sport(league.key) != "soccer" else MODEL_VERSION,
        "model_status": sports_model.MODEL_STATUS if league_sport(league.key) != "soccer" else MODEL_STATUS,
        "sport": league_sport(league.key),
        "source_url": fixture.source_url,
        "snapshot_url": snapshot.url,
        "snapshot_sha256": snapshot.sha256,
        "snapshot_transport": snapshot.transport,
        "source_observed_at": utc_text(snapshot.fetched_at),
        "market": selection.market,
        "selection": selection.selection,
        "probability": round(selection.probability, 6),
        "raw_probability": round(selection.raw_probability if selection.raw_probability is not None else selection.probability, 6),
        "baseline": round(selection.baseline, 6),
        "edge": round(selection.edge, 6),
        "reasons": selection.reasons,
        "probabilities": value.probabilities,
        "raw_probabilities": value.raw_probabilities or value.probabilities,
        "calibration": selection.calibration,
        "history": {"league": value.league_games, "home_venue": value.home_venue_games, "away_venue": value.away_venue_games},
        "result": "pending",
        "score": None,
        "settled_at": None,
        "settlement_source": None,
    }
    if getattr(value, "form", None) is not None:
        record["form"] = value.form
        record["base_probabilities"] = value.base_probabilities
    if getattr(selection, "selection_evidence", None) is not None:
        record["selection_evidence"] = selection.selection_evidence
    return record


def _same_fixture(record: dict, fixture: Fixture) -> bool:
    return team_matches(record["home"], fixture.home) and team_matches(record["away"], fixture.away)


def _no_prediction(league: League, fixture: Fixture, reason: str) -> dict:
    return {"league": league.key, "league_name": league.name, "sport": league_sport(league.key), "day": fixture.day.isoformat(), "home": fixture.home, "away": fixture.away, "reason": reason}


def _same_final(record: dict, final: Final) -> bool:
    return team_matches(record["home"], final.home, final.home_aliases) and team_matches(record["away"], final.away, final.away_aliases)


def _same_event_identity(record: dict, league: str, home: str, away: str, kickoff: datetime | None) -> bool:
    if not str(record.get("league", "")).startswith("espn:") or not league.startswith("espn:") or record.get("league") != league:
        return False
    if league_sport(record.get("league", "")) != league_sport(league):
        return False
    if not team_matches(record["home"], home) or not team_matches(record["away"], away) or not kickoff or not record.get("kickoff_utc"):
        return False
    try:
        stored = datetime.fromisoformat(record["kickoff_utc"])
        return stored.tzinfo is not None and abs((stored - kickoff).total_seconds()) <= 15 * 60
    except (TypeError, ValueError):
        return False


def _same_event_match(record: dict, fixture: Fixture) -> bool:
    return _same_event_identity(record, fixture.league, fixture.home, fixture.away, fixture.kickoff)


def _schedule_update(record: dict, fixture: Fixture, now: datetime) -> None:
    if not fixture.kickoff or record.get("result") not in {"pending", "hold"}:
        return
    new_kickoff = utc_text(fixture.kickoff)
    if record.get("kickoff_utc") != new_kickoff:
        record.setdefault("schedule_changes", []).append({"from": record.get("kickoff_utc"), "to": new_kickoff, "observed_at": utc_text(now)})
        record["kickoff_utc"] = new_kickoff
        record["kickoff_sast"] = local_text(fixture.kickoff)
        record["kickoff_confidence"] = fixture.kickoff_confidence
        if isinstance(record.get("freeze_before_minutes"), int):
            deadline = fixture.kickoff - timedelta(minutes=record["freeze_before_minutes"])
            record["freeze_deadline_utc"] = utc_text(deadline)
            record["freeze_deadline_sast"] = local_text(deadline)
        record["result"] = "pending"
        record.pop("hold_reason", None)


def _grade(record: dict, score: tuple[int, int], source: str, now: datetime) -> None:
    if record.get("result") in {"win", "loss", "void"}:
        return
    actual = sports_model.winner_outcome(record["selection"], score) if record["market"] == "winner" else outcome(record["market"], record["selection"], score)
    record.update(result="win" if actual else "loss", score=list(score), settled_at=utc_text(now), settlement_source=source)
    record.pop("hold_reason", None)


def _void(record: dict, reason: str, source: str, now: datetime) -> None:
    if record.get("result") in {"win", "loss", "void"}:
        return
    record.update(result="void", score=None, settled_at=utc_text(now), settlement_source=source, hold_reason=reason)


def _postponed(record: dict, source: str) -> None:
    if record.get("result") not in {"win", "loss", "void"}:
        record.update(result="hold", hold_reason=f"{source} explicitly reports postponed; waiting for reschedule")


def _hold(record: dict, reason: str) -> None:
    if record.get("result") not in {"win", "loss", "void"}:
        record.update(result="hold", hold_reason=reason)


def _metrics(state: dict) -> dict:
    records = list(state["fixtures"].values())
    def aggregate(rows: list[dict]) -> dict:
        counts = Counter(row.get("result", "pending") for row in rows)
        settled = [row for row in rows if row.get("result") in {"win", "loss"}]
        wins = sum(row["result"] == "win" for row in settled)
        model = sum((row["probability"] - int(row["result"] == "win")) ** 2 for row in settled)
        raw_values = [frozen_raw_probability(row) for row in settled]
        raw = sum((value - int(row["result"] == "win")) ** 2 for row, value in zip(settled, raw_values) if value is not None)
        baseline = sum((row["baseline"] - int(row["result"] == "win")) ** 2 for row in settled)
        return {"issued": len(rows), "pending": counts["pending"] + counts["hold"], "won": wins, "lost": len(settled) - wins, "void": counts["void"], "hit_rate": round(wins / len(settled), 4) if settled else None, "model_brier": round(model / len(settled), 5) if settled else None, "calibrated_model_brier": round(model / len(settled), 5) if settled else None, "raw_model_brier": round(raw / len(settled), 5) if settled and all(value is not None for value in raw_values) else None, "baseline_brier": round(baseline / len(settled), 5) if settled else None, "verdict": "insufficient_sample" if len(settled) < 30 else "model_better" if model < baseline else "baseline_better" if baseline < model else "tie"}
    by_league = defaultdict(list)
    by_market = defaultdict(list)
    by_sport = defaultdict(list)
    for row in records:
        by_league[row["league"]].append(row)
        by_market[row["market"]].append(row)
        by_sport[row.get("sport") or league_sport(row["league"])].append(row)
    return {"overall": aggregate(records), "by_league": {key: aggregate(rows) for key, rows in sorted(by_league.items())}, "by_market": {key: aggregate(rows) for key, rows in sorted(by_market.items())}, "by_sport": {key: aggregate(rows) for key, rows in sorted(by_sport.items())}}


def _pick_label(row: dict) -> str:
    market, selection = row["market"], row["selection"]
    if market == "winner":
        if selection == "home":
            return f"Match winner: {row['home']}"
        if selection == "away":
            return f"Match winner: {row['away']}"
        return "Match winner: draw"
    if market == "1x2":
        return {"1": f"{row['home']} to win", "X": "Draw", "2": f"{row['away']} to win"}.get(selection, selection)
    if market == "double_chance":
        return {"1X": f"{row['home']} or draw", "X2": f"{row['away']} or draw", "12": f"{row['home']} or {row['away']} (no draw)"}.get(selection, selection)
    if market == "over25":
        return "Over 2.5 goals (3 or more)" if selection == "Over 2.5" else "Under 2.5 goals (0–2)"
    if market == "btts":
        return "Both teams to score: yes" if selection == "Yes" else "Both teams to score: no"
    if market in {"1x2_over25", "1x2_btts"}:
        from .model import combo_parts
        result, leg = combo_parts(market, selection)
        result_label = {"1": f"{row['home']} to win", "X": "Draw", "2": f"{row['away']} to win"}[result]
        leg_label = ("Over 2.5 goals" if leg == "Over 2.5" else "Under 2.5 goals") if market == "1x2_over25" else ("BTTS Yes" if leg == "Yes" else "BTTS No")
        return f"{result_label} + {leg_label}"
    return f"{market}: {selection}"


def _edge(row: dict) -> float:
    return row.get("edge", row["probability"] - row["baseline"])


def _group_picks(rows: list[dict]) -> dict[date, dict[str, list[dict]]]:
    grouped = defaultdict(lambda: defaultdict(list))
    for row in rows:
        kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST)
        sport = row.get("sport") or league_sport(row["league"])
        grouped[kickoff.date()][sport].append(row)
    for sports in grouped.values():
        for picks in sports.values():
            picks.sort(key=lambda row: (row["kickoff_utc"], row.get("league_name", row["league"]), row["home"], row["away"]))
    return dict(sorted(grouped.items()))


def _plain_picks(rows: list[dict], day: date, now: str, status: str | None = None) -> str:
    rows = _ticket_unique(rows)
    lines = ["321 SPORTS PICKS", f"Kickoff date: {day.strftime('%A %d %B %Y')} (SAST)", f"Generated: {now}", "", "FROZEN PICKS", ""]
    if not rows:
        lines.append({"unavailable": "UNAVAILABLE — source coverage failed; no-pick not established.", "not_scanned": "NO FROZEN PICKS — no prediction scan was run for this date."}.get(status, "No qualifying picks for this date."))
    for sport, picks in _ticket_sports(rows).items():
        lines.extend([sport_label(sport).upper(), "-"])
        if sport in SPORTS:
            lines.append("EXPERIMENTAL — probability feedback active; not independently validated on live outcomes." if any((row.get("calibration") or {}).get("applied") for row in picks) else "EXPERIMENTAL — not calibrated or validated on live outcomes.")
        for row in picks:
            kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).strftime("%H:%M")
            edge = _edge(row) * 100
            lines.append(f"{kickoff} SAST | {row.get('league_name', row['league'])} | {row['home']} vs {row['away']} | {_pick_label(row)} | Model {row['probability']:.1%} | Baseline {row['baseline']:.1%} | Edge {edge:+.1f} pp | {row.get('result', 'pending')}")
        lines.append("")
    lines.extend(["Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "No bookmaker odds, staking or ROI. Soccer is regulation only; NBA and NFL winners include overtime."])
    return "\n".join(lines).rstrip() + "\n"


def _ticket_day(row: dict) -> date:
    return datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST).date()


def _ticket_unique(rows: list[dict]) -> list[dict]:
    unique = []
    for row in sorted(rows, key=lambda item: (item.get("issued_at") or "", item.get("league", ""), item.get("fixture_id", ""))):
        if any(existing["league"] == row["league"] and existing["fixture_id"] == row["fixture_id"] or _same_event_identity(existing, row["league"], row["home"], row["away"], datetime.fromisoformat(row["kickoff_utc"])) for existing in unique):
            continue
        unique.append(row)
    return unique


def _ticket_sports(rows: list[dict]) -> dict[str, list[dict]]:
    grouped = defaultdict(list)
    for row in _ticket_unique(rows):
        grouped[row.get("sport") or league_sport(row["league"])].append(row)
    for picks in grouped.values():
        picks.sort(key=lambda row: (row["kickoff_utc"], row.get("league_name", row["league"]), row["home"], row["away"], row["fixture_id"]))
    return dict(sorted(grouped.items()))


def _ticket_scope(report: dict, rows: list[dict] | None = None) -> str:
    if rows:
        sports = list(_ticket_sports(rows))
        leagues = "published frozen picks"
    else:
        sports = report.get("sports") or ["soccer"]
        leagues = report.get("league_filter") or "all"
    labels = [sport_label(sport) for sport in sports]
    return f"Scope: {', '.join(labels)} | leagues: {leagues}"


def _ticket_counts(rows: list[dict]) -> dict:
    counts = Counter(row.get("result", "pending") for row in rows)
    return {"picks": len(rows), "pending": counts["pending"], "held": counts["hold"], "won": counts["win"], "lost": counts["loss"], "void": counts["void"]}


def _combo_note(rows: list[dict]) -> str | None:
    soccer = [row for row in rows if (row.get("sport") or league_sport(row["league"])) == "soccer"]
    if not soccer:
        return None
    prefix = "Combo markets evaluated: 1X2 + Over/Under 2.5 and 1X2 + BTTS."
    selected = sum(row.get("market") in COMBO_MARKETS for row in soccer)
    if selected:
        return f"{prefix} Frozen combo picks: {selected}."
    forecasts = [item for row in soccer for item in (row.get("selection_evidence") or {}).get("combo_forecasts", []) if isinstance(item, dict)]
    candidates = [item for row in soccer for item in (row.get("selection_evidence") or {}).get("combo_candidates", []) if isinstance(item, dict)]
    if not forecasts and not candidates:
        return f"{prefix} Historical combo evidence is unavailable for these picks."
    qualifying = sum(bool(item.get("qualifies")) for item in forecasts) if forecasts else len(candidates)
    if qualifying:
        return f"{prefix} {qualifying} qualifying combo candidate(s) were evaluated; the higher-ranked frozen selection is shown (one market per fixture)."
    return f"{prefix} None met the gates for these soccer fixtures (45% probability and 8 pp edge, with component support)."


def _ticket_stamp(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return local_text(datetime.fromisoformat(value))
    except (TypeError, ValueError):
        return None


def _ticket_line(row: dict) -> str:
    kickoff = datetime.fromisoformat(row["kickoff_utc"]).astimezone(SAST)
    original = row.get("original_kickoff_utc")
    moved = bool(original and original != row["kickoff_utc"])
    time = kickoff.strftime("%H:%M") + (f" ({kickoff:%Y-%m-%d})" if moved else "")
    status = {"win": "WON", "loss": "LOST", "hold": "HELD", "void": "VOID", "pending": "PENDING"}.get(row.get("result", "pending"), str(row.get("result", "pending")).upper())
    line = f"{time} SAST | {row.get('league_name', row['league'])} | {row['home']} vs {row['away']} | {_pick_label(row)} | Model {row['probability']:.1%} | Baseline {row['baseline']:.1%} | Edge {_edge(row) * 100:+.1f} pp | {status}"
    if row.get("score") is not None:
        line += f" | score {'–'.join(map(str, row['score']))}"
    if row.get("settlement_source"):
        line += f" | {row['settlement_source']}"
    if row.get("hold_reason"):
        line += f" | {row['hold_reason']}"
    if moved:
        line += f" | rescheduled from {_ticket_stamp(original)}"
    line += f" | ID {row['league']}:{row['fixture_id']}"
    calibration = row.get("calibration") or {}
    if calibration.get("applied") and row.get("raw_probability") is not None:
        line += f" | raw {row['raw_probability']:.1%}; calibration {calibration.get('adjustment_pp', 0):+.1f} pp"
    return line


def _calibration_lines(report: dict) -> list[str]:
    calibration = report.get("calibration", {})
    if not calibration:
        return []
    lines = [f"Full-band reliability: 0–100% in {calibration.get('band_width', 10)}-point anchors; {calibration.get('minimum_fixtures', 20)} distinct fixtures and {calibration.get('minimum_bin_observations', 10)} observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank."]
    for scope, data in calibration.get("scopes", {}).items():
        sources = data.get("sources", {})
        restored = " | restored from prior ledger calibration" if data.get("restored") else ""
        markets = data.get("market_counts")
        market_text = " | markets: " + ", ".join(f"{key} {count}" for key, count in markets.items()) if markets and scope == "soccer:all" else ""
        lines.append(f"{scope}: {data['status']} | {data['fixtures']} fixtures, {data['observations']} selection-outcome observations | frozen {sources.get('frozen', 0)}, walk-forward {sources.get('walk_forward', 0)}{market_text}{restored}")
        bands = data.get("bins", [])
        for start in range(0, len(bands), 4):
            parts = []
            for item in bands[start:start + 4]:
                label = f"{item['label']}%"
                if item["n"]:
                    text = f"{label} {item['wins']}/{item['n']} ({item['win_rate']:.1%} observed)"
                else:
                    text = f"{label} n=0"
                if item.get("mean_probability") is not None and item.get("observed_error_pp") is not None:
                    text += f", mean raw {item['mean_probability']:.1%}, gap {item['observed_error_pp']:+.1f} pp"
                if item.get("calibrated") is not None:
                    adjustment = item.get("adjustment_pp")
                    if adjustment is None:
                        adjustment = (item["calibrated"] - item["label"] / 100) * 100
                    observed_rank = item.get("observed_rank") or "—"
                    calibrated_rank = item.get("calibrated_rank") or "—"
                    text += f" → {item['calibrated']:.1%} ({adjustment:+.1f} pp; obs rank {observed_rank}, adj rank {calibrated_rank})"
                elif item["n"]:
                    text += "; raw (insufficient band evidence)"
                else:
                    text += "; raw"
                parts.append(text)
            if parts:
                lines.append("  Bands: " + "; ".join(parts))
        ece, maximum = data.get("expected_calibration_error"), data.get("max_calibration_error")
        if ece is not None:
            suffix = f" | max direct-band gap: {maximum * 100:.1f} pp" if maximum is not None else ""
            lines.append(f"  Full-band ECE (descriptive): {ece * 100:.1f} pp{suffix} | supported bands: {data.get('supported_bands', 0)}/{len(bands)}.")
        comparisons = [row for row in data.get("band_comparisons", []) if row.get("status") == "observed"]
        if comparisons:
            details = []
            for row in comparisons:
                observed = ">" if row["direction"] == "lower_wins_more" else "<" if row["direction"] == "lower_wins_less" else "="
                calibrated_direction = row.get("calibrated_direction") or ("lower_more" if row.get("calibrated_difference_pp", 0) > 0 else "lower_less" if row.get("calibrated_difference_pp", 0) < 0 else "equal")
                adjusted = ">" if calibrated_direction == "lower_more" else "<" if calibrated_direction == "lower_less" else "="
                details.append(f"{row['lower_label']}% {observed} {row['higher_label']}% observed ({row['observed_difference_pp']:+.1f} pp); {adjusted} adjusted ({row.get('calibrated_difference_pp', 0):+.1f} pp)")
            for start in range(0, len(details), 3):
                lines.append("  Adjacent ranks: " + "; ".join(details[start:start + 3]))
        else:
            lines.append("  Adjacent ranks: insufficient direct evidence to compare bands.")
        if data.get("pairwise_comparisons"):
            lines.append(f"  Pairwise comparisons: {data.get('eligible_pair_count', 0)}/{len(data['pairwise_comparisons'])} eligible; full list in latest.json.")
        inversions = data.get("rank_inversions", [])
        if inversions:
            details = [f"{row['lower_label']}% {row['lower']['win_rate']:.1%} > {row['higher_label']}% {row['higher']['win_rate']:.1%} ({row['observed_difference_pp']:+.1f} pp; adjusted {row['calibrated_lower']:.1%} vs {row['calibrated_higher']:.1%})" for row in inversions]
            for start in range(0, len(details), 3):
                lines.append("  Observed rank inversions (all pairs): " + "; ".join(details[start:start + 3]))
        elif data.get("eligible_pair_count"):
            lines.append("  Observed rank inversions (all pairs): none among eligible bands.")
        calibrated_only = [row for row in data.get("calibrated_rank_inversions", []) if not row.get("rank_inversion")]
        if calibrated_only:
            details = [f"{row['lower_label']}% {row['calibrated_lower']:.1%} > {row['higher_label']}% {row['calibrated_higher']:.1%}" for row in calibrated_only]
            for start in range(0, len(details), 3):
                lines.append("  Adjusted-only rank inversions: " + "; ".join(details[start:start + 3]))
    return lines


def _ticket_coverage(report: dict) -> list[str]:
    issues = list(report.get("errors", []))
    issues.extend(warning for warning in report.get("warnings", []) if "historical scoreboards unavailable" in warning or "league discovery unavailable" in warning)
    return list(dict.fromkeys(issues))


def _ticket_reasons(report: dict, day: date) -> dict[str, int]:
    rows = report.get("no_predictions", [])
    reasons = [row.get("reason", "unknown") for row in rows if not row.get("day") or row["day"] == day.isoformat()]
    return dict(Counter(reasons))


def _auto_ticket(rows: list[dict], day: date, report: dict, empty: dict | None = None, provenance: str | None = None, *, footer: bool = True) -> str:
    rows = _ticket_unique(rows)
    counts = _ticket_counts(rows)
    issues = _ticket_coverage(report) if not rows and not empty and report.get("action") != "settle" else []
    scope = {"sports": empty.get("sports"), "league_filter": empty.get("league_filter")} if empty and not rows else report
    lines = [f"=== {day.isoformat()} ===", f"Kickoff date: {day.strftime('%A %d %B %Y')} (SAST, UTC+02:00)", _ticket_scope(scope, rows)]
    if rows:
        lines.extend(["Status: FROZEN PICKS", f"Frozen picks: {counts['picks']} | pending {counts['pending']} | held {counts['held']} | won {counts['won']} | lost {counts['lost']} | void {counts['void']}"])
        stamps = sorted({row["issued_at"] for row in rows if row.get("issued_at")})
        if stamps:
            lines.append(f"Decision frozen at: {_ticket_stamp(stamps[0]) or stamps[0]}")
            if len(stamps) > 1:
                latest = _ticket_stamp(stamps[-1]) or stamps[-1]
                lines.append(f"Latest selection frozen at: {latest}")
        else:
            lines.append("Decision frozen at: unavailable; no timestamp was inferred.")
    elif empty:
        lines.extend(["Status: NO PICKS — no qualifying pre-match picks in the recorded scan", f"No-pick scan recorded at: {_ticket_stamp(empty.get('scanned_at')) or empty.get('scanned_at') or 'unknown'}", "Current scan diagnostics are in latest.txt; this date retains the prior successful no-pick scan."])
    elif issues:
        lines.append("Status: UNAVAILABLE — source coverage failed; this is not a no-pick decision.")
    elif report.get("action") == "settle":
        lines.append("Status: NO FROZEN PICKS — settlement-only scan; no prediction scan was run.")
    elif report.get("as_of") and day < datetime.fromisoformat(report["as_of"]).astimezone(SAST).date():
        lines.append("Status: NO FROZEN PICKS — past date; predictions are never issued retroactively.")
    else:
        lines.append("Status: NO PICKS — no qualifying pre-match picks in this scan.")
    if provenance:
        lines.append(f"Evidence: {provenance}")
    if issues:
        lines.append("Coverage: " + "; ".join(issues))
    lines.extend(["", "FROZEN PICKS" if rows else "NO PICK DETAILS", ""])
    if rows:
        for sport, picks in _ticket_sports(rows).items():
            lines.extend([sport_label(sport).upper(), "-"])
            if sport in SPORTS:
                lines.append("EXPERIMENTAL — probability feedback active; not independently validated on live outcomes." if any((row.get("calibration") or {}).get("applied") for row in picks) else "EXPERIMENTAL — not calibrated or validated on live outcomes.")
            else:
                lines.append("Soccer model: not proven optimal.")
                note = _combo_note(picks)
                if note:
                    lines.append(note)
            lines.extend(_ticket_line(row) for row in picks)
            lines.append("")
    else:
        reasons = (empty or {}).get("reasons") or _ticket_reasons(report, day)
        if reasons:
            for reason, count in reasons.items():
                lines.append(f"- {reason} ({count})")
        elif not issues and report.get("action") != "settle":
            lines.append("No qualifying fixture was found in the requested scope; a later scan may discover new pre-match fixtures.")
        lines.append("")
    if footer:
        lines.extend(["Decision evidence: data/automation/ledger.json (fixture ID, selection, model, baseline, edge and issue timestamp).", "Frozen selections never rotate; empty or failed scans do not cancel published picks. Grades refresh from the ledger.", "Filters affect new scans; previously frozen picks stay visible. New distinct fixtures may be added before the freeze cutoff; existing decisions never change.", "Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "Status legend: pending = no final; held = source disagreement or ambiguity; void = explicit cancellation/abandonment; won/lost = graded.", "No bookmaker odds, staking or ROI. Soccer is regulation only; NBA and NFL winners include overtime."])
    return "\n".join(lines).rstrip() + "\n"


def _report_picks_files(report: dict) -> list[str]:
    paths = report.get("picks_files") or [ticket["file"] for ticket in report.get("tickets", [])]
    if not paths and report.get("picks_file"):
        paths = [report["picks_file"]]
    return list(dict.fromkeys(paths))


def _plain_latest(report: dict) -> str:
    lines = ["321 SPORTS AUTOMATION REPORT", "=" * 28, f"Run: {report['as_of_sast']} | {report['action']} | {report['mode']} | horizon {report['days']} day(s)", _ticket_scope(report)]
    if report.get("provenance"):
        lines.append(f"Evidence: {report['provenance']}")
    lines.extend(["", "PICKS FILES", "One human-readable file per SAST kickoff date.", f"New picks freeze at least {_freeze_window(report.get('freeze_before_minutes', DEFAULT_FREEZE_BEFORE_MINUTES))} before kickoff; existing decisions never rotate."])
    lines.extend(_report_picks_files(report))
    for ticket in report.get("tickets", []):
        lines.append(f"{ticket['date']} | {ticket['status']} | {ticket['picks']} frozen pick(s) | {ticket['file']}")
    if not report.get("tickets") and report.get("action") == "benchmark":
        lines.append("Benchmark mode does not issue picks or write picks files.")
    lines.extend(["", "MODEL STATUS"])
    if "soccer" in report.get("sports", ["soccer"]):
        lines.append("Soccer: not proven optimal.")
    if any(sport in report.get("sports", []) for sport in SPORTS):
        active = any(data.get("status") == "active" for scope, data in report.get("calibration", {}).get("scopes", {}).items() if scope.startswith(("nba:", "nfl:")))
        lines.append("NBA/NFL: experimental; probability feedback active, not independently validated on live outcomes." if active else "NBA/NFL: experimental; not calibrated or validated on live outcomes.")
    lines.extend(["", "PROBABILITY CALIBRATION", *(_calibration_lines(report) or ["No reliability observations are available."]), "", "PREDICTIONS"])
    if report.get("predictions"):
        lines.append(f"{len(_ticket_unique(report['predictions']))} frozen pick(s) in this window; selections are listed once in their SAST kickoff-date file.")
    else:
        lines.append("UNAVAILABLE — source coverage failed; no-pick not established." if report.get("errors") else "Benchmark mode does not issue picks." if report.get("action") == "benchmark" else "No qualifying pre-match picks were issued in this window.")
    lines.extend(["", "SETTLEMENT"])
    if report.get("settlements"):
        for row in report["settlements"]:
            score = "–".join(map(str, row["score"])) if row.get("score") is not None else "—"
            lines.append(f"{row['home']} vs {row['away']} | {row['result']} | score {score} | {row.get('settlement_source') or row.get('hold_reason') or 'pending'}")
    else:
        lines.append("No frozen picks were due for settlement.")
    lines.extend(["", "COVERAGE / NO PREDICTION"])
    if report.get("errors"):
        lines.append("CURRENT COVERAGE: UNAVAILABLE — source coverage failed; published frozen picks are retained.")
    discovery = report.get("discovery", {})
    if discovery:
        lines.append(f"Discovered {discovery.get('directory_leagues', 0)} leagues; selected {discovery.get('selected_leagues', 0)}; source {discovery.get('source', 'unknown')}.")
    for row in report.get("coverage", []):
        if row.get("status") == "ok":
            lines.append(f"{row.get('league_name', row['league'])}: {row['fixtures']} fixtures; {row['finished']} finished; {row['scheduled']} scheduled.")
        else:
            lines.append(f"{row.get('league_name', row['league'])}: {row.get('error') or row.get('status', 'unavailable')}.")
    for row in report.get("no_predictions", [])[:50]:
        lines.append(f"{row['home']} vs {row['away']} ({row.get('league_name', row['league'])}): {row['reason']}")
    if len(report.get("no_predictions", [])) > 50:
        lines.append(f"{len(report['no_predictions']) - 50} additional no-prediction entries are in latest.json.")
    for key, title in (("warnings", "WARNINGS"), ("errors", "ERRORS")):
        if report.get(key):
            lines.extend(["", title])
            lines.extend(f"- {item}" for item in report[key])
    lines.extend(["", "ACCURACY"])
    overall = report["metrics"]["overall"]
    lines.append(f"Frozen picks: {overall['issued']} | won {overall['won']} | lost {overall['lost']} | pending/held {overall['pending']} | void {overall['void']}.")
    lines.append(f"Hit rate: {overall['hit_rate'] if overall['hit_rate'] is not None else 'not measured'} | model Brier: {overall['model_brier'] if overall['model_brier'] is not None else 'not measured'} | raw model Brier: {overall.get('raw_model_brier') if overall.get('raw_model_brier') is not None else 'not measured'} | baseline Brier: {overall['baseline_brier'] if overall['baseline_brier'] is not None else 'not measured'} | {overall['verdict']}.")
    if report.get("benchmark"):
        lines.extend(["", "BENCHMARK"])
        for league, data in report["benchmark"].items():
            market = "winner" if "winner" in data else "1x2"
            row = data[market]
            lines.append(f"{league} | {market} | model Brier (calibrated) {row['model_brier'] if row['model_brier'] is not None else 'not measured'} | raw model Brier {row.get('raw_model_brier') if row.get('raw_model_brier') is not None else 'not measured'} | baseline Brier {row['baseline_brier'] if row['baseline_brier'] is not None else 'not measured'} | n={row['n']}")
    lines.extend(["", "No bookmaker odds, staking or ROI. Model probabilities are not guarantees; no sport is claimed optimal."])
    return "\n".join(lines).rstrip() + "\n"


def _ticket_performance(metrics: dict, calibration: dict | None = None) -> str:
    overall = metrics["overall"]
    lines = ["321 AUTO TICKETS PERFORMANCE", "============================", f"Frozen picks: {overall['issued']} | won {overall['won']} | lost {overall['lost']} | pending/held {overall['pending']} | void {overall['void']}", f"Hit rate: {overall['hit_rate'] if overall['hit_rate'] is not None else 'not measured'} | model Brier: {overall['model_brier'] if overall['model_brier'] is not None else 'not measured'} | raw model Brier: {overall.get('raw_model_brier') if overall.get('raw_model_brier') is not None else 'not measured'} | baseline Brier: {overall['baseline_brier'] if overall['baseline_brier'] is not None else 'not measured'}", f"Verdict: {overall['verdict']}. Fewer than 30 comparable observations is insufficient sample."]
    for sport, row in metrics.get("by_sport", {}).items():
        lines.append(f"{sport_label(sport)}: {row['issued']} frozen | won {row['won']} | lost {row['lost']} | pending/held {row['pending']} | void {row['void']}")
    if calibration:
        lines.extend(["", "PROBABILITY CALIBRATION", *_calibration_lines({"calibration": calibration})])
    lines.extend(["", "No bookmaker odds, staking or ROI. This is an analytical record, not a betting or profit claim."])
    return "\n".join(lines) + "\n"


def _write_ticket(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


def _picks_directory(output: Path) -> Path:
    if output.resolve() == DEFAULT_OUTPUT.resolve():
        return DEFAULT_PICKS_DIR
    if output.name == "reports" and output.parent.name == "automation":
        return output.parent.parent
    return output


def _picks_name(day: date) -> str:
    return f"PICKS_{day.isoformat()}.txt"


def _picks_path(output: Path, day: date) -> Path:
    return _picks_directory(output) / _picks_name(day)


def _picks_files(directory: Path) -> list[Path]:
    dated = []
    for path in directory.glob(PICKS_PATTERN):
        try:
            dated.append((date.fromisoformat(path.stem.removeprefix("PICKS_")), path))
        except ValueError:
            continue
    paths = [path for _, path in sorted(dated, reverse=True)]
    undated = directory / "PICKS.txt"
    if undated.exists():
        paths.append(undated)
    return paths


def _picks_label(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.name


def _picks_document(section: str, day: date, count: int, ledger_total: int, freeze_before_minutes: int) -> str:
    lines = ["321 SPORTS PICKS", "================", "One file per SAST kickoff date; this file contains only the date below.", f"File date: {day.isoformat()} (SAST kickoff date)", f"Frozen picks for this date: {count}", f"Freeze policy: new picks close {_freeze_window(freeze_before_minutes)} before kickoff; existing decisions never rotate."]
    if not ledger_total:
        lines.append(PICKS_RESET_NOTE)
    lines.extend(["", section.rstrip(), "", "Decision evidence: data/automation/ledger.json (fixture ID, selection, model, baseline, edge and issue timestamp).", "Frozen selections never rotate; empty or failed scans do not cancel current picks. Grades refresh from the ledger.", "Filters affect new scans; current frozen picks stay visible. New distinct fixtures may be added before the freeze cutoff; existing decisions never change.", "Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "Status legend: pending = no final; held = source disagreement or ambiguity; void = explicit cancellation/abandonment; won/lost = graded.", "No bookmaker odds, staking or ROI. Soccer is regulation only; NBA and NFL winners include overtime."])
    return "\n".join(lines).rstrip() + "\n"


def _dated_picks(output: Path, state: dict, target: date, days: int, report: dict) -> list[dict]:
    output.mkdir(parents=True, exist_ok=True)
    existing_paths = _picks_files(_picks_directory(output))
    window = {target + timedelta(days=offset) for offset in range(days)}
    grouped = defaultdict(list)
    for row in state["fixtures"].values():
        grouped[_ticket_day(row)].append(row)
    settled_dates = {_ticket_day(row) for row in report.get("settlements", [])}
    dates = window | set(grouped) | settled_dates
    for value in state.get("ticket_days", {}):
        try:
            dates.add(date.fromisoformat(value))
        except ValueError:
            continue
    tickets = []
    wanted = set()
    ledger_total = len(_ticket_unique(list(state["fixtures"].values())))
    freeze_before_minutes = report.get("freeze_before_minutes", DEFAULT_FREEZE_BEFORE_MINUTES)
    for day in sorted(dates):
        path = _picks_path(output, day)
        wanted.add(path)
        rows = _ticket_unique(grouped.get(day, []))
        current = report if day in window else {"action": "settle", "sports": list(_ticket_sports(rows)), "league_filter": "all"}
        empty = state.get("ticket_days", {}).get(day.isoformat())
        if not rows and day in window and not _ticket_coverage(report) and report["action"] in {"auto", "predict"} and day >= datetime.fromisoformat(report["as_of"]).astimezone(SAST).date() and empty is None:
            empty = {"status": "no_picks", "scanned_at": report["as_of"], "sports": report.get("sports", ["soccer"]), "league_filter": report.get("league_filter", "all"), "reasons": _ticket_reasons(report, day)}
            if "soccer" in empty["sports"]:
                empty["soccer_model_version"] = MODEL_VERSION
            state.setdefault("ticket_days", {})[day.isoformat()] = empty
        section = _auto_ticket(rows, day, current, empty, footer=False)
        status = "frozen" if rows else "no_picks_preserved" if empty and _ticket_coverage(current) else "no_picks" if empty else "unavailable" if _ticket_coverage(current) else "not_scanned" if current.get("action") == "settle" or day < datetime.fromisoformat(report["as_of"]).astimezone(SAST).date() else "no_picks"
        _write_ticket(path, _picks_document(section, day, len(rows), ledger_total, freeze_before_minutes))
        if day in window or day in settled_dates:
            tickets.append({"date": day.isoformat(), "file": _picks_label(path), "status": status, **_ticket_counts(rows)})
    for previous in existing_paths:
        if previous not in wanted and previous.exists():
            previous.unlink()
    for pattern in ("auto_tickets_????-??-??.txt", "picks_????-??-??.txt"):
        for duplicate in output.glob(pattern):
            duplicate.unlink()
    report["picks_files"] = [_picks_label(_picks_path(output, day)) for day in sorted(dates)]
    _write_ticket(output / "auto_tickets_performance.txt", _ticket_performance(report["metrics"], report.get("calibration")))
    return tickets


def _markdown(report: dict) -> str:
    status = []
    if "soccer" in report.get("sports", ["soccer"]):
        status.append("soccer is not proven optimal")
    if any(sport in report.get("sports", []) for sport in SPORTS):
        active = any(data.get("status") == "active" for scope, data in report.get("calibration", {}).get("scopes", {}).items() if scope.startswith(("nba:", "nfl:")))
        status.append("NBA/NFL are experimental; probability feedback is active but not independently validated on live outcomes" if active else "NBA/NFL are experimental and not calibrated or validated on live outcomes")
    lines = ["# Sports automation report", "", f"Run: **{report['as_of_sast']}** · {report['action']} · {report['mode']} · horizon {report['days']} day(s)", ""]
    if status:
        lines.extend([f"Model status: {'; '.join(status)}.", ""])
    if report.get("sports"):
        lines.extend([f"Sports: {', '.join(sport_label(sport) for sport in report['sports'])}.", ""])
    lines.extend(["## Picks", "", "One human-readable file per SAST kickoff date:", *[f"- `{path}`" for path in _report_picks_files(report)], "", f"New picks freeze at least {_freeze_window(report.get('freeze_before_minutes', DEFAULT_FREEZE_BEFORE_MINUTES))} before kickoff; existing decisions never rotate.", ""])
    if report["predictions"]:
        lines.extend([f"**{len(_ticket_unique(report['predictions']))} frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are listed once in their kickoff-date file.", ""])
    else:
        lines.append("No pre-match picks were issued because source coverage failed." if report["errors"] else "No qualifying pre-match picks were issued in this window.")
    lines += ["", "## Settlement", ""]
    if report["settlements"]:
        lines += ["| Fixture | Result | Score | Source |", "|---|---|---|---|"]
        for row in report["settlements"]:
            score = "–".join(map(str, row["score"])) if row.get("score") else "—"
            lines.append(f"| {row['home']} – {row['away']} | {row['result']} | {score} | {row.get('settlement_source') or row.get('hold_reason') or 'pending'} |")
    else:
        lines.append("No frozen picks were due for settlement.")
    lines += ["", "## Coverage / no prediction", ""]
    discovery = report.get("discovery", {})
    if discovery:
        lines.append(f"Discovered **{discovery.get('directory_leagues', 0)}** ESPN leagues; selected **{discovery.get('selected_leagues', 0)}**; sports `{', '.join(report.get('sports', ['soccer']))}`; filter `{report.get('league_filter', 'all')}`.")
    if report["coverage"]:
        for row in report["coverage"]:
            if row.get("status") == "ok":
                lines.append(f"- **{row.get('league_name', row['league'])}**: {row['fixtures']} fixtures parsed; {row['finished']} finished; {row['scheduled']} scheduled; snapshot `{row['sha256'][:12]}`")
            else:
                lines.append(f"- **{row.get('league_name', row['league'])}**: unavailable ({row.get('error', 'unknown')})")
    if report["no_predictions"]:
        for row in report["no_predictions"][:50]:
            lines.append(f"- {row['home']} – {row['away']} ({row.get('league_name', row['league'])}): {row['reason']}")
        if len(report["no_predictions"]) > 50:
            lines.append(f"- … {len(report['no_predictions']) - 50} additional no-prediction entries are in `latest.json`.")
    if report.get("warnings"):
        lines += ["", "## Warnings", ""]
        lines.extend(f"- {warning}" for warning in report["warnings"])
    if report["errors"]:
        lines += ["", "## Errors", ""]
        lines.extend(f"- {error}" for error in report["errors"])
    lines += ["", "## Accuracy", "", "Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.", ""]
    overall = report["metrics"]["overall"]
    lines.append(f"Frozen picks: {overall['issued']} · won {overall['won']} · lost {overall['lost']} · pending/held {overall['pending']} · void {overall['void']}.")
    if report.get("calibration"):
        lines.extend(["", "## Probability calibration", ""])
        lines.extend(f"- {line}" for line in _calibration_lines(report))
    if report.get("benchmark"):
        lines += ["", "| League | Market | Model Brier (calibrated) | Raw model Brier | Baseline Brier | n |", "|---|---|---:|---:|---:|---:|"]
        for league, data in report["benchmark"].items():
            market = "winner" if "winner" in data else "1x2"
            row = data[market]
            lines.append(f"| {league} | {market} | {row['model_brier'] if row['model_brier'] is not None else '—'} | {row.get('raw_model_brier') if row.get('raw_model_brier') is not None else '—'} | {row['baseline_brier'] if row['baseline_brier'] is not None else '—'} | {row['n']} |")
    return "\n".join(lines) + "\n"


def run(*, action: str, target: date, days: int, leagues: str | list[League] = DEFAULT_LEAGUES, mode: str, state_path: Path, output: Path, fixture_dir: Path | None = None, settlement_policy: str = "crosscheck", now: datetime | None = None, client: Client | None = None, workers: int = 6, max_leagues: int = 0, sports: str | list[str] | tuple[str, ...] = "all", freeze_before_minutes: int = DEFAULT_FREEZE_BEFORE_MINUTES) -> tuple[dict, bool]:
    if action not in {"auto", "predict", "settle", "benchmark"}:
        raise ValueError("action must be auto, predict, settle or benchmark")
    if mode not in {"live", "fixture"}:
        raise ValueError("mode must be live or fixture")
    if not 1 <= days <= 14:
        raise ValueError("days must be between 1 and 14")
    if not 1 <= workers <= 12 or max_leagues < 0:
        raise ValueError("workers must be 1–12 and max-leagues must be zero or positive")
    if isinstance(freeze_before_minutes, bool) or not isinstance(freeze_before_minutes, int) or not 0 <= freeze_before_minutes <= 1440:
        raise ValueError("freeze-before-minutes must be an integer between 0 and 1440")
    if settlement_policy != "crosscheck":
        raise ValueError("settlement policy must be crosscheck (ESPN)")
    requested = sports
    sports = requested_sports(sports)
    if mode == "fixture":
        if not requested or requested == "all" or requested == ["all"] or requested == ("all",):
            sports = ("soccer",)
        elif any(sport != "soccer" for sport in sports):
            raise ValueError("fixture mode supports soccer only; use live mode for NBA or NFL")
    if now is None:
        now = datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("as-of must include a timezone")
    now = now.astimezone(UTC)
    if mode == "live" and action != "benchmark" and abs((datetime.now(UTC) - now).total_seconds()) > 300:
        raise ValueError("live predictions and settlement refuse a backdated or future --as-of")
    if mode == "fixture" and action != "benchmark" and state_path.resolve() == DEFAULT_STATE.resolve():
        raise ValueError("fixture mode refuses to write the canonical ledger; use --state in a temporary directory")
    if mode == "fixture" and action != "benchmark" and _picks_directory(output).resolve() == DEFAULT_PICKS_DIR.resolve():
        raise ValueError("fixture mode refuses to write canonical picks; use --output in a temporary directory")
    if mode == "fixture" and fixture_dir is None:
        raise ValueError("fixture mode requires --fixture-dir")
    client = client or (Client() if mode == "live" else FixtureClient(fixture_dir, now))
    state = load_state(state_path) if action != "benchmark" else {"schema_version": STATE_VERSION, "fixtures": {}}
    pending = {row["league"] for row in state["fixtures"].values() if row.get("result") not in {"win", "loss", "void"} and league_sport(row["league"]) in sports}
    report = {"as_of": utc_text(now), "as_of_sast": local_text(now), "target_date": target.isoformat(), "days": days, "action": action, "mode": mode, "sports": list(sports), "model_status": {sport: sports_model.MODEL_STATUS if sport in SPORTS else MODEL_STATUS for sport in sports}, "model_versions": {sport: sports_model.MODEL_VERSION if sport in SPORTS else MODEL_VERSION for sport in sports}, "league_filter": leagues if isinstance(leagues, str) else "provided", "settlement_policy": settlement_policy, "freeze_before_minutes": freeze_before_minutes, "discovery": {}, "predictions": [], "settlements": [], "no_predictions": [], "coverage": [], "warnings": [], "errors": [], "benchmark": {}, "metrics": _metrics(state), "calibration": Calibration.fit([], sports=sports).summary(), "tickets": [], "picks_file": _picks_label(_picks_path(output, target)) if action != "benchmark" else None, "picks_files": []}
    directory_snapshot = None
    directory = []
    directory_source = "espn"
    espn_data: EspnData | None = None
    espn_daily = []

    def use_espn() -> bool:
        nonlocal espn_data, espn_daily, directory_snapshot, directory_source
        if espn_data is not None:
            return True
        try:
            discovery_sports = sports if action != "settle" else tuple(sport for sport in sports if any(league_sport(key) == sport for key in pending))
            espn_data, espn_daily = discover(client, target, days, now, workers, discovery_sports)
        except SourceError as exc:
            report["warnings"].append(str(exc))
            return False
        directory_source = "espn"
        directory_snapshot = espn_data.raw["espn-discovery.json"]
        report["warnings"].extend(espn_data.warnings)
        return True

    if isinstance(leagues, list) and any(league.source != "espn" for league in leagues):
        raise ValueError("automation is ESPN-only; pass ESPN leagues or 'all'")
    if (action != "settle" or pending) and use_espn():
        directory = leagues if isinstance(leagues, list) else espn_data.directory
    if isinstance(leagues, str):
        selected = filter_leagues(directory, leagues)
    else:
        selected = directory
    selected = [league for league in selected if league_sport(league.key) in sports]
    if action in {"auto", "settle"}:
        if action == "settle":
            selected = [league for league in selected if league.key in pending]
        for row in state["fixtures"].values():
            if row["league"] not in pending or any(league.key == row["league"] for league in selected):
                continue
            default_path = f"espn/{row['league'].split(':', 1)[1]}" if row["league"].startswith("espn:") else ""
            stored = league_from_path(row.get("league_path") or default_path, row.get("league_name", "")) if default_path else None
            if stored and league_sport(stored.key) in sports and (not isinstance(leagues, str) or leagues.strip().lower() in {"", "all"} or filter_leagues([stored], leagues)):
                selected.append(stored)
    if max_leagues and action != "settle":
        limited = selected[:max_leagues]
        if action == "auto":
            pending = {row["league"] for row in state["fixtures"].values() if row.get("result") not in {"win", "loss", "void"} and league_sport(row["league"]) in sports}
            limited.extend(league for league in selected[max_leagues:] if league.key in pending)
        selected = limited
    if not selected and (action != "settle" or state["fixtures"]):
        if isinstance(leagues, str) and leagues.strip().lower() not in {"", "all"} and directory:
            report["errors"].append(f"league filter matched no {directory_source} leagues: {leagues}")
        elif not directory and action != "settle" and espn_data is None:
            report["errors"].append("ESPN league discovery unavailable; no leagues could be discovered")
    if not directory and action in {"auto", "predict", "benchmark"} and espn_data is None and not report["errors"]:
            report["errors"].append("ESPN league discovery unavailable; prediction coverage is incomplete")
    if not directory and espn_data is not None and action in {"auto", "predict", "benchmark"} and not any("no competitions" in warning for warning in report["warnings"]):
        report["warnings"].append("ESPN scoreboards returned no competitions in the requested window")
    if espn_data is not None and action != "settle":
        history_leagues = selected
        if action in {"auto", "predict"}:
            history_leagues = [league for league in selected if league_sport(league.key) == "soccer" or any(row.status == "scheduled" and target <= row.day < target + timedelta(days=days) for row in espn_data.rows.get(league.key, []))]
        add_history(espn_data, espn_daily, client, history_leagues, now, workers)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        if any(league.source == "espn" and league_sport(league.key) == "soccer" for league in selected) and not espn_data.history_available:
            report["errors"].append("ESPN soccer historical scoreboards unavailable; predictions cannot be evaluated")
        for sport in SPORTS:
            if any(league.key == f"espn:{sport}" for league in selected) and espn_data.sport_history.get(sport) is False:
                report["warnings"].append(f"ESPN {SPORTS[sport].label} historical scoreboards unavailable; no predictions can be evaluated for this sport")
        raw_paths(output, espn_data)
    elif espn_data is not None and any(league.source == "espn" for league in selected):
        add_history(espn_data, espn_daily, client, selected, now, workers, include_sports_history=False)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        raw_paths(output, espn_data)
    report["discovery"] = {"source": directory_source, "directory_url": directory_snapshot.url if directory_snapshot else ESPN_API_ROOT, "directory_sha256": directory_snapshot.sha256 if directory_snapshot else None, "directory_transport": directory_snapshot.transport if directory_snapshot else None, "directory_leagues": len(directory), "selected_leagues": len(selected), "workers": workers, "max_leagues": max_leagues}
    if espn_data is not None:
        report["discovery"]["provider"] = "espn"
        report["discovery"]["fallback_active"] = False
        report["discovery"]["history_available"] = espn_data.history_available
        report["discovery"]["sports"] = espn_data.sport_coverage
    if directory_snapshot:
        raw = output / "raw" / "directory.json"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(directory_snapshot.content)
    fixtures_by_league = {}
    snapshots = {}
    for league in selected:
        if league.source == "espn":
            if espn_data is None:
                continue
            snapshot = espn_data.snapshots.get(league.key)
            fixtures = espn_data.rows.get(league.key, [])
            if snapshot is None:
                if not fixtures:
                    continue
                snapshot = directory_snapshot
            if snapshot is None:
                continue
        else:
            continue
        fixtures_by_league[league.key] = fixtures
        snapshots[league.key] = snapshot
        raw = output / "raw" / f"{hashlib.sha256(league.key.encode()).hexdigest()[:16]}.json"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(snapshot.content)
        report["coverage"].append({"league": league.key, "league_name": league.name, "source": league.source, "status": "ok", "fixtures": len(fixtures), "finished": sum(row.status == "finished" for row in fixtures), "scheduled": sum(row.status == "scheduled" for row in fixtures), "url": snapshot.url, "sha256": snapshot.sha256, "transport": snapshot.transport, "fetched_at": utc_text(snapshot.fetched_at)})
    if selected and not fixtures_by_league and action != "settle":
        report["errors"].append("No selected ESPN league data could be fetched or parsed")
    def predict() -> None:
        for league in selected:
            fixtures = fixtures_by_league.get(league.key, [])
            snapshot = snapshots.get(league.key)
            if not snapshot:
                continue
            for fixture in fixtures:
                if not (target <= fixture.day < target + timedelta(days=days)):
                    continue
                existing = state["fixtures"].get(fixture.key)
                if existing:
                    if not _same_fixture(existing, fixture):
                        report["errors"].append(f"{league.name}: fixture ID {fixture.fixture_id} conflicts with the frozen fixture")
                        _hold(existing, f"{league.source} fixture identity conflicts with frozen decision")
                        continue
                    _schedule_update(existing, fixture, now)
                    if existing.get("result") in {"pending", "hold"} and fixture.kickoff and fixture.kickoff > now:
                        report["predictions"].append({**existing, "already_frozen": True})
                    continue
                equivalent = next((row for row in state["fixtures"].values() if _same_event_match(row, fixture)), None)
                if equivalent:
                    if equivalent.get("result") in {"pending", "hold"} and fixture.kickoff and fixture.kickoff > now and not any(row.get("fixture_id") == equivalent.get("fixture_id") and row.get("league") == equivalent.get("league") for row in report["predictions"]):
                        report["predictions"].append({**equivalent, "already_frozen": True})
                    continue
                if fixture.status != "scheduled":
                    report["no_predictions"].append(_no_prediction(league, fixture, f"not scheduled: {fixture.status}"))
                    continue
                if not fixture.kickoff:
                    report["no_predictions"].append(_no_prediction(league, fixture, "kickoff time missing or unverified"))
                    continue
                if fixture.kickoff <= now:
                    report["no_predictions"].append(_no_prediction(league, fixture, "kickoff already passed; no retroactive pick"))
                    continue
                deadline = fixture.kickoff - timedelta(minutes=freeze_before_minutes)
                if now > deadline:
                    row = _no_prediction(league, fixture, f"freeze cutoff passed ({_freeze_window(freeze_before_minutes)} before kickoff); no new pick")
                    row.update({"freeze_before_minutes": freeze_before_minutes, "freeze_deadline_utc": utc_text(deadline), "freeze_deadline_sast": local_text(deadline)})
                    report["no_predictions"].append(row)
                    continue
                sport = league_sport(league.key)
                value = sports_model.forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration) if sport in SPORTS else forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration)
                if value is None:
                    reason = f"insufficient prior league or team samples (30 league, {SPORTS[sport].min_team_games} per team)" if sport in SPORTS else "insufficient prior league or venue samples (30 league, 3 per venue)"
                    report["no_predictions"].append(_no_prediction(league, fixture, reason))
                    continue
                selection = sports_model.pick(value, sport=sport) if sport in SPORTS else pick(value)
                if not selection:
                    row = _no_prediction(league, fixture, "no market clears its probability, baseline-edge and evidence gates")
                    if sport == "soccer":
                        row["combo_forecasts"] = combo_forecasts(value)
                    report["no_predictions"].append(row)
                    continue
                record = _record(fixture, league, selection, value, snapshot, now, freeze_before_minutes)
                state["fixtures"][fixture.key] = record
                report["predictions"].append(record)
    if action in {"auto", "settle"}:
        espn_cache = {}
        espn_errors = {}
        def global_finals(day: date, sport: str = "soccer") -> list[Final]:
            combined = {}
            for utc_day in (day - timedelta(days=1), day, day + timedelta(days=1)):
                cache_key = (sport, utc_day)
                if cache_key not in espn_cache:
                    known = None
                    if espn_data:
                        snapshots = espn_data.sport_daily.get(sport, []) if sport in SPORTS else espn_daily
                        for snapshot, finals in snapshots:
                            if snapshot.url.replace("site.web.api.espn.com", "site.api.espn.com") == espn_url(utc_day, sport):
                                known = finals
                                break
                    try:
                        espn_cache[cache_key] = known if known is not None else _espn(utc_day, mode, fixture_dir, client, now, sport)
                    except SourceError as exc:
                        espn_errors[cache_key] = str(exc)
                        espn_cache[cache_key] = []
                for final in espn_cache[cache_key]:
                    if final.day == day:
                        combined[(final.event_id or final.source_url, final.home, final.away, final.kickoff)] = final
            return list(combined.values())
        selected_keys = {league.key for league in selected}
        for key, record in state["fixtures"].items():
            if record.get("result") in {"win", "loss", "void"} or record["league"] not in selected_keys:
                continue
            kickoff = datetime.fromisoformat(record["kickoff_utc"])
            fixture = next((row for row in fixtures_by_league.get(record["league"], []) if row.key == key and _same_fixture(record, row)), None)
            if not fixture and kickoff > now:
                continue
            if not fixture and any(row.key == key for row in fixtures_by_league.get(record["league"], [])):
                _hold(record, "ESPN fixture identity conflicts with frozen decision")
                report["errors"].append(f"{record.get('league_name', record['league'])}: fixture ID {record['fixture_id']} conflicts with the frozen fixture")
                report["settlements"].append(record)
                continue
            if fixture:
                _schedule_update(record, fixture, now)
                kickoff = datetime.fromisoformat(record["kickoff_utc"])
                if fixture.status == "postponed":
                    _postponed(record, "ESPN")
                    report["settlements"].append(record)
                    continue
                if fixture.status in {"cancelled", "abandoned"}:
                    _void(record, fixture.status, "espn", now)
                    report["settlements"].append(record)
                    continue
                if kickoff > now:
                    continue
            day = kickoff.astimezone(SAST).date()
            finals = [row for row in global_finals(day, league_sport(record["league"])) if _same_final(record, row)]
            if len(finals) > 1:
                _hold(record, "ESPN returned duplicate matching fixtures")
            elif finals:
                final = finals[0]
                if final.status == "finished" and final.score is not None:
                    _grade(record, final.score, "espn", now)
                    record["settlement_url"] = final.source_url
                    if final.event_id:
                        record["espn_event_id"] = final.event_id
                    if final.league_id:
                        record["espn_league_id"] = SPORTS[final.league_id].league_id if final.league_id in SPORTS else final.league_id
                elif final.status == "void":
                    _void(record, final.detail or "ESPN explicitly reports void", "espn", now)
                elif final.status == "postponed":
                    _postponed(record, "ESPN")
                elif final.status == "unknown":
                    _hold(record, "ESPN reports a non-regulation or ambiguous status")
                else:
                    record["hold_reason"] = "ESPN has no full-time result yet"
            elif fixture and fixture.status == "finished" and fixture.score is not None:
                _grade(record, fixture.score, "espn", now)
                record["settlement_url"] = fixture.source_url
            elif not any(key[0] == league_sport(record["league"]) and day - timedelta(days=1) <= key[1] <= day + timedelta(days=1) for key in espn_errors):
                record["hold_reason"] = "ESPN final not found; not graded"
            report["settlements"].append(record)
        for error in espn_errors.values():
            if error not in report["warnings"]:
                report["warnings"].append(error)
    history_observations = []
    for league in selected:
        fixtures = fixtures_by_league.get(league.key, [])
        sport = league_sport(league.key)
        if sport in SPORTS:
            history_observations.extend(sports_model.calibration_observations(fixtures, sport, now.astimezone(SAST).date(), include_as_of=False))
        else:
            history_observations.extend(calibration_observations(fixtures, now.astimezone(SAST).date(), include_as_of=False))
    observations = merge_observations(history_observations, frozen_observations(state["fixtures"].values(), as_of=now if action != "benchmark" else None))
    calibration = Calibration.fit(observations, sports=sports, before_day=now.astimezone(SAST).date() if action == "benchmark" else None, as_of=now if action != "benchmark" else None)
    prior_summary = state.get("calibration") if action != "benchmark" else None
    if isinstance(prior_summary, dict) and prior_summary.get("as_of"):
        try:
            prior_time = datetime.fromisoformat(prior_summary["as_of"])
            if prior_time.tzinfo is not None and prior_time.astimezone(UTC) <= now:
                calibration = calibration.with_prior(Calibration.from_summary(prior_summary))
        except (TypeError, ValueError):
            pass
    report["calibration"] = calibration.summary(now)
    if action in {"auto", "predict"}:
        predict()
    if action == "benchmark":
        cache = {}
        for league in selected:
            fixtures = fixtures_by_league.get(league.key)
            if fixtures:
                report["benchmark"][league.key] = sports_model.benchmark(fixtures, as_of_day=now.astimezone(SAST).date(), observations=observations, calibration_cache=cache) if league_sport(league.key) in SPORTS else benchmark(fixtures, as_of_day=now.astimezone(SAST).date(), observations=observations, calibration_cache=cache)
    if action != "benchmark":
        for row in state["fixtures"].values():
            if row.get("result") not in {"pending", "hold"} or league_sport(row["league"]) not in sports:
                continue
            kickoff = datetime.fromisoformat(row["kickoff_utc"])
            if not (target <= kickoff.astimezone(SAST).date() < target + timedelta(days=days)) or kickoff <= now:
                continue
            if isinstance(leagues, str) and leagues.strip().lower() not in {"", "all"}:
                stored = league_from_path(row.get("league_path") or "", row.get("league_name", ""))
                if not stored or not filter_leagues([stored], leagues):
                    continue
            if not any(item["league"] == row["league"] and item["fixture_id"] == row["fixture_id"] for item in report["predictions"]):
                report["predictions"].append({**row, "already_frozen": True})
    report["metrics"] = _metrics(state)
    if action != "benchmark":
        state["calibration"] = report["calibration"]
        report["tickets"] = _dated_picks(output, state, target, days, report)
        atomic_json(state_path, state)
        atomic_json(state_path.parent / "metrics.json", report["metrics"])
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / "latest.json", report)
    atomic_json(output / "benchmark.json", report["benchmark"])
    (output / "latest.md").write_text(_markdown(report), encoding="utf-8")
    _write_ticket(output / "latest.txt", _plain_latest(report))
    return report, not report["errors"]

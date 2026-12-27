"""Automatic prediction, immutable decisions, settlement and reporting."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from .espn import EspnData, add_history, discover, raw_paths
from .model import MODEL_VERSION, benchmark, forecast, outcome, pick
from .source import (
    DEFAULT_LEAGUES,
    DIRECTORY_URL,
    ESPN_BASE,
    SAST,
    SITEMAP_URL,
    Client,
    Final,
    Fixture,
    League,
    Snapshot,
    SourceError,
    espn_url,
    filter_leagues,
    league_from_path,
    parse_directory,
    parse_espn,
    parse_matchlist,
    parse_sitemap,
    team_matches,
)

STATE_VERSION = 1
DEFAULT_STATE = Path("data/automation/ledger.json")
DEFAULT_OUTPUT = Path("data/automation/reports")


def utc_text(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def local_text(value: datetime) -> str:
    return value.astimezone(SAST).strftime("%Y-%m-%d %H:%M SAST")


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


def load_state(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": STATE_VERSION, "fixtures": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != STATE_VERSION or not isinstance(data.get("fixtures"), dict):
        raise ValueError(f"invalid prediction ledger: {path}")
    required = {"league", "fixture_id", "home", "away", "kickoff_utc", "market", "selection", "probability", "baseline", "result"}
    for key, record in data["fixtures"].items():
        if not isinstance(record, dict) or not required.issubset(record) or key != f"{record['league']}:{record['fixture_id']}":
            raise ValueError(f"invalid prediction ledger record: {key}")
    return data


def _snapshot(url: str, path: Path | None, mode: str, client: Client | None, as_of: datetime) -> Snapshot:
    if mode == "live":
        return (client or Client()).get(url)
    if path is None or not path.exists():
        raise SourceError(f"missing fixture snapshot: {path}")
    content = path.read_bytes()
    return Snapshot(url, as_of, content, hashlib.sha256(content).hexdigest())


def _raw_extension(snapshot: Snapshot, default: str) -> str:
    return "md" if snapshot.transport == "jina_markdown" else default


def _directory(mode: str, fixture_dir: Path | None, client: Client | None, as_of: datetime) -> tuple[Snapshot, list[League]]:
    path = fixture_dir / "directory.html" if fixture_dir else None
    snapshot = _snapshot(DIRECTORY_URL, path, mode, client, as_of)
    return snapshot, parse_directory(snapshot.content)


def _fixture_snapshot(league: League, mode: str, fixture_dir: Path | None, client: Client | None, as_of: datetime) -> Snapshot:
    path = fixture_dir / "history.html" if fixture_dir else None
    return _snapshot(league.url, path, mode, client, as_of)


def _espn(day: date, mode: str, fixture_dir: Path | None, client: Client | None, as_of: datetime) -> list[Final]:
    url = espn_url(day)
    path = fixture_dir / f"scoreboard-{day:%Y%m%d}.json" if fixture_dir else None
    if mode == "fixture" and (path is None or not path.exists()):
        return []
    snapshot = _snapshot(url, path, mode, client, as_of)
    try:
        payload = json.loads(snapshot.content)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SourceError(f"ESPN global scoreboard {day}: invalid JSON") from exc
    return parse_espn(payload, day, url)


def _fetch_leagues(leagues: list[League], mode: str, fixture_dir: Path | None, client: Client | None, as_of: datetime, workers: int) -> dict[str, tuple[Snapshot | None, list[Fixture], str | None]]:
    def fetch(league: League) -> tuple[str, Snapshot | None, list[Fixture], str | None]:
        try:
            snapshot = _fixture_snapshot(league, mode, fixture_dir, client, as_of)
            return league.key, snapshot, parse_matchlist(snapshot.content, league, as_of.astimezone(SAST).date()), None
        except (SourceError, ValueError) as exc:
            return league.key, None, [], str(exc)
    if mode == "fixture" or workers == 1:
        return {key: (snapshot, rows, error) for key, snapshot, rows, error in map(fetch, leagues)}
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fetch, league) for league in leagues]
        for future in as_completed(futures):
            key, snapshot, rows, error = future.result()
            results[key] = (snapshot, rows, error)
    return results


def _record(fixture: Fixture, league: League, selection, value, snapshot: Snapshot, now: datetime) -> dict:
    if fixture.kickoff is None:
        raise ValueError("cannot freeze a fixture with no kickoff")
    return {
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
        "issued_at": utc_text(now),
        "feature_cutoff": utc_text(now),
        "model_version": MODEL_VERSION,
        "source_url": fixture.source_url,
        "snapshot_url": snapshot.url,
        "snapshot_sha256": snapshot.sha256,
        "snapshot_transport": snapshot.transport,
        "source_observed_at": utc_text(snapshot.fetched_at),
        "market": selection.market,
        "selection": selection.selection,
        "probability": round(selection.probability, 6),
        "baseline": round(selection.baseline, 6),
        "edge": round(selection.edge, 6),
        "reasons": selection.reasons,
        "probabilities": value.probabilities,
        "history": {"league": value.league_games, "home_venue": value.home_venue_games, "away_venue": value.away_venue_games},
        "result": "pending",
        "score": None,
        "settled_at": None,
        "settlement_source": None,
    }


def _same_fixture(record: dict, fixture: Fixture) -> bool:
    return team_matches(record["home"], fixture.home) and team_matches(record["away"], fixture.away)


def _same_final(record: dict, final: Final) -> bool:
    return team_matches(record["home"], final.home, final.home_aliases) and team_matches(record["away"], final.away, final.away_aliases)


def _cross_source_match(record: dict, fixture: Fixture) -> bool:
    if str(record.get("league", "")).startswith("espn:") == fixture.league.startswith("espn:"):
        return False
    if not _same_fixture(record, fixture) or not fixture.kickoff or not record.get("kickoff_utc"):
        return False
    try:
        kickoff = datetime.fromisoformat(record["kickoff_utc"])
        return kickoff.tzinfo is not None and abs((kickoff - fixture.kickoff).total_seconds()) <= 15 * 60
    except (TypeError, ValueError):
        return False


def _schedule_update(record: dict, fixture: Fixture, now: datetime) -> None:
    if not fixture.kickoff or record.get("result") not in {"pending", "hold"}:
        return
    new_kickoff = utc_text(fixture.kickoff)
    if record.get("kickoff_utc") != new_kickoff:
        record.setdefault("schedule_changes", []).append({"from": record.get("kickoff_utc"), "to": new_kickoff, "observed_at": utc_text(now)})
        record["kickoff_utc"] = new_kickoff
        record["kickoff_sast"] = local_text(fixture.kickoff)
        record["kickoff_confidence"] = fixture.kickoff_confidence
        record["result"] = "pending"
        record.pop("hold_reason", None)


def _grade(record: dict, score: tuple[int, int], source: str, now: datetime) -> None:
    if record.get("result") in {"win", "loss", "void"}:
        return
    actual = outcome(record["market"], record["selection"], score)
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
        baseline = sum((row["baseline"] - int(row["result"] == "win")) ** 2 for row in settled)
        return {"issued": len(rows), "pending": counts["pending"] + counts["hold"], "won": wins, "lost": len(settled) - wins, "void": counts["void"], "hit_rate": round(wins / len(settled), 4) if settled else None, "model_brier": round(model / len(settled), 5) if settled else None, "baseline_brier": round(baseline / len(settled), 5) if settled else None, "verdict": "insufficient_sample" if len(settled) < 30 else "model_better" if model < baseline else "baseline_better" if baseline < model else "tie"}
    by_league = defaultdict(list)
    by_market = defaultdict(list)
    for row in records:
        by_league[row["league"]].append(row)
        by_market[row["market"]].append(row)
    return {"overall": aggregate(records), "by_league": {key: aggregate(rows) for key, rows in sorted(by_league.items())}, "by_market": {key: aggregate(rows) for key, rows in sorted(by_market.items())}}


def _markdown(report: dict) -> str:
    lines = ["# Soccer predictions and settlement", "", f"Run: **{report['as_of_sast']}** · {report['action']} · {report['mode']} · horizon {report['days']} day(s)", "", "## Predictions", ""]
    if report["predictions"]:
        lines += ["| Kickoff (SAST) | Fixture | Pick | Model / baseline |", "|---|---|---|---|"]
        for row in report["predictions"]:
            lines.append(f"| {row['kickoff_sast']} | {row['home']} – {row['away']} | {row['market']} / {row['selection']} | {row['probability']:.1%} / {row['baseline']:.1%} |")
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
        source = {"soccerstats": "SoccerStats", "soccerstats_sitemap": "SoccerStats (sitemap)", "espn": "ESPN", "soccerstats+espn": "SoccerStats/ESPN"}.get(discovery.get("source"), "SoccerStats")
        transport = "; transport Jina Markdown" if discovery.get("directory_transport") == "jina_markdown" else ""
        lines.append(f"Discovered **{discovery.get('directory_leagues', 0)}** {source} leagues; selected **{discovery.get('selected_leagues', 0)}**; filter `{report.get('league_filter', 'all')}`{transport}.")
    if report["coverage"]:
        for row in report["coverage"]:
            if row.get("status") == "ok":
                transport = "; Jina Markdown" if row.get("transport") == "jina_markdown" else ""
                lines.append(f"- **{row.get('league_name', row['league'])}**: {row['fixtures']} fixtures parsed; {row['finished']} finished; {row['scheduled']} scheduled; snapshot `{row['sha256'][:12]}`{transport}")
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
    if report.get("benchmark"):
        lines += ["", "| League | 1X2 model Brier | 1X2 baseline Brier | n |", "|---|---:|---:|---:|"]
        for league, data in report["benchmark"].items():
            row = data["1x2"]
            lines.append(f"| {league} | {row['model_brier'] if row['model_brier'] is not None else '—'} | {row['baseline_brier'] if row['baseline_brier'] is not None else '—'} | {row['n']} |")
    return "\n".join(lines) + "\n"


def run(*, action: str, target: date, days: int, leagues: str | list[League] = DEFAULT_LEAGUES, mode: str, state_path: Path, output: Path, fixture_dir: Path | None = None, settlement_policy: str = "crosscheck", now: datetime | None = None, client: Client | None = None, workers: int = 6, max_leagues: int = 0) -> tuple[dict, bool]:
    if action not in {"auto", "predict", "settle", "benchmark"}:
        raise ValueError("action must be auto, predict, settle or benchmark")
    if mode not in {"live", "fixture"}:
        raise ValueError("mode must be live or fixture")
    if not 1 <= days <= 14:
        raise ValueError("days must be between 1 and 14")
    if not 1 <= workers <= 12 or max_leagues < 0:
        raise ValueError("workers must be 1–12 and max-leagues must be zero or positive")
    if settlement_policy not in {"crosscheck", "soccerstats"}:
        raise ValueError("settlement policy must be crosscheck or soccerstats")
    if now is None:
        now = datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("as-of must include a timezone")
    now = now.astimezone(UTC)
    if mode == "live" and action != "benchmark" and abs((datetime.now(UTC) - now).total_seconds()) > 300:
        raise ValueError("live predictions and settlement refuse a backdated or future --as-of")
    if mode == "fixture" and action != "benchmark" and state_path.resolve() == DEFAULT_STATE.resolve():
        raise ValueError("fixture mode refuses to write the canonical ledger; use --state in a temporary directory")
    if mode == "fixture" and fixture_dir is None:
        raise ValueError("fixture mode requires --fixture-dir")
    client = client or (Client() if mode == "live" else None)
    state = load_state(state_path) if action != "benchmark" else {"schema_version": STATE_VERSION, "fixtures": {}}
    pending = {row["league"] for row in state["fixtures"].values() if row.get("result") not in {"win", "loss", "void"}}
    report = {"as_of": utc_text(now), "as_of_sast": local_text(now), "target_date": target.isoformat(), "days": days, "action": action, "mode": mode, "league_filter": leagues if isinstance(leagues, str) else "provided", "settlement_policy": settlement_policy, "discovery": {}, "predictions": [], "settlements": [], "no_predictions": [], "coverage": [], "warnings": [], "errors": [], "benchmark": {}, "metrics": _metrics(state)}
    directory_snapshot = None
    directory = []
    directory_source = "soccerstats"
    espn_data: EspnData | None = None
    espn_daily = []

    def use_espn() -> bool:
        nonlocal espn_data, espn_daily, directory_snapshot, directory_source
        if espn_data is not None:
            return True
        try:
            espn_data, espn_daily = discover(client, target, days, now, workers)
        except SourceError as exc:
            report["warnings"].append(str(exc))
            return False
        directory_source = "espn" if not directory else "soccerstats+espn"
        if not directory:
            directory_snapshot = espn_data.raw["espn-discovery.json"]
        report["warnings"].extend(espn_data.warnings)
        return True

    if isinstance(leagues, list):
        directory = leagues
    else:
        try:
            directory_snapshot, directory = _directory(mode, fixture_dir, client, now)
        except SourceError as exc:
            report["warnings"].append(str(exc))
            if mode == "live":
                try:
                    directory_snapshot = _snapshot(SITEMAP_URL, None, mode, client, now)
                    directory = parse_sitemap(directory_snapshot.content)
                    directory_source = "soccerstats_sitemap"
                except SourceError as sitemap_exc:
                    report["warnings"].append(str(sitemap_exc))
                if not directory and (action != "settle" or any(key.startswith("espn:") for key in pending)) and use_espn():
                    directory = espn_data.directory
    if isinstance(leagues, str):
        selected = filter_leagues(directory, leagues)
    else:
        selected = directory
    if action in {"auto", "settle"}:
        if action == "settle":
            selected = [league for league in selected if league.key in pending]
        for row in state["fixtures"].values():
            if row["league"] not in pending or any(league.key == row["league"] for league in selected):
                continue
            default_path = f"espn/{row['league'].split(':', 1)[1]}" if row["league"].startswith("espn:") else f"/en-gb/leagues/{row['league']}"
            stored = league_from_path(row.get("league_path") or default_path, row.get("league_name", ""))
            if stored and (not isinstance(leagues, str) or leagues.strip().lower() in {"", "all"} or filter_leagues([stored], leagues)):
                selected.append(stored)
    if max_leagues and action != "settle":
        limited = selected[:max_leagues]
        if action == "auto":
            pending = {row["league"] for row in state["fixtures"].values() if row.get("result") not in {"win", "loss", "void"}}
            limited.extend(league for league in selected[max_leagues:] if league.key in pending)
        selected = limited
    if not selected and (action != "settle" or state["fixtures"]):
        if isinstance(leagues, str) and leagues.strip().lower() not in {"", "all"} and directory:
            report["errors"].append(f"league filter matched no {directory_source} leagues: {leagues}")
        elif not directory and action != "settle" and espn_data is None:
            report["errors"].append("SoccerStats league directory unavailable; no leagues could be discovered")
    if not directory and action in {"auto", "predict", "benchmark"} and espn_data is None and not report["errors"]:
        report["errors"].append("SoccerStats league directory unavailable; prediction coverage is incomplete")
    if not directory and espn_data is not None and action in {"auto", "predict", "benchmark"}:
        report["warnings"].append("ESPN global scoreboards returned no competitions in the requested window")
    soccer_leagues = [league for league in selected if league.source == "soccerstats"]
    fetched = _fetch_leagues(soccer_leagues, mode, fixture_dir, client, now, workers)
    primary_ok = sum(error is None for _, _, error in fetched.values())
    if mode == "live" and action in {"auto", "predict", "benchmark"} and isinstance(leagues, str) and soccer_leagues and primary_ok < (len(soccer_leagues) + 1) // 2 and use_espn():
        for league in espn_data.directory:
            if not any(item.key == league.key for item in directory):
                directory.append(league)
        for league in filter_leagues(espn_data.directory, leagues):
            if not any(item.key == league.key for item in selected):
                selected.append(league)
    if espn_data is not None and action != "settle":
        add_history(espn_data, espn_daily, client, selected, now, workers)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        if any(league.source == "espn" for league in selected) and not espn_data.history_available:
            report["errors"].append("ESPN historical scoreboards unavailable; predictions cannot be evaluated")
        raw_paths(output, espn_data)
    elif espn_data is not None and any(league.source == "espn" for league in selected):
        add_history(espn_data, espn_daily, client, selected, now, workers)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        raw_paths(output, espn_data)
    report["discovery"] = {"source": directory_source, "directory_url": directory_snapshot.url if directory_snapshot else DIRECTORY_URL, "directory_sha256": directory_snapshot.sha256 if directory_snapshot else None, "directory_transport": directory_snapshot.transport if directory_snapshot else None, "directory_leagues": len(directory), "selected_leagues": len(selected), "workers": workers, "max_leagues": max_leagues}
    if espn_data is not None:
        report["discovery"]["fallback_url"] = f"{ESPN_BASE}/all/scoreboard"
        report["discovery"]["fallback_active"] = True
        report["discovery"]["history_available"] = espn_data.history_available
    if directory_snapshot:
        extension = _raw_extension(directory_snapshot, "xml" if directory_snapshot.url == SITEMAP_URL else "json" if directory_source == "espn" else "html")
        raw = output / "raw" / f"directory.{extension}"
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
            snapshot, fixtures, error = fetched[league.key]
            if error:
                report["warnings"].append(f"{league.name}: {error}")
                report["coverage"].append({"league": league.key, "league_name": league.name, "status": "unavailable", "error": error})
                continue
            assert snapshot is not None
        fixtures_by_league[league.key] = fixtures
        snapshots[league.key] = snapshot
        extension = _raw_extension(snapshot, "json" if league.source == "espn" else "html")
        raw = output / "raw" / f"{hashlib.sha256(league.key.encode()).hexdigest()[:16]}.{extension}"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(snapshot.content)
        report["coverage"].append({"league": league.key, "league_name": league.name, "source": league.source, "status": "ok", "fixtures": len(fixtures), "finished": sum(row.status == "finished" for row in fixtures), "scheduled": sum(row.status == "scheduled" for row in fixtures), "url": snapshot.url, "sha256": snapshot.sha256, "transport": snapshot.transport, "fetched_at": utc_text(snapshot.fetched_at)})
    if selected and not fixtures_by_league and (action != "settle" or settlement_policy == "soccerstats"):
        report["errors"].append("No selected league matchlists or ESPN fallback data could be fetched or parsed")
    elif selected and len(fixtures_by_league) < (len(selected) + 1) // 2 and espn_data is None:
        report["errors"].append(f"Only {len(fixtures_by_league)} of {len(selected)} selected SoccerStats league matchlists were available")
    if action in {"auto", "predict"}:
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
                equivalent = next((row for row in state["fixtures"].values() if _cross_source_match(row, fixture)), None)
                if equivalent:
                    if equivalent.get("result") in {"pending", "hold"} and fixture.kickoff and fixture.kickoff > now and not any(row.get("fixture_id") == equivalent.get("fixture_id") and row.get("league") == equivalent.get("league") for row in report["predictions"]):
                        report["predictions"].append({**equivalent, "already_frozen": True})
                    continue
                if fixture.status != "scheduled":
                    report["no_predictions"].append({"league": league.key, "league_name": league.name, "home": fixture.home, "away": fixture.away, "reason": f"not scheduled: {fixture.status}"})
                    continue
                if not fixture.kickoff:
                    report["no_predictions"].append({"league": league.key, "league_name": league.name, "home": fixture.home, "away": fixture.away, "reason": "kickoff time missing or unverified"})
                    continue
                if fixture.kickoff <= now:
                    report["no_predictions"].append({"league": league.key, "league_name": league.name, "home": fixture.home, "away": fixture.away, "reason": "kickoff already passed; no retroactive pick"})
                    continue
                value = forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date())
                if value is None:
                    report["no_predictions"].append({"league": league.key, "league_name": league.name, "home": fixture.home, "away": fixture.away, "reason": "insufficient prior league or venue samples (30 league, 3 per venue)"})
                    continue
                selection = pick(value)
                if not selection:
                    report["no_predictions"].append({"league": league.key, "league_name": league.name, "home": fixture.home, "away": fixture.away, "reason": "no market clears its probability and 5-point baseline-edge gates"})
                    continue
                record = _record(fixture, league, selection, value, snapshot, now)
                state["fixtures"][fixture.key] = record
                report["predictions"].append(record)
    if action in {"auto", "settle"}:
        espn_cache = {}
        espn_errors = {}
        def global_finals(day: date) -> list[Final]:
            combined = {}
            for utc_day in (day - timedelta(days=1), day, day + timedelta(days=1)):
                if utc_day not in espn_cache:
                    try:
                        espn_cache[utc_day] = _espn(utc_day, mode, fixture_dir, client, now)
                    except SourceError as exc:
                        espn_errors[utc_day] = str(exc)
                        espn_cache[utc_day] = []
                for final in espn_cache[utc_day]:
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
                _hold(record, "SoccerStats fixture identity conflicts with frozen decision")
                report["errors"].append(f"{record.get('league_name', record['league'])}: fixture ID {record['fixture_id']} conflicts with the frozen fixture")
                report["settlements"].append(record)
                continue
            if fixture:
                _schedule_update(record, fixture, now)
                kickoff = datetime.fromisoformat(record["kickoff_utc"])
                if fixture.status == "postponed" and (settlement_policy == "crosscheck" or not fixture.league.startswith("espn:")):
                    _postponed(record, "ESPN" if fixture.league.startswith("espn:") else "SoccerStats")
                    report["settlements"].append(record)
                    continue
                if fixture.status in {"cancelled", "abandoned"} and (settlement_policy == "crosscheck" or not fixture.league.startswith("espn:")):
                    _void(record, fixture.status, "espn" if fixture.league.startswith("espn:") else "soccerstats", now)
                    report["settlements"].append(record)
                    continue
                if kickoff > now:
                    continue
            if settlement_policy == "crosscheck":
                day = kickoff.astimezone(SAST).date()
                finals = [row for row in global_finals(day) if _same_final(record, row)]
                if len(finals) > 1:
                    _hold(record, "ESPN returned duplicate matching fixtures")
                elif finals:
                    final = finals[0]
                    if final.status == "finished" and final.score is not None:
                        if fixture and fixture.status == "finished" and fixture.score is not None and fixture.score != final.score and not fixture.league.startswith("espn:"):
                            _hold(record, f"SoccerStats {fixture.score} disagrees with ESPN {final.score}")
                        else:
                            crosschecked = fixture and not fixture.league.startswith("espn:") and fixture.score == final.score
                            _grade(record, final.score, "espn_crosschecked" if crosschecked else "espn", now)
                            record["settlement_url"] = final.source_url
                            if final.event_id:
                                record["espn_event_id"] = final.event_id
                            if final.league_id:
                                record["espn_league_id"] = final.league_id
                    elif final.status == "void":
                        _void(record, final.detail or "ESPN explicitly reports void", "espn", now)
                    elif final.status == "postponed":
                        _postponed(record, "ESPN")
                    elif final.status == "unknown":
                        _hold(record, "ESPN reports a non-regulation or ambiguous status")
                    else:
                        record["hold_reason"] = "ESPN has no full-time result yet"
                elif fixture and fixture.status == "finished" and fixture.score is not None:
                    _grade(record, fixture.score, "espn" if fixture.league.startswith("espn:") else "soccerstats", now)
                    record["settlement_url"] = fixture.source_url
                else:
                    record["hold_reason"] = "ESPN final not found; not graded"
            elif fixture and fixture.status == "finished" and fixture.score is not None and not fixture.league.startswith("espn:"):
                _grade(record, fixture.score, "soccerstats", now)
                record["settlement_url"] = fixture.source_url
            else:
                record["hold_reason"] = "SoccerStats has no full-time result yet"
            report["settlements"].append(record)
        for error in espn_errors.values():
            if error not in report["warnings"]:
                report["warnings"].append(error)
    if action == "benchmark":
        for league in selected:
            fixtures = fixtures_by_league.get(league.key)
            if fixtures:
                report["benchmark"][league.key] = benchmark(fixtures, as_of_day=now.astimezone(SAST).date())
    report["metrics"] = _metrics(state)
    if action != "benchmark":
        atomic_json(state_path, state)
        atomic_json(state_path.parent / "metrics.json", report["metrics"])
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / "latest.json", report)
    atomic_json(output / "benchmark.json", report["benchmark"])
    (output / "latest.md").write_text(_markdown(report), encoding="utf-8")
    return report, not report["errors"]

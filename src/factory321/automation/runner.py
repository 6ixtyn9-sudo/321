"""Automatic prediction, immutable decisions, settlement and reporting."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from . import goalie_probe, segments, sports_model
from .calibration import VERSION as CALIBRATION_VERSION
from .calibration import (
    Calibration,
    _valid_selection,
    compact_summary,
    compatible_version,
    frozen_observations,
    frozen_raw_probability,
    merge_observations,
)
from .espn import EspnData, add_history, discover, raw_paths
from .lifecycle import devigged_implied, tier_panel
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
from .presentation import (
    DEFAULT_FREEZE_BEFORE_MINUTES,
    DEFAULT_FREEZE_OPENS_BEFORE_HOURS,
    LATE_FREEZE_BEFORE_MINUTES,
    _auto_ticket,
    _calibration_lines,
    _combo_note,
    _freeze_opens_window,
    _freeze_window,
    _markdown,
    _plain_latest,
    _same_event_identity,
    _ticket_counts,
    _ticket_coverage,
    _ticket_day,
    _ticket_performance,
    _ticket_reasons,
    _ticket_sports,
    _ticket_unique,
    derive_tickets,
    local_text,
    ticket_document,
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
    espn_summary_url,
    espn_url,
    filter_leagues,
    league_from_path,
    normalise_team,
    parse_espn,
    parse_summary_odds,
    team_matches,
)
from .sports import SPORTS, SUPPORTED_SPORTS, league_sport, requested_sports

# ``_calibration_lines`` and ``_combo_note`` are re-exported for existing
# callers/tests that import them from the runner package namespace.
__all__ = [
    "DEFAULT_FREEZE_BEFORE_MINUTES",
    "DEFAULT_FREEZE_OPENS_BEFORE_HOURS",
    "DEFAULT_OUTPUT",
    "DEFAULT_STATE",
    "_calibration_lines",
    "_combo_note",
    "_prior_dynamic_soccer_label",
    "_same_event_match",
    "_ticket_day",
    "_ticket_unique",
    "atomic_json",
    "load_state",
    "run",
]

STATE_VERSION = 1
DEFAULT_STATE = Path("data/automation/ledger.json")
DEFAULT_OUTPUT = Path("data/automation/reports")
DEFAULT_PICKS_DIR = Path("data")
PICKS_PATTERN = "PICKS_????-??-??.txt"
PICKS_RESET_NOTE = "Only decisions from the current ESPN model are published; an empty ledger is not backfilled from old files."


def utc_text(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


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
    """True for descriptive soccer labels issued before the current model.

    Such frozen decisions are retained (they were published), but they are
    migrations of older models, not evidence for the current one: callers
    must not restore their calibration feedback into ``MODEL_VERSION``.
    """
    if not isinstance(value, str):
        return False
    return (
        value == "soccer-dynamic"
        or value.startswith("soccer-dynamic-")
        or bool(re.fullmatch(r"soccer-dc-[A-Za-z]\d+\.[1-9]\d*", value))
    )


def _valid_probability_value(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1 and math.isfinite(value)


def load_state(path: Path) -> dict:
    """Load and validate the append-only decision ledger.

    A corrupt or tampered ledger is rejected loudly (``ValueError``) before
    anything is written, so a bad file can never be silently ``repaired`` by
    overwriting frozen decisions. Records from older soccer models are kept
    as published evidence but tagged with ``model_version_at_issuance`` so
    their outcomes never feed calibration for a different model version.
    """
    if not path.exists():
        return {"schema_version": STATE_VERSION, "fixtures": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != STATE_VERSION or not isinstance(data.get("fixtures"), dict):
        raise ValueError(f"invalid prediction ledger: {path}")
    if "ticket_days" in data and (not isinstance(data["ticket_days"], dict) or any(not isinstance(value, dict) for value in data["ticket_days"].values())):
        raise ValueError(f"invalid auto-ticket scan evidence: {path}")
    required = {"league", "fixture_id", "home", "away", "kickoff_utc", "market", "selection", "probability", "baseline", "result"}
    valid_results = {"pending", "hold", "win", "loss", "void"}
    dropped_records: list[str] = []
    dropped_prior_records: list[str] = []
    for key, record in list(data["fixtures"].items()):
        if not isinstance(record, dict) or not required.issubset(record) or key != f"{record['league']}:{record['fixture_id']}":
            raise ValueError(f"invalid prediction ledger record: {key}")
        if not all(isinstance(record[field], str) and record[field] for field in ("league", "fixture_id", "home", "away", "kickoff_utc", "market", "selection")):
            raise ValueError(f"invalid prediction ledger record: {key}")
        if not _valid_probability_value(record["probability"]) or not _valid_probability_value(record["baseline"]):
            raise ValueError(f"invalid probability in prediction ledger record: {key}")
        if "raw_probability" in record and record["raw_probability"] is not None and not _valid_probability_value(record["raw_probability"]):
            raise ValueError(f"invalid raw probability in prediction ledger record: {key}")
        if record.get("result") not in valid_results:
            raise ValueError(f"invalid result in prediction ledger record: {key}")
        score = record.get("score")
        if score is not None and (not isinstance(score, (list, tuple)) or len(score) != 2 or not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in score)):
            raise ValueError(f"invalid score in prediction ledger record: {key}")
        try:
            kickoff = datetime.fromisoformat(record["kickoff_utc"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid kickoff in prediction ledger record: {key}") from exc
        if kickoff.tzinfo is None:
            raise ValueError(f"kickoff without timezone in prediction ledger record: {key}")
        sport = record.get("sport") or league_sport(record["league"])
        if not record["league"].startswith("espn:"):
            dropped_records.append(key)
            del data["fixtures"][key]
            continue
        if not _valid_selection(sport, record["market"], record["selection"]):
            raise ValueError(f"invalid market/selection in prediction ledger record: {key}")
        if sport == "soccer" and record.get("model_version") != MODEL_VERSION:
            if not (_prior_dynamic_soccer_label(record.get("model_version")) and isinstance(record.get("form"), dict) and isinstance(record.get("selection_evidence"), dict)):
                dropped_records.append(key)
                dropped_prior_records.append(key)
                del data["fixtures"][key]
                continue
            record.setdefault("model_version_at_issuance", record.get("model_version"))
            record["model_version"] = MODEL_VERSION
        # Winner-model migration, mirroring the soccer path above: stamp the
        # issuing version BEFORE rewriting model_version, so _is_current_model
        # never re-attributes picks from an older winner model to the current
        # one. (Earliest winner records carry "espn-winner" with no trailing
        # hyphen; a previous startswith("espn-winner-") test never fired.)
        if sport in SPORTS and str(record.get("model_version", "")).startswith("espn-winner"):
            record.setdefault("model_version_at_issuance", record.get("model_version"))
            record["model_version"] = sports_model.MODEL_VERSION
        calibration = record.get("calibration")
        if isinstance(calibration, dict) and compatible_version(calibration.get("version")):
            calibration["version"] = CALIBRATION_VERSION
    if isinstance(data.get("calibration"), dict):
        summary = compact_summary(data["calibration"])
        if compatible_version(summary.get("version")):
            summary["version"] = CALIBRATION_VERSION
        scopes = summary.get("scopes", {})
        scopes = scopes if isinstance(scopes, dict) else {}
        if not any(isinstance(key, str) and key.startswith("soccer:") for key in scopes):
            summary.pop("soccer_model_version", None)
        elif summary.get("soccer_model_version") != MODEL_VERSION:
            # The soccer model changed: curves fitted to the old raw
            # distribution are stale and must not be restored into the new
            # model, whatever markets they cover.
            summary["scopes"] = {key: value for key, value in scopes.items() if not key.startswith("soccer:")}
            summary.pop("soccer_model_version", None)
        if summary.get("soccer_model_version") != MODEL_VERSION and isinstance(summary.get("restored_scopes"), list):
            summary["restored_scopes"] = [key for key in summary["restored_scopes"] if not key.startswith("soccer:")]
        data["calibration"] = summary
    if isinstance(data.get("ticket_days"), dict):
        tickets = {}
        for key, value in data["ticket_days"].items():
            if not value.get("sports") or "soccer" not in value["sports"] or value.get("soccer_model_version") == MODEL_VERSION:
                tickets[key] = value
            # No-pick scan evidence from a superseded soccer model does not
            # carry over: the next scan under the current model decides
            # afresh instead of preserving the old model's empty scan.
        data["ticket_days"] = tickets
    if dropped_records:
        data["_dropped_records"] = dropped_records
    if dropped_prior_records:
        data["_dropped_prior_records"] = dropped_prior_records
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
        sport = next((key for key, config in SPORTS.items() if f"/{config.path}/" in url), "soccer")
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


# Ticket stakes layer (design issue #28): one family, paper only, refusal is
# the feature. Rules are forward-only — a rule applies only to picks frozen
# on/after its effective_from date, and the freeze-time stamp records the rule
# version, so later changes can never rewrite a past ticket.
TICKET_RULES = (
    {"version": "ticket-standard", "effective_from": "2026-12-29", "min_ev": 0.05, "max_legs": 4, "max_tickets": 4, "max_per_league": 2, "max_ece_pp": 5.0, "markets": ("winner", "1x2", "double_chance")},
    # Hit-rate rule (2026-12-30): EV-gating selected the legs the book
    # disagreed with most — exactly where the model is most likely wrong.
    # Legs now qualify on model probability (hit rate) alone — calibrated
    # probability, except NBA winner legs which gate on raw probability
    # (see _ticket_stamp); the ticket must still pay: combined odds
    # at/above cover_multiple (a hit returns >= cover_multiple x stake)
    # with at least two legs, built as the best-EV subset reaching the
    # cover. EV remains stamped for accounting/ROI, never as the gate.
    {"version": "ticket-hitrate", "effective_from": "2026-12-30", "min_probability": 0.65, "cover_multiple": 2.5, "max_legs": 4, "max_tickets": 4, "max_per_league": 2, "max_ece_pp": 5.0, "markets": ("winner", "1x2", "double_chance")},
    # Cover-legged hit-rate rule (2026-12-31, pre-registered): at the 65%
    # gate, qualified legs price ~1.2x, so <=4 legs seldom reach the 2.5x
    # cover (typical 4-leg pools multiply to ~2.1-2.3x) and tickets almost
    # never issued. Legs may now qualify as fillers at >= 55% (raw for NBA
    # winner legs, as anchors do); a ticket still needs >= 3 anchor legs
    # at >= 65% and combined odds >= 2.5x within the same caps. Owner
    # review checkpoint: at 10 issued cover-rule tickets, compare the hit
    # rate against odds-implied rates before any further change.
    {"version": "ticket-hitrate-cover", "effective_from": "2026-12-31", "min_probability": 0.65, "filler_min_probability": 0.55, "min_anchors": 3, "cover_multiple": 2.5, "max_legs": 4, "max_tickets": 4, "max_per_league": 2, "max_ece_pp": 5.0, "markets": ("winner", "1x2", "double_chance")},
)
TICKET_SUSPENSION_MIN_SETTLED = 20
# The loss limit is an average per settled ticket, not an absolute total:
# flat 1u tickets lose at most 1.0u each, so an absolute -20u bound at 20
# settled could only trigger on a 20/20 wipeout. -0.30u per settled ticket
# (i.e. <= -6.0u over the first 20) triggers on a genuinely bad run instead.
TICKET_SUSPENSION_MAX_UNITS_PER_SETTLED = -0.30
TICKET_VERDICT_MIN_SETTLED = 30

# GitHub Actions scheduled runs are best-effort and get dropped for hours
# (observed 2026-12-28: scheduled slots missing for 16h). Runs are now
# dispatched hourly at :17 UTC by an external scheduler (cron-job.org
# workflow_dispatch; the committed workflow has no GitHub schedule
# trigger), so a gap beyond 4.5h means several consecutive dispatches
# were missed. When a scan
# finally runs after such a gap, a pick whose freeze window opened and
# closed during the gap may still freeze late — until 15 minutes before
# kickoff, flagged in the ledger. Anything at/after kickoff is never frozen
# retroactively, gap or not.
SCAN_GAP_THRESHOLD = timedelta(hours=4.5)


def _ticket_rule(day: date) -> dict | None:
    active = None
    for rule in TICKET_RULES:
        if rule["effective_from"] <= day.isoformat():
            active = rule
    return active


_SPORT_STRENGTH_PRIOR_SETTLED = 10.0


def _sport_strengths(state: dict) -> dict[str, dict]:
    """Per-sport settled-evidence strength at freeze time (ticket stamps).

    Strength is the settled hit-rate delta over the mean model
    probability (percentage points; the same evidence base as the
    by-sport metrics), shrunk by n/(n+prior) so a one-pick sport cannot
    outrank an established one on noise: n=1 keeps ~9% of its raw delta,
    n=17 keeps ~63%, n=45 keeps ~82%. Computed once per run from the
    ledger as loaded and stamped onto every ticket attempt (None when
    the sport has no settled evidence), so ticket derivation can build
    its first ticket from the strongest sport without ever consulting
    live state — a ticket diluted with a deeply negative sport (the
    first ticket paired NBA legs at +16.9pp settled delta with an NHL
    leg from a sport at -12pp) is exactly what this prevents.
    """
    settled: dict[str, list[dict]] = {}
    for row in (state or {}).get("fixtures", {}).values():
        if row.get("result") not in ("win", "loss"):
            continue
        probability = row.get("probability")
        if not isinstance(probability, (int, float)) or isinstance(probability, bool):
            continue
        settled.setdefault(row.get("sport") or league_sport(row["league"]), []).append(row)
    strengths: dict[str, dict] = {}
    for sport, rows in settled.items():
        wins = sum(row["result"] == "win" for row in rows)
        delta_pp = (wins / len(rows) - sum(float(row["probability"]) for row in rows) / len(rows)) * 100
        strengths[sport] = {
            "score": round(delta_pp * len(rows) / (len(rows) + _SPORT_STRENGTH_PRIOR_SETTLED), 4),
            "settled": len(rows),
            "delta_pp": round(delta_pp, 4),
        }
    return strengths


def _stamp_number(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _stamp_adjustment_pp(selection) -> float | None:
    """Calibration haircut in pp: 100 * (calibrated - raw); negative = haircut.

    Sign convention fixed by the stamp schema (factor programme F1): the
    calibration block's ``adjustment_pp`` is already (final - raw) * 100.
    ``None`` when no calibration block was applied — never 0.0, which
    would falsely claim "curve left it unchanged" when no curve existed
    (models that set raw == probability by construction must not stamp a
    fabricated zero; adjustment segments additionally require the
    stamped curve ECE to be present).
    """
    info = getattr(selection, "calibration", None)
    if not isinstance(info, dict):
        return None
    stamped = _stamp_number(info.get("adjustment_pp"))
    if stamped is not None:
        return round(stamped, 3)
    raw = _stamp_number(getattr(selection, "raw_probability", None))
    probability = _stamp_number(getattr(selection, "probability", None))
    if raw is None or probability is None:
        return None
    return round(100.0 * (probability - raw), 3)


def _stamp_rest_evidence(form_evidence: dict | None, context: dict | None) -> dict:
    """Rest/form evidence for ticket stamps (evidence only, never gated).

    Rest days are integer calendar days since the team's previous finished
    game — the same semantics as the US model's rest term — whichever path
    (freeze context stamp for all sports, or US model form dict) supplied
    them, so bucket membership never depends on the data path. The raw
    fractional value stays in the context stamp untouched. ``rest_elo``,
    ``blend_weight`` and an ``ok`` form status come only from the US model
    form dict (identified by its ``rest_elo`` key; the soccer form dict
    carries a different blend and must not claim US semantics). Missing
    evidence is None, never 0 days.
    """

    def _rest_day_int(value) -> int | None:
        number = _stamp_number(value)
        return math.floor(number) if number is not None else None

    form = form_evidence if isinstance(form_evidence, dict) else {}
    ctx = context if isinstance(context, dict) else {}
    ctx_home = ctx.get("home") if isinstance(ctx.get("home"), dict) else {}
    ctx_away = ctx.get("away") if isinstance(ctx.get("away"), dict) else {}
    rest_home = _rest_day_int(ctx_home.get("rest_days"))
    if rest_home is None:
        rest_home = _rest_day_int(form.get("rest_days_home"))
    rest_away = _rest_day_int(ctx_away.get("rest_days"))
    if rest_away is None:
        rest_away = _rest_day_int(form.get("rest_days_away"))
    us_form = "rest_elo" in form
    if us_form:
        form_status = "ok"
    elif ctx.get("history_finished_games"):
        form_status = "partial_history"
    elif ctx:
        form_status = "no_history"
    else:
        form_status = None
    return {
        "rest_days_home": rest_home,
        "rest_days_away": rest_away,
        "rest_delta_days": (rest_home - rest_away) if rest_home is not None and rest_away is not None else None,
        "rest_elo": _stamp_number(form.get("rest_elo")) if us_form else None,
        "blend_weight": _stamp_number(form.get("blend_weight")) if us_form else None,
        "form_status": form_status,
    }


def _ticket_stamp(fixture: Fixture, selection, sport: str, now: datetime, calibration, suspended: bool, sport_strengths: dict | None = None, form_evidence: dict | None = None, context: dict | None = None) -> dict:
    """Gate evidence stamped at freeze for every pick; derivation reads only this.

    The attempt is stamped even when no price was captured (priced=False,
    decimal/ev None): an absent stamp must never leave "the odds feed gave
    nothing" indistinguishable from "the pick was never assessed".

    Stamp schema policy (additive only): fields may be added freely, but
    existing fields are never removed, renamed, or semantically changed.
    New semantics get a new descriptively-named field. An absent field
    (older stamps) must mean the same downstream as the field's None
    default; if a future field cannot satisfy that, it needs its own
    presence marker. Era detection is therefore by field presence plus
    the issue timestamp, never by an ordinal schema marker.
    """
    odds = _selection_odds(fixture, selection)
    priced = odds is not None
    rule = _ticket_rule(now.astimezone(SAST).date())
    curve = calibration.curve(sport, selection.market) if calibration is not None else None
    ece = curve.expected_calibration_error if curve is not None else None
    ev = selection.probability * odds["decimal"] - 1 if priced else None
    # Margin-free implied basis for the Phase 0 lifecycle panel
    # (evidence only; derivation never reads it). Derived legs are
    # margin-free by construction; direct legs devig against the full
    # captured moneyline retained in the odds snapshot, or stay None.
    implied_devig = devigged_implied(
        market=selection.market, selection=selection.selection,
        decimal=odds["decimal"] if priced else None,
        derived=bool(priced and odds.get("derived")),
        moneyline=odds.get("moneyline") if priced else None)
    eligible = bool(priced and rule and selection.market in rule["markets"] and curve is not None and curve.active and ece is not None and ece * 100 <= rule["max_ece_pp"])
    # Qualification gate is rule-shaped: hit-rate rules gate on model
    # probability and never consult EV; EV rules gate on EV as before.
    # NBA winner legs gate on the RAW probability: the persisted gate x
    # calibration replay (benchmark.json) shows calibration degrades
    # NBA selection — the raw-gated subset won 70.59% (n=102) against
    # 65.32% (n=173) for the calibrated gate, and raw scores better
    # than calibrated on the calibrated gate's own picks. The stamp
    # records which probability gated (``gate_source``; absent on older
    # stamps, which always meant calibrated) so late price capture
    # re-gates identically.
    min_probability = rule.get("min_probability") if rule else None
    filler_min_probability = rule.get("filler_min_probability") if rule else None
    gate_source = "calibrated"
    anchor = False
    if min_probability is not None:
        gate_probability = selection.probability
        if sport == "nba":
            raw_probability = getattr(selection, "raw_probability", None)
            if isinstance(raw_probability, (int, float)) and not isinstance(raw_probability, bool):
                gate_probability = float(raw_probability)
                gate_source = "raw"
        anchor = gate_probability >= min_probability
        # Cover-legged rules: legs below the anchor gate may still qualify
        # as fillers at the lower filler gate; anchor stays stamped either
        # way so derivation can count the >= min_anchors anchor legs a
        # ticket needs. Plain hit-rate rules have no filler tier.
        gate_passes = gate_probability >= (filler_min_probability if filler_min_probability is not None else min_probability)
    elif rule:
        gate_passes = ev is not None and ev >= rule["min_ev"]
    else:
        gate_passes = False
    strength = (sport_strengths or {}).get(sport) or {}
    return {
        "rule": rule["version"] if rule else None,
        "effective_from": rule["effective_from"] if rule else None,
        "min_ev": rule.get("min_ev") if rule else None,
        "min_probability": min_probability,
        "filler_min_probability": filler_min_probability,
        "min_anchors": rule.get("min_anchors") if rule else None,
        "anchor": anchor,
        "gate_source": gate_source,
        "cover_multiple": rule.get("cover_multiple") if rule else None,
        "max_legs": rule["max_legs"] if rule else None,
        "max_per_league": rule.get("max_per_league") if rule else None,
        "max_tickets": rule.get("max_tickets") if rule else None,
        "priced": priced,
        "book": odds["book"] if priced else None,
        "decimal": odds["decimal"] if priced else None,
        "derived": bool(priced and odds.get("derived")),
        "implied_devig": round(implied_devig, 6) if implied_devig is not None else None,
        "ev": round(ev, 6) if ev is not None else None,
        "ece_pp": round(ece * 100, 3) if ece is not None else None,
        "sport_strength": strength.get("score"),
        "sport_settled": strength.get("settled"),
        "calibration_active": bool(curve is not None and curve.active),
        "eligible": eligible,
        "qualifies": bool(priced and eligible and gate_passes and not suspended),
        "suspended": suspended,
        # Factor evidence (Phase 0): recorded at freeze, read by nothing
        # in derivation. _capture_missing_price updates this dict in place,
        # so these freeze-time fields ride through a later price capture
        # untouched and are never recomputed.
        "adjustment_pp": _stamp_adjustment_pp(selection),
        **_stamp_rest_evidence(form_evidence, context),
    }


def _selection_odds(fixture: Fixture, selection) -> dict | None:
    """Freeze-time price snapshot for moneyline-equivalent selections.

    Winner/1x2 selections map directly onto the captured book
    moneyline. Double-chance selections -- the majority of soccer
    picks, with no quoted ESPN price of their own -- are priced by
    devigging that same captured 1x2 moneyline proportionally (each
    side's implied probability normalised by the book sum): the
    derived price carries no margin, so EV against it is strictly
    harder to clear than against any quoted double-chance price would
    be. Derivation needs all three sides captured; anything less
    stays unpriced, as do combo/total/BTTS legs. Derived snapshots are
    stamped derived=True with the captured moneyline retained as
    evidence, so a derived price is never mistaken for a book quote.
    """
    quotes = fixture.odds or {}
    moneyline = {key: round(float(quotes[key]), 4) for key in ("home", "away", "draw") if isinstance(quotes.get(key), (int, float)) and not isinstance(quotes.get(key), bool)}
    if selection.market == "double_chance":
        covered = {"1X": ("home", "draw"), "X2": ("draw", "away"), "12": ("home", "away")}.get(selection.selection)
        if covered is None or any(side not in moneyline or moneyline[side] <= 1 for side in ("home", "away", "draw")):
            return None
        implied = {side: 1.0 / moneyline[side] for side in ("home", "away", "draw")}
        derived = sum(implied.values()) / sum(implied[side] for side in covered)
        snapshot = {"book": f"implied from captured 1x2 ({quotes.get('book') or 'ESPN book'})", "selection": selection.selection, "decimal": round(derived, 4), "moneyline": moneyline, "derived": True}
    elif selection.market in ("winner", "1x2"):
        side = {"home": "home", "away": "away", "1": "home", "X": "draw", "2": "away"}.get(selection.selection)
        price = quotes.get(side) if side else None
        if side is None or not isinstance(price, (int, float)) or isinstance(price, bool):
            return None
        snapshot = {"book": quotes.get("book") or "ESPN book", "selection": selection.selection, "decimal": round(float(price), 4), "moneyline": moneyline, "derived": False}
    else:
        return None
    # Provenance pass-through: odds attached from the summary pickcenter
    # fallback carry source="summary_pickcenter" on the fixture; board
    # odds carry no source key, so existing snapshots are unchanged.
    if isinstance(quotes.get("source"), str):
        snapshot["source"] = quotes["source"]
    return snapshot


# Price waiting (adapted from Bullion's candidate-before-cutoff design).
# Bullion scans before its tip-anchored cutoff are candidate evidence only
# and its forecasts require a pre-tip quote, so a decision can never freeze
# on an unpriced snapshot while a later scan can still price it. 321 freezes
# per fixture, so the port is per pick: a pricable selection (winner/1x2/
# double-chance — the markets ``_selection_odds`` can ever price) with no
# usable moneyline is re-decided at later scans instead of freezing
# unpriced on first sight in the window. Markets that can never carry a
# moneyline price (BTTS/combos/totals) freeze as before: waiting cannot
# price them and could only lose the pick.
#
# The wait is bounded so a deferred pick is never lost to the cadence:
# deferral stops inside the final PRICE_WAIT_NOT_BEFORE_MINUTES before
# kickoff, and stops whenever the freeze deadline is within one observed
# scan interval (plus a safety margin) — the next scan is then the last
# realistic chance to freeze at all. A pick that still freezes unpriced
# can capture a price at a later pre-deadline scan (see
# ``_capture_missing_price``); its selection and probability never change.
# Note the effective price-capture stop (120 minutes before kickoff) is
# earlier than the 60-minute freeze deadline, so information arriving
# inside the final two hours (e.g. confirmed starters) can never enter
# a stamp or a captured price.
_PRICABLE_MARKETS = ("winner", "1x2", "double_chance")
PRICE_WAIT_NOT_BEFORE_MINUTES = 120
PRICE_WAIT_DEFAULT_SCAN_INTERVAL = timedelta(hours=3)
PRICE_WAIT_SAFETY = timedelta(minutes=30)


def _ticket_rule_by_version(version: str | None) -> dict | None:
    for rule in TICKET_RULES:
        if rule["version"] == version:
            return rule
    return None


def _scan_interval(previous_scan_at: datetime | None, now: datetime) -> timedelta:
    """Observed scan cadence, clamped; the 3-hour schedule is the prior."""
    if previous_scan_at is None or previous_scan_at > now:
        return PRICE_WAIT_DEFAULT_SCAN_INTERVAL
    interval = now - previous_scan_at
    return min(max(interval, timedelta(minutes=30)), timedelta(hours=6))


def _awaiting_price(fixture: Fixture, selection, now: datetime, freeze_before_minutes: int, previous_scan_at: datetime | None, late_freeze: bool = False) -> bool:
    """True when a pricable pick should wait for a price instead of freezing.

    Fail-safe direction is always "freeze": a late freeze after a scan
    gap, the final two hours, or a deadline inside one scan interval
    (observed cadence, or the 3-hour schedule prior when none is known)
    all freeze now rather than risk losing the pick entirely.
    """
    if late_freeze or fixture.kickoff is None or selection.market not in _PRICABLE_MARKETS:
        return False
    if _selection_odds(fixture, selection) is not None:
        return False
    if now >= fixture.kickoff - timedelta(minutes=PRICE_WAIT_NOT_BEFORE_MINUTES):
        return False
    deadline = fixture.kickoff - timedelta(minutes=freeze_before_minutes)
    return deadline - now > _scan_interval(previous_scan_at, now) + PRICE_WAIT_SAFETY


def _summary_fallback_odds(client, fixture: Fixture, mode: str, cache: dict) -> dict | None:
    """Summary ``pickcenter`` moneyline for one fixture, once per run.

    Live mode only (fixture mode has no per-event summaries); failures and
    identity mismatches cache as ``None`` so a run pays one summary call
    per unpriced would-be pick, never one per scan retry.
    """
    if mode != "live" or client is None:
        return None
    if fixture.key not in cache:
        try:
            snapshot = client.get(espn_summary_url(fixture))
            payload = json.loads(snapshot.content)
        except (SourceError, ValueError):
            payload = None
        cache[fixture.key] = parse_summary_odds(payload, fixture)
    return cache[fixture.key]


def _with_summary_odds(client, fixture: Fixture, selection, mode: str, cache: dict) -> Fixture:
    """Attach summary-fallback odds when the scoreboard copy is unpriced."""
    if selection.market not in _PRICABLE_MARKETS or _selection_odds(fixture, selection) is not None:
        return fixture
    odds = _summary_fallback_odds(client, fixture, mode, cache)
    return replace(fixture, odds={**odds, "source": "summary_pickcenter"}) if odds else fixture


_PRICE_CAPTURE_KEYS = frozenset({
    "priced", "priced_at_freeze", "price_captured_at", "book", "decimal",
    "derived", "ev", "eligible", "qualifies", "anchor", "implied_devig",
})


def _capture_missing_price(record: dict, fixture: Fixture, now: datetime, client, mode: str, cache: dict) -> bool:
    """Fill an unpriced frozen stamp from a later pre-deadline price.

    The selection, frozen probability and issue time never change — only
    the price evidence joins the stamp, computed against the frozen
    probability and the freeze-time calibration gate already stamped
    (``calibration_active``/``ece_pp``/suspension), never live curves.
    Capture closes at the record's freeze deadline (kickoff − 15m for a
    late freeze after a scan gap), so a price can never be backfilled
    from in-play or post-match boards.
    """
    stamp = record.get("ticket")
    if not isinstance(stamp, dict) or stamp.get("priced"):
        return False
    if record.get("result") not in {"pending", "hold"} or record.get("market") not in _PRICABLE_MARKETS:
        return False
    if not fixture.kickoff or now >= fixture.kickoff:
        return False
    try:
        deadline = datetime.fromisoformat(str(record.get("freeze_deadline_utc") or "")).astimezone(UTC)
    except ValueError:
        return False
    if record.get("late_freeze_after_scan_gap"):
        if now > fixture.kickoff - timedelta(minutes=LATE_FREEZE_BEFORE_MINUTES):
            return False
    elif now > deadline:
        return False
    selection = SimpleNamespace(market=record.get("market"), selection=record.get("selection"))
    priced_fixture = _with_summary_odds(client, fixture, selection, mode, cache)
    odds = _selection_odds(priced_fixture, selection)
    probability = record.get("probability")
    if odds is None or not isinstance(probability, (int, float)) or isinstance(probability, bool):
        return False
    rule = _ticket_rule_by_version(stamp.get("rule"))
    ev = float(probability) * odds["decimal"] - 1
    eligible = bool(
        rule and record["market"] in rule["markets"]
        and stamp.get("calibration_active")
        and isinstance(stamp.get("ece_pp"), (int, float)) and not isinstance(stamp.get("ece_pp"), bool)
        and stamp["ece_pp"] <= rule["max_ece_pp"]
    )
    # Same rule-shaped gate as _ticket_stamp: hit-rate rules re-gate on the
    # frozen probability (the raw probability when the stamp says so,
    # as for NBA winner legs), EV rules on the captured price's EV.
    # Cover-legged rules re-gate at the filler tier and re-stamp the
    # anchor flag, exactly as at freeze.
    anchor = None
    if rule and rule.get("min_probability") is not None:
        gate_probability = float(probability)
        if stamp.get("gate_source") == "raw":
            raw_probability = record.get("raw_probability")
            if isinstance(raw_probability, (int, float)) and not isinstance(raw_probability, bool):
                gate_probability = float(raw_probability)
        anchor = gate_probability >= rule["min_probability"]
        filler_min_probability = rule.get("filler_min_probability")
        gate_passes = gate_probability >= (filler_min_probability if filler_min_probability is not None else rule["min_probability"])
    elif rule:
        gate_passes = ev >= rule["min_ev"]
    else:
        gate_passes = False
    captured_implied_devig = devigged_implied(
        market=record.get("market"), selection=record.get("selection"),
        decimal=odds["decimal"], derived=bool(odds.get("derived")),
        moneyline=odds.get("moneyline"))
    updates = {
        "priced": True,
        "priced_at_freeze": False,
        "price_captured_at": utc_text(now),
        "book": odds["book"],
        "decimal": odds["decimal"],
        "derived": bool(odds.get("derived")),
        "implied_devig": round(captured_implied_devig, 6) if captured_implied_devig is not None else None,
        "ev": round(ev, 6),
        "eligible": eligible,
        "qualifies": bool(eligible and gate_passes and not stamp.get("suspended")) if rule else False,
    }
    if anchor is not None:
        updates["anchor"] = anchor
    # Guard: capture may only ever add price evidence. Freeze-time fields
    # (selection, probabilities, adjustment/rest evidence, rule, issue
    # time) are immutable — if a future edit puts anything else in this
    # dict, capture refuses instead of silently rewriting the stamp.
    # Capture-once is already enforced above (priced stamps return False),
    # so the first captured price is the freeze price and never rotates.
    if not set(updates) <= _PRICE_CAPTURE_KEYS:
        return False
    stamp.update(updates)
    record["odds"] = {**odds, "captured_at": utc_text(now)}
    return True


# Freeze-time context stamps and settled-pick factor buckets: evidence
# only (no probability ever reads the stamp). The stamp is derived from
# the fetched history window before kickoff; _metrics() carries the
# buckets and presentation renders them in the existing reports.

_CONTEXT_VERSION = 1
_FACTOR_NO_STAMP = "no context stamp"
_FACTOR_UNKNOWN = "unknown/no context stamp"


def _history_when(row) -> datetime | None:
    kickoff = getattr(row, "kickoff", None)
    if kickoff is not None:
        # A naive kickoff must never crash an aware/naive comparison (or
        # silently sort wrong): parsers emit aware UTC, so naive means a
        # malformed row — assume UTC rather than fail the whole run.
        return kickoff if kickoff.tzinfo is not None else kickoff.replace(tzinfo=UTC)
    day = getattr(row, "day", None)
    return datetime.combine(day, time.min, tzinfo=SAST) if day is not None else None


def _context_points(own: int, opponent: int, sport: str) -> float:
    if sport == "soccer":
        return 3 if own > opponent else 1 if own == opponent else 0
    return 1.0 if own > opponent else 0.5 if own == opponent else 0.0


def _context_letter(own: int, opponent: int) -> str:
    return "W" if own > opponent else "D" if own == opponent else "L"


def _context_empty_team(name: str) -> dict:
    return {
        "name": name,
        "played": 0,
        "won": 0,
        "drawn": 0,
        "lost": 0,
        "goals_for": 0,
        "goals_against": 0,
        "goal_difference": 0,
        "points": 0,
        "ppg": None,
        "position": None,
        "ppg_position": None,
        "season_progress": None,
        "last5": {"games": 0, "points": 0, "won": 0, "drawn": 0, "lost": 0, "goals_for": 0, "goals_against": 0, "results": ""},
        "venue": {"played": 0, "points": 0, "goals_for": 0, "goals_against": 0},
        "rest_days": None,
        "streak": None,
    }


def _context_stamp(rows, fixture, sport: str) -> dict:
    """Table/form/rest context for one fixture, from finished history only.

    ``rows`` is the league's fetched fixture list (the same list the model
    forecasts from). Only matches strictly before this kickoff count, so
    the stamp is honest freeze-time evidence and can never leak the
    result being predicted. Positions are positions *within the fetched
    history window*, labelled as such — with a 120-day window they track
    recent league standing rather than reproducing the official table
    from round one.
    """
    kickoff = _history_when(fixture)
    home_key = normalise_team(fixture.home)
    away_key = normalise_team(fixture.away)
    stamp = {
        "version": _CONTEXT_VERSION,
        "basis": "fetched_history_window_before_kickoff",
        "history_finished_games": 0,
        "league_teams": 0,
        "max_played": 0,
        "home": _context_empty_team(fixture.home),
        "away": _context_empty_team(fixture.away),
        "h2h": {"meetings": 0, "home_wins": 0, "draws": 0, "away_wins": 0, "last": None},
    }
    if kickoff is None:
        return stamp
    finished = []
    seen_matches = set()
    for row in rows or []:
        # Only rows with a real kickoff can be proven to be before kickoff:
        # a scoreless-timestamp row dated today must never fall back to
        # midnight and sneak into the stamp (the stamp's no-leakage promise).
        if getattr(row, "kickoff", None) is None:
            continue
        when = _history_when(row)
        if when is None or when >= kickoff or getattr(row, "fixture_id", None) == fixture.fixture_id:
            continue
        score = getattr(row, "score", None)
        status = getattr(row, "status", None)
        if score is None or (status is not None and status != "finished"):
            continue
        # Dedupe by match identity, not only fixture_id: the same match
        # returned under a second event identity (or none) must count once
        # in the window table, exactly as settlement learned in PR #38.
        match_key = (normalise_team(row.home), normalise_team(row.away), when)
        if match_key in seen_matches:
            continue
        seen_matches.add(match_key)
        finished.append({
            "when": when,
            "day": getattr(row, "day", None).isoformat() if getattr(row, "day", None) is not None else when.astimezone(SAST).date().isoformat(),
            "home": row.home,
            "away": row.away,
            "home_key": normalise_team(row.home),
            "away_key": normalise_team(row.away),
            "home_goals": score[0],
            "away_goals": score[1],
        })
    finished.sort(key=lambda item: item["when"])

    table: dict[str, dict] = {}
    matches_by_team: dict[str, list[dict]] = defaultdict(list)
    for match in finished:
        for key, name, own, opponent, role in (
            (match["home_key"], match["home"], match["home_goals"], match["away_goals"], "home"),
            (match["away_key"], match["away"], match["away_goals"], match["home_goals"], "away"),
        ):
            entry = table.setdefault(key, {"name": name, "played": 0, "won": 0, "drawn": 0, "lost": 0, "goals_for": 0, "goals_against": 0, "points": 0.0})
            entry["played"] += 1
            entry["goals_for"] += own
            entry["goals_against"] += opponent
            entry["points"] += _context_points(own, opponent, sport)
            letter = _context_letter(own, opponent)
            entry[{"W": "won", "D": "drawn", "L": "lost"}[letter]] += 1
            matches_by_team[key].append({"when": match["when"], "role": role, "own": own, "opponent": opponent, "letter": letter})

    def _ranked(keyfn):
        # Shared ranks on exact key ties: tied teams must not be split
        # across a quartile boundary by alphabetical order alone.
        ordered = sorted(table.items(), key=lambda item: (*keyfn(item[1]), item[1]["name"]))
        ranks = {}
        previous_key = None
        previous_rank = 0
        for index, (key, entry) in enumerate(ordered):
            rank_key = keyfn(entry)
            previous_rank = previous_rank if rank_key == previous_key else index + 1
            previous_key = rank_key
            ranks[key] = previous_rank
        return ranks

    positions = _ranked(lambda e: (-e["points"], -(e["goals_for"] - e["goals_against"]), -e["goals_for"]))
    ppg_positions = _ranked(lambda e: (-(e["points"] / e["played"]) if e["played"] else 0.0, -e["points"]))

    def team_context(key: str, fallback_name: str, venue_role: str) -> dict:
        entry = table.get(key)
        team = _context_empty_team(entry["name"] if entry else fallback_name)
        if entry:
            team.update({
                "played": entry["played"],
                "won": entry["won"],
                "drawn": entry["drawn"],
                "lost": entry["lost"],
                "goals_for": entry["goals_for"],
                "goals_against": entry["goals_against"],
                "goal_difference": entry["goals_for"] - entry["goals_against"],
                "points": entry["points"],
                "ppg": round(entry["points"] / entry["played"], 3) if entry["played"] else None,
                "position": positions.get(key),
                "ppg_position": ppg_positions.get(key),
            })
        own_matches = matches_by_team.get(key, [])
        last5 = own_matches[-5:]
        team["last5"] = {
            "games": len(last5),
            "points": sum(_context_points(m["own"], m["opponent"], sport) for m in last5),
            "won": sum(m["letter"] == "W" for m in last5),
            "drawn": sum(m["letter"] == "D" for m in last5),
            "lost": sum(m["letter"] == "L" for m in last5),
            "goals_for": sum(m["own"] for m in last5),
            "goals_against": sum(m["opponent"] for m in last5),
            "results": "".join(m["letter"] for m in last5),
        }
        venue = [m for m in own_matches if m["role"] == venue_role]
        team["venue"] = {
            "played": len(venue),
            "points": sum(_context_points(m["own"], m["opponent"], sport) for m in venue),
            "goals_for": sum(m["own"] for m in venue),
            "goals_against": sum(m["opponent"] for m in venue),
        }
        if own_matches and own_matches[-1]["letter"]:
            streak_letter = own_matches[-1]["letter"]
            streak_count = 0
            for match in reversed(own_matches):
                if match["letter"] != streak_letter:
                    break
                streak_count += 1
            team["streak"] = {"result": streak_letter, "count": streak_count}
        if own_matches:
            # Rest since the last *played* match: a postponed fixture that
            # never happened exerts no effort and must not shorten it.
            team["rest_days"] = round((kickoff - own_matches[-1]["when"]).total_seconds() / 86400, 2)
        return team

    max_played = max((entry["played"] for entry in table.values()), default=0)
    home_ctx = team_context(home_key, fixture.home, "home")
    away_ctx = team_context(away_key, fixture.away, "away")
    for team in (home_ctx, away_ctx):
        if max_played and team["played"]:
            team["season_progress"] = round(team["played"] / max_played, 3)

    h2h_matches = [m for m in finished if {m["home_key"], m["away_key"]} == {home_key, away_key}]
    h2h = {"meetings": len(h2h_matches), "home_wins": 0, "draws": 0, "away_wins": 0, "last": None}
    for match in h2h_matches:
        home_goals, away_goals = (match["home_goals"], match["away_goals"]) if match["home_key"] == home_key else (match["away_goals"], match["home_goals"])
        if home_goals > away_goals:
            h2h["home_wins"] += 1
        elif home_goals < away_goals:
            h2h["away_wins"] += 1
        else:
            h2h["draws"] += 1
    if h2h_matches:
        last = h2h_matches[-1]
        h2h["last"] = {"day": last["day"], "home": last["home"], "away": last["away"], "score": [last["home_goals"], last["away_goals"]]}

    stamp.update({
        "history_finished_games": len(finished),
        "league_teams": len(table),
        "max_played": max_played,
        "home": home_ctx,
        "away": away_ctx,
        "h2h": h2h,
    })
    return stamp


def _factor_backed_side(record: dict) -> str | None:
    # Single source of truth lives in segments.backed_side (shared with
    # the derivation shadow flags); kept as a named wrapper for the
    # census band helpers below.
    return segments.backed_side(record)


def _factor_context_side(record: dict, side: str | None) -> dict | None:
    if side is None:
        return None
    context = record.get("context") or {}
    value = context.get(side)
    return value if isinstance(value, dict) and value else None


def _factor_position_band(record: dict, side: str | None) -> str:
    team = _factor_context_side(record, side)
    context = record.get("context") or {}
    position = team.get("position") if team else None
    league_teams = context.get("league_teams")
    if not isinstance(position, int) or not isinstance(league_teams, int) or not league_teams:
        return _FACTOR_NO_STAMP
    share = position / league_teams
    return "top quartile" if share <= 0.25 else "bottom quartile" if share >= 0.75 else "middle half"


def _factor_prob_band(record: dict) -> str:
    probability = record.get("probability") or 0.0
    if probability < 0.60:
        return "model <60%"
    if probability < 0.70:
        return "model 60-70%"
    if probability < 0.80:
        return "model 70-80%"
    return "model 80%+"


def _factor_edge_band(record: dict) -> str:
    edge = record.get("edge")
    if not isinstance(edge, (int, float)):
        return "unknown"
    pp = edge * 100
    return "edge <10pp" if pp < 10 else "edge 10-20pp" if pp < 20 else "edge 20pp+"


def _factor_calibration_band(record: dict) -> str:
    raw = record.get("raw_probability")
    probability = record.get("probability")
    if not isinstance(raw, (int, float)) or not isinstance(probability, (int, float)):
        return "unknown"
    adjustment = (probability - raw) * 100
    return "calibration <-2pp" if adjustment < -2 else "calibration -2..+2pp" if adjustment <= 2 else "calibration >+2pp"


def _factor_price_band(record: dict) -> str:
    decimal = (record.get("odds") or {}).get("decimal")
    probability = record.get("probability")
    if not isinstance(decimal, (int, float)) or decimal <= 1 or not isinstance(probability, (int, float)):
        return "unpriced"
    diff = (probability - 1.0 / decimal) * 100
    return "model below price" if diff < 0 else "model 0-10pp above price" if diff <= 10 else "model >10pp above price"


def _factor_backed_opponent(record: dict) -> tuple[str | None, str | None]:
    backed = _factor_backed_side(record)
    opponent = {"home": "away", "away": "home"}.get(backed or "")
    return backed, opponent


def _factor_position_gap(record: dict) -> str:
    backed, opponent = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _factor_context_side(record, backed), _factor_context_side(record, opponent)
    backed_pos = backed_ctx.get("position") if backed_ctx else None
    opponent_pos = opponent_ctx.get("position") if opponent_ctx else None
    if not isinstance(backed_pos, int) or not isinstance(opponent_pos, int):
        return _FACTOR_NO_STAMP
    gap = opponent_pos - backed_pos
    return "backed 5+ places higher" if gap >= 5 else "opponent 5+ places higher" if gap <= -5 else "within 4 places"


def _factor_motivation(record: dict) -> str:
    backed, opponent = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_band = _factor_position_band(record, backed)
    opponent_band = _factor_position_band(record, opponent)
    if backed_band == _FACTOR_NO_STAMP or opponent_band == _FACTOR_NO_STAMP:
        return _FACTOR_NO_STAMP
    backed_bottom = backed_band == "bottom quartile"
    opponent_bottom = opponent_band == "bottom quartile"
    if backed_bottom and opponent_bottom:
        return "both in bottom quartile"
    if opponent_bottom:
        return "opponent in bottom quartile, backed not"
    if backed_bottom:
        return "backed in bottom quartile, opponent not"
    return "neither in bottom quartile"


def _factor_diff_band(backed_value, opponent_value, low: float, high: float) -> str:
    if not isinstance(backed_value, (int, float)) or not isinstance(opponent_value, (int, float)):
        return _FACTOR_UNKNOWN
    diff = backed_value - opponent_value
    return f"under {low:g}" if diff < low else f"over {high:g}" if diff > high else f"{low:g}..{high:g}"


def _factor_rest_band(record: dict) -> str:
    backed, opponent = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _factor_context_side(record, backed), _factor_context_side(record, opponent)
    return _factor_diff_band(backed_ctx.get("rest_days") if backed_ctx else None, opponent_ctx.get("rest_days") if opponent_ctx else None, -2, 2)


def _factor_last5_band(record: dict) -> str:
    backed, opponent = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    backed_ctx, opponent_ctx = _factor_context_side(record, backed), _factor_context_side(record, opponent)
    backed_points = (backed_ctx.get("last5") or {}).get("points") if backed_ctx else None
    opponent_points = (opponent_ctx.get("last5") or {}).get("points") if opponent_ctx else None
    return _factor_diff_band(backed_points, opponent_points, -3, 3)


def _factor_progress_band(record: dict) -> str:
    backed, _ = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    team = _factor_context_side(record, backed)
    progress = team.get("season_progress") if team else None
    if not isinstance(progress, (int, float)):
        return _FACTOR_UNKNOWN
    return "first half of window" if progress < 0.5 else "late window (0.8+)" if progress >= 0.8 else "middle of window"


def _factor_h2h_band(record: dict) -> str:
    backed, _ = _factor_backed_opponent(record)
    if backed is None:
        return "no single backed team"
    h2h = (record.get("context") or {}).get("h2h") or {}
    last = h2h.get("last")
    if not isinstance(last, dict) or not last.get("score"):
        return "never met in window" if h2h.get("meetings") == 0 else _FACTOR_NO_STAMP
    if not last.get("home") or not last.get("away"):
        return _FACTOR_NO_STAMP
    score = last["score"]
    if score[0] == score[1]:
        return "last meeting drawn"
    last_home_is_record_home = normalise_team(str(last.get("home", ""))) == normalise_team(str(record.get("home", "")))
    winner_side = "home" if (score[0] > score[1]) == last_home_is_record_home else "away"
    return "backed won last meeting" if winner_side == backed else "opponent won last meeting"


_FACTOR_SECTIONS = (
    ("Sport", lambda r: str(r.get("sport") or "soccer"), ("soccer", "nba", "nfl", "nhl")),
    ("Market", lambda r: str(r.get("market") or "unknown"), ()),
    ("Model probability", _factor_prob_band, ("model <60%", "model 60-70%", "model 70-80%", "model 80%+")),
    ("Backed side", lambda r: _factor_backed_side(r) or "no single backed team", ("home", "away", "no single backed team")),
    ("Edge over baseline", _factor_edge_band, ("edge <10pp", "edge 10-20pp", "edge 20pp+", "unknown")),
    ("Calibration adjustment", _factor_calibration_band, ("calibration <-2pp", "calibration -2..+2pp", "calibration >+2pp", "unknown")),
    ("Price vs model", _factor_price_band, ("model below price", "model 0-10pp above price", "model >10pp above price", "unpriced")),
    ("Opponent table position (window)", lambda r: _factor_position_band(r, _factor_backed_opponent(r)[1]), ("top quartile", "middle half", "bottom quartile", _FACTOR_NO_STAMP)),
    ("Backed table position (window)", lambda r: _factor_position_band(r, _factor_backed_side(r)), ("top quartile", "middle half", "bottom quartile", _FACTOR_NO_STAMP)),
    ("Table-position gap", _factor_position_gap, ("backed 5+ places higher", "within 4 places", "opponent 5+ places higher", _FACTOR_NO_STAMP, "no single backed team")),
    ("Motivation mismatch (window quartile)", _factor_motivation, ("opponent in bottom quartile, backed not", "backed in bottom quartile, opponent not", "both in bottom quartile", "neither in bottom quartile", _FACTOR_NO_STAMP, "no single backed team")),
    ("Rest advantage (backed minus opponent)", _factor_rest_band, ("under -2", "-2..2", "over 2", _FACTOR_UNKNOWN, "no single backed team")),
    ("Last-5 points advantage (backed minus opponent)", _factor_last5_band, ("under -3", "-3..3", "over 3", _FACTOR_UNKNOWN, "no single backed team")),
    ("Season progress at freeze (backed)", _factor_progress_band, ("first half of window", "middle of window", "late window (0.8+)", _FACTOR_UNKNOWN, "no single backed team")),
    ("Last head-to-head meeting", _factor_h2h_band, ("backed won last meeting", "opponent won last meeting", "last meeting drawn", "never met in window", _FACTOR_NO_STAMP, "no single backed team")),
)


def _factor_buckets(records) -> dict:
    """Bucket settled picks by stamped context + record-derived factors.

    Each bucket reports picks/W/L, win rate, mean model probability and
    delta (actual win rate minus mean probability, pp). Presentation
    renders these; nothing here adjusts a probability. A persistent
    non-zero delta is where a genuine common win/loss factor would show.
    """
    settled = [r for r in records or [] if isinstance(r, dict) and r.get("result") in ("win", "loss")]
    sections = []
    for title, keyfn, order in _FACTOR_SECTIONS:
        buckets: dict[str, list[dict]] = defaultdict(list)
        for record in settled:
            buckets[keyfn(record)].append(record)
        rank = {label: index for index, label in enumerate(order)}
        section_buckets = []
        for label in sorted(buckets, key=lambda value: (rank.get(value, len(order)), value)):
            rows = buckets[label]
            wins = sum(row["result"] == "win" for row in rows)
            mean_probability = sum(float(row.get("probability") or 0.0) for row in rows) / len(rows)
            win_rate = wins / len(rows)
            section_buckets.append({
                "label": label,
                "picks": len(rows),
                "wins": wins,
                "losses": len(rows) - wins,
                "win_rate": round(win_rate, 4),
                "mean_probability": round(mean_probability, 4),
                "delta_pp": round((win_rate - mean_probability) * 100, 1),
                # Same collecting rule as the pre-registered segments:
                # counts are always recorded, deltas render only at
                # n >= MIN_N_DISPLAY (presentation enforces the hiding;
                # the values stay in metrics.json for audit).
                "display": f"collecting (n={len(rows)})" if len(rows) < segments.MIN_N_DISPLAY else "active",
            })
        sections.append({"title": title, "buckets": section_buckets})
    return {
        "settled": len(settled),
        "sections": sections,
        "segments": segments.segment_metrics(records),
        "rest_coverage": segments.rest_stamp_coverage(records),
    }


def _record(fixture: Fixture, league: League, selection, value, snapshot: Snapshot, now: datetime, freeze_before_minutes: int = DEFAULT_FREEZE_BEFORE_MINUTES, calibration=None, ticket_suspended: bool = False, late_freeze: bool = False, context: dict | None = None, sport_strengths: dict | None = None) -> dict:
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
    if late_freeze:
        record["late_freeze_after_scan_gap"] = True
    odds_snapshot = _selection_odds(fixture, selection)
    if odds_snapshot is not None:
        odds_snapshot["captured_at"] = utc_text(now)
        record["odds"] = odds_snapshot
    record["ticket"] = _ticket_stamp(fixture, selection, league_sport(league.key), now, calibration, ticket_suspended, sport_strengths=sport_strengths, form_evidence=getattr(value, "form", None), context=context if isinstance(context, dict) else None)
    # Freeze-time table/form/rest context (evidence only; never feeds the
    # probability that was just frozen). Always stamped, like the ticket
    # attempt, so absence is a fact about the record's age, not its review.
    record["context"] = context if isinstance(context, dict) else {}
    return record


def _same_fixture(record: dict, fixture: Fixture) -> bool:
    return team_matches(record["home"], fixture.home) and team_matches(record["away"], fixture.away)


def _no_prediction(league: League, fixture: Fixture, reason: str) -> dict:
    return {"league": league.key, "league_name": league.name, "sport": league_sport(league.key), "day": fixture.day.isoformat(), "home": fixture.home, "away": fixture.away, "reason": reason}


def _same_final(record: dict, final: Final) -> bool:
    return team_matches(record["home"], final.home, final.home_aliases) and team_matches(record["away"], final.away, final.away_aliases)


def _select_final(record: dict, matches: list) -> Final | None:
    """Pick the settlement final from team-name matches, or None if ambiguous.

    ESPN sometimes returns the same match twice across neighbouring date
    boards (and occasionally under a second event identity), so
    team-name matching alone can yield duplicates for an unambiguous final. An exact
    event-ID match with the frozen record wins outright; duplicates that
    agree on status and score collapse to one. Genuinely disagreeing
    duplicates return None and the record holds rather than grading blind.
    """
    if not matches:
        return None
    exact_ids = {record.get("espn_event_id"), record.get("fixture_id")} - {None, ""}
    exact = [final for final in matches if getattr(final, "event_id", None) in exact_ids]
    candidates = exact or matches
    # Agreeing duplicates collapse only when they also agree on kickoff:
    # the same match returned twice carries one kickoff, while two
    # coincidentally identical same-name events essentially never do.
    if len(candidates) > 1 and len({(c.status, c.score) for c in candidates}) == 1 and len({getattr(c, "kickoff", None) for c in candidates}) <= 1:
        candidates = candidates[:1]
    return candidates[0] if len(candidates) == 1 else None




def _same_event_match(record: dict, fixture: Fixture) -> bool:
    return _same_event_identity(record, fixture.league, fixture.home, fixture.away, fixture.kickoff)


def _schedule_update(record: dict, fixture: Fixture, now: datetime) -> None:
    if not fixture.kickoff or record.get("result") not in {"pending", "hold"}:
        return
    new_kickoff = utc_text(fixture.kickoff)
    if record.get("kickoff_utc") != new_kickoff:
        # Preserve every superseded stamp in the change entry: rewriting
        # freeze_deadline_* in place (or popping hold_reason) would erase
        # the original freeze-time evidence from an append-only ledger.
        record.setdefault("schedule_changes", []).append({
            "from": record.get("kickoff_utc"),
            "to": new_kickoff,
            "observed_at": utc_text(now),
            "previous": {
                "freeze_deadline_utc": record.get("freeze_deadline_utc"),
                "freeze_deadline_sast": record.get("freeze_deadline_sast"),
                "result": record.get("result"),
                "hold_reason": record.get("hold_reason"),
            },
        })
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
    actual = sports_model.winner_outcome(record["selection"], score) if record["market"] == "winner" else sports_model.combo_outcome(record["market"], record["selection"], score) if record["market"] in sports_model.WINNER_COMBO_MARKETS else outcome(record["market"], record["selection"], score)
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


def _is_current_model(row: dict) -> bool:
    sport = row.get("sport") or league_sport(row.get("league", ""))
    current = sports_model.MODEL_VERSION if sport in SPORTS else MODEL_VERSION
    issued = row.get("model_version_at_issuance") or row.get("model_version")
    return issued is None or issued == current


def _ticket_aggregate(records: list[dict]) -> dict:
    """Ticket-unit verdict: flat 1u per derived ticket, never per leg (issue #28 Q2)."""
    days: dict[str, list[dict]] = defaultdict(list)
    for row in records:
        kickoff = row.get("kickoff_utc")
        if not kickoff:
            continue
        try:
            day = datetime.fromisoformat(kickoff).astimezone(SAST).date().isoformat()
        except ValueError:
            continue
        days[day].append(row)
    # Overflow tickets each count as an issued 1u ticket; stamps frozen
    # before overflow existed derive exactly one ticket per day (above).
    tickets = [ticket for rows in days.values() for ticket in derive_tickets(rows)]
    settled = [ticket for ticket in tickets if ticket["status"] in ("won", "lost")]
    units = sum(ticket["units"] for ticket in settled)
    return {"issued": len(tickets), "settled": len(settled), "won": sum(ticket["status"] == "won" for ticket in tickets), "lost": sum(ticket["status"] == "lost" for ticket in tickets), "open": sum(ticket["status"] == "open" for ticket in tickets), "void": sum(ticket["status"] == "void" for ticket in tickets), "flat_roi_units": round(units, 4), "flat_roi_staked": len(settled), "flat_roi": round(units / len(settled), 4) if settled else None, "units_per_settled": round(units / len(settled), 4) if settled else None, "suspended": len(settled) >= TICKET_SUSPENSION_MIN_SETTLED and units <= TICKET_SUSPENSION_MAX_UNITS_PER_SETTLED * len(settled), "verdict": "insufficient_sample" if len(settled) < TICKET_VERDICT_MIN_SETTLED else ("positive" if units > 0 else "negative" if units < 0 else "tie")}


def _lifecycle_panel_lines(records: list[dict]) -> list[str]:
    """Phase 0 tier-panel evidence lines (render-only; acts on nothing).

    Issued-ticket attribution follows the stamps, not the calendar:
    a pool's trailing-14d issuance is credited to the rule governing
    the pool's LAST freeze (max ``issued_at`` among its stamped rows),
    because a SAST kickoff day routinely freezes across a rule
    boundary (e.g. the 2026-12-30 pool froze under two rules).
    """
    now = datetime.now(SAST)
    active = _ticket_rule(now.date())
    active_rule = active["version"] if active else None
    days: dict[str, list[dict]] = defaultdict(list)
    for row in records:
        kickoff = row.get("kickoff_utc")
        if not kickoff:
            continue
        try:
            day = datetime.fromisoformat(kickoff).astimezone(SAST).date().isoformat()
        except ValueError:
            continue
        days[day].append(row)
    window_start = (now.date() - timedelta(days=13)).isoformat()
    issued_leg_ids: set[str] = set()
    issuance: Counter = Counter()
    for day, rows in days.items():
        tickets = derive_tickets(rows)
        if not tickets:
            continue
        for ticket in tickets:
            for leg in ticket["legs"]:
                if leg.get("fixture_id"):
                    issued_leg_ids.add(leg["fixture_id"])
        if day < window_start:
            continue
        stamped = [row for row in rows if (row.get("ticket") or {}).get("rule")]
        if not stamped:
            continue
        pool_rule = max(stamped, key=lambda row: str(row.get("issued_at") or ""))["ticket"]["rule"]
        issuance[pool_rule] += len(tickets)
    known_rules = ["ticket-legacy", *[rule["version"] for rule in TICKET_RULES]]
    priced_stamps_14d: Counter = Counter()
    for row in records:
        stamp = row.get("ticket") or {}
        rule = stamp.get("rule")
        issued_at = str(row.get("issued_at") or "")
        if rule in known_rules and issued_at[:10] >= window_start and (
                stamp.get("priced") or isinstance(stamp.get("decimal"), (int, float))):
            priced_stamps_14d[rule] += 1
    panel = tier_panel(
        records, now=now, active_rule=active_rule,
        issued_leg_ids=issued_leg_ids,
        issuance_by_rule={rule: issuance.get(rule, 0) for rule in known_rules},
        priced_stamps_14d_by_rule=dict(priced_stamps_14d))
    return panel["lines"]


def _ticket_eligibility(records: list[dict]) -> dict:
    scopes: dict[str, dict] = {}
    for row in records:
        stamp = row.get("ticket") or {}
        if not stamp:
            continue
        scope = f"{row.get('sport') or league_sport(row['league'])}:{row['market']}"
        bucket = scopes.setdefault(scope, {"priced": 0, "unpriced": 0, "eligible": 0, "qualified": 0})
        bucket["priced" if stamp.get("priced", stamp.get("decimal") is not None) else "unpriced"] += 1
        bucket["eligible"] += bool(stamp.get("eligible"))
        bucket["qualified"] += bool(stamp.get("qualifies"))
    return scopes


def _ticket_suspended(state: dict) -> bool:
    return bool(_metrics(state).get("tickets", {}).get("suspended"))


def _metrics(state: dict) -> dict:
    """Live accuracy over settled frozen picks only.

    These aggregates never include walk-forward replay outcomes: replay
    diagnostics live in the calibration summary and benchmark sections, so
    a Brier score here always means "measured on picks that were frozen
    before kickoff and have since settled live".
    """
    records = list(state["fixtures"].values())
    def aggregate(rows: list[dict]) -> dict:
        counts = Counter(row.get("result", "pending") for row in rows)
        settled = [row for row in rows if row.get("result") in {"win", "loss"}]
        wins = sum(row["result"] == "win" for row in settled)
        model = sum((row["probability"] - int(row["result"] == "win")) ** 2 for row in settled)
        raw_values = [frozen_raw_probability(row) for row in settled]
        raw = sum((value - int(row["result"] == "win")) ** 2 for row, value in zip(settled, raw_values) if value is not None)
        baseline = sum((row["baseline"] - int(row["result"] == "win")) ** 2 for row in settled)
        priced = [row for row in settled if isinstance((row.get("odds") or {}).get("decimal"), (int, float))]
        roi_units = sum((float(row["odds"]["decimal"]) - 1) if row["result"] == "win" else -1.0 for row in priced)
        return {"issued": len(rows), "pending": counts["pending"] + counts["hold"], "won": wins, "lost": len(settled) - wins, "void": counts["void"], "settled": len(settled), "current_model_settled": sum(_is_current_model(row) for row in settled), "priced_settled": len(priced), "flat_roi_units": round(roi_units, 4), "flat_roi_staked": len(priced), "flat_roi": round(roi_units / len(priced), 4) if priced else None, "evidence": "settled_frozen_picks_only", "hit_rate": round(wins / len(settled), 4) if settled else None, "model_brier": round(model / len(settled), 5) if settled else None, "calibrated_model_brier": round(model / len(settled), 5) if settled else None, "raw_model_brier": round(raw / len(settled), 5) if settled and all(value is not None for value in raw_values) else None, "baseline_brier": round(baseline / len(settled), 5) if settled else None, "verdict": "insufficient_sample" if len(settled) < 30 else "model_better" if model < baseline else "baseline_better" if baseline < model else "tie"}
    by_league = defaultdict(list)
    by_market = defaultdict(list)
    by_sport = defaultdict(list)
    for row in records:
        by_league[row["league"]].append(row)
        by_market[row["market"]].append(row)
        by_sport[row.get("sport") or league_sport(row["league"])].append(row)
    return {"overall": aggregate(records), "by_league": {key: aggregate(rows) for key, rows in sorted(by_league.items())}, "by_market": {key: aggregate(rows) for key, rows in sorted(by_market.items())}, "by_sport": {key: aggregate(rows) for key, rows in sorted(by_sport.items())}, "tickets": _ticket_aggregate(records), "ticket_eligibility": _ticket_eligibility(records), "tier_panel_lines": _lifecycle_panel_lines(records), "factors": _factor_buckets(records), "goalie_probe": goalie_probe.metrics_summary(state)}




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


def _ticket_file_name(day: date) -> str:
    return f"PICKS_{day.isoformat()}_TICKET.txt"


def _ticket_file_path(output: Path, day: date) -> Path:
    return _picks_directory(output) / _ticket_file_name(day)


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


def _picks_document(section: str, day: date, count: int, ledger_total: int, freeze_before_minutes: int, freeze_opens_before_hours: int = DEFAULT_FREEZE_OPENS_BEFORE_HOURS) -> str:
    lines = ["321 SPORTS PICKS", "================", "One file per SAST kickoff date; this file contains only the date below.", f"File date: {day.isoformat()} (SAST kickoff date)", f"Frozen picks for this date: {count}", f"Freeze policy: new picks open {_freeze_opens_window(freeze_opens_before_hours)} before kickoff and close {_freeze_window(freeze_before_minutes)} before kickoff; existing decisions never rotate."]
    if not ledger_total:
        lines.append(PICKS_RESET_NOTE)
    lines.extend(["", section.rstrip(), "", "Decision evidence: data/automation/ledger.json (fixture ID, selection, model, baseline, edge and issue timestamp).", "Frozen selections never rotate; empty or failed scans do not cancel current picks. Grades refresh from the ledger.", "Filters affect new scans; current frozen picks stay visible. New distinct fixtures may be added only between freeze open and the freeze cutoff; existing decisions never change.", "Model probabilities are not guarantees; no sport is claimed optimal. Edge is model minus the prior league baseline, in percentage points.", "Status legend: 🟢 WON = graded win; 🔴 LOST = graded loss; ⚪ PENDING = no final; 🟡 HELD = source disagreement or ambiguity; ⚫ VOID = explicit cancellation/abandonment.", "Odds are a single book's ESPN-published prices captured at freeze (or by a later pre-deadline price capture, stamped price_captured_at in the ledger) where available (double-chance prices are implied by devigging the captured 1x2 moneyline, not quoted book prices; no closing line, so CLV is not measured); ROI is a hypothetical flat stake on priced records only, not placed bets. 321 soccer is regulation only; NBA, NFL and NHL winners include overtime."])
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
    wanted_ticket_files = set()
    ledger_total = len(_ticket_unique(list(state["fixtures"].values())))
    freeze_before_minutes = report.get("freeze_before_minutes", DEFAULT_FREEZE_BEFORE_MINUTES)
    freeze_opens_before_hours = report.get("freeze_opens_before_hours", DEFAULT_FREEZE_OPENS_BEFORE_HOURS)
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
        _write_ticket(path, _picks_document(section, day, len(rows), ledger_total, freeze_before_minutes, freeze_opens_before_hours))
        ticket_path = _ticket_file_path(output, day)
        wanted_ticket_files.add(ticket_path)
        _write_ticket(ticket_path, ticket_document(rows, day, empty, current))
        if day in window or day in settled_dates:
            tickets.append({"date": day.isoformat(), "file": _picks_label(path), "status": status, **_ticket_counts(rows)})
    for previous in existing_paths:
        if previous not in wanted and previous.exists():
            previous.unlink()
    for previous in _picks_directory(output).glob("PICKS_????-??-??_TICKET.txt"):
        if previous not in wanted_ticket_files and previous.exists():
            previous.unlink()
    for pattern in ("auto_tickets_????-??-??.txt", "picks_????-??-??.txt"):
        for duplicate in output.glob(pattern):
            duplicate.unlink()
    report["picks_files"] = [_picks_label(_picks_path(output, day)) for day in sorted(dates)]
    report["ticket_files"] = [_picks_label(_ticket_file_path(output, day)) for day in sorted(dates)]
    _write_ticket(output / "auto_tickets_performance.txt", _ticket_performance(report["metrics"], report.get("calibration")))
    return tickets




def run(*, action: str, target: date, days: int, leagues: str | list[League] = DEFAULT_LEAGUES, mode: str, state_path: Path, output: Path, fixture_dir: Path | None = None, settlement_policy: str = "crosscheck", now: datetime | None = None, client: Client | None = None, workers: int = 6, max_leagues: int = 0, sports: str | list[str] | tuple[str, ...] = "all", freeze_before_minutes: int = DEFAULT_FREEZE_BEFORE_MINUTES, freeze_opens_before_hours: int = DEFAULT_FREEZE_OPENS_BEFORE_HOURS) -> tuple[dict, bool]:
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
    if isinstance(freeze_opens_before_hours, bool) or not isinstance(freeze_opens_before_hours, int) or not 1 <= freeze_opens_before_hours <= 72 or freeze_opens_before_hours * 60 < freeze_before_minutes:
        raise ValueError("freeze-opens-before-hours must be an integer between 1 and 72 and no later than the freeze cutoff")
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
    # Settlement scope is wider than prediction scope: picks frozen under an
    # earlier sports filter (for example an NBA pick from a run narrowed to
    # soccer) must still settle, while new predictions are only issued for
    # the sports requested for this run.
    pending = {row["league"] for row in state["fixtures"].values() if row.get("result") not in {"win", "loss", "void"}}
    settlement_sports = tuple(sport for sport in SUPPORTED_SPORTS if sport in sports or any(league_sport(key) == sport for key in pending))
    coverage_sports = settlement_sports if action in {"auto", "settle"} else sports
    report = {"as_of": utc_text(now), "as_of_sast": local_text(now), "target_date": target.isoformat(), "days": days, "action": action, "mode": mode, "sports": list(sports), "model_status": {sport: sports_model.MODEL_STATUS if sport in SPORTS else MODEL_STATUS for sport in sports}, "model_versions": {sport: sports_model.MODEL_VERSION if sport in SPORTS else MODEL_VERSION for sport in sports}, "league_filter": leagues if isinstance(leagues, str) else "provided", "settlement_policy": settlement_policy, "freeze_before_minutes": freeze_before_minutes, "freeze_opens_before_hours": freeze_opens_before_hours, "discovery": {}, "predictions": [], "settlements": [], "no_predictions": [], "coverage": [], "warnings": [], "errors": [], "source_status": "ok", "accuracy_evidence": {}, "benchmark": {}, "goalie_probe": {}, "goalie_oracle": {}, "gate_calibration_replay": {}, "metrics": _metrics(state), "calibration": Calibration.fit([], sports=sports).summary(), "tickets": [], "picks_file": _picks_label(_picks_path(output, target)) if action != "benchmark" else None, "picks_files": []}
    dropped_records = state.pop("_dropped_records", []) if isinstance(state, dict) else []
    if dropped_records:
        report["warnings"].append(f"ledger load dropped {len(dropped_records)} non-conforming record(s): {', '.join(str(key) for key in dropped_records)}")
    dropped_prior_records = state.pop("_dropped_prior_records", []) if isinstance(state, dict) else []
    if dropped_prior_records:
        report["warnings"].append(f"ledger load excluded {len(dropped_prior_records)} prior-model record(s) lacking attribution evidence: {', '.join(str(key) for key in dropped_prior_records)}")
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
            discovery_sports = coverage_sports if action != "settle" else tuple(sport for sport in coverage_sports if any(league_sport(key) == sport for key in pending))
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
    selected = [league for league in selected if league_sport(league.key) in coverage_sports]
    if action in {"auto", "settle"}:
        if action == "settle":
            selected = [league for league in selected if league.key in pending]
        for row in state["fixtures"].values():
            if row["league"] not in pending or any(league.key == row["league"] for league in selected):
                continue
            default_path = f"espn/{row['league'].split(':', 1)[1]}" if row["league"].startswith("espn:") else ""
            stored = league_from_path(row.get("league_path") or default_path, row.get("league_name", "")) if default_path else None
            if stored and league_sport(stored.key) in coverage_sports and (not isinstance(leagues, str) or leagues.strip().lower() in {"", "all"} or filter_leagues([stored], leagues)):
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
            report["errors"].append("ESPN league discovery unavailable; no leagues could be discovered")
    if not directory and action in {"auto", "predict", "benchmark"} and espn_data is None and not report["errors"]:
            report["errors"].append("ESPN league discovery unavailable; prediction coverage is incomplete")
    if not directory and espn_data is not None and action in {"auto", "predict", "benchmark"} and not any("no competitions" in warning for warning in report["warnings"]):
        report["warnings"].append("ESPN scoreboards discovered no competitions in the requested window")
    if espn_data is not None and action != "settle":
        history_leagues = selected
        if action in {"auto", "predict"}:
            history_leagues = [league for league in selected if league_sport(league.key) == "soccer" or any(row.status == "scheduled" and target <= row.day < target + timedelta(days=days) for row in espn_data.rows.get(league.key, []))]
        add_history(espn_data, espn_daily, client, history_leagues, now, workers)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        if "soccer" in sports and any(league.source == "espn" and league_sport(league.key) == "soccer" for league in selected) and not espn_data.history_available:
            report["errors"].append("ESPN soccer historical scoreboards unavailable; predictions cannot be evaluated")
        for sport in SPORTS:
            if any(league.key == f"espn:{sport}" for league in selected) and espn_data.sport_history.get(sport) is False:
                report["warnings"].append(f"ESPN {SPORTS[sport].label} historical scoreboards unavailable; no predictions can be evaluated for this sport")
        raw_paths(output, espn_data)
    elif espn_data is not None and any(league.source == "espn" for league in selected):
        add_history(espn_data, espn_daily, client, selected, now, workers, include_sports_history=False)
        report["warnings"].extend(warning for warning in espn_data.warnings if warning not in report["warnings"])
        raw_paths(output, espn_data)
    report["discovery"] = {"source": directory_source, "directory_url": directory_snapshot.url if directory_snapshot else ESPN_API_ROOT, "directory_sha256": directory_snapshot.sha256 if directory_snapshot else None, "directory_transport": directory_snapshot.transport if directory_snapshot else None, "directory_leagues": len(directory), "selected_leagues": len(selected), "workers": workers, "max_leagues": max_leagues, "slug_boards": getattr(espn_data, "slug_boards", {})}
    if espn_data is not None:
        report["discovery"]["provider"] = "espn"
        report["discovery"]["fallback_active"] = False
        report["discovery"]["history_available"] = espn_data.history_available
        report["discovery"]["sports"] = espn_data.sport_coverage
        # Archive visibility at scan time, per league: the evidence that
        # makes a future "form evidence missing" anomaly answerable from
        # logs instead of archaeology (factor programme section 2c).
        report["discovery"]["finished_rows_by_league"] = {
            key: sum(row.status == "finished" for row in rows)
            for key, rows in espn_data.rows.items()
        }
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
    ticket_suspended = _ticket_suspended(state)
    sport_strengths = _sport_strengths(state)
    previous_scan_at = None
    if action in {"auto", "predict"}:
        try:
            candidate = datetime.fromisoformat(str(state.get("last_scan_at") or ""))
            previous_scan_at = candidate.astimezone(UTC) if candidate.tzinfo else None
        except ValueError:
            previous_scan_at = None
    scan_gap_detected = bool(previous_scan_at and previous_scan_at <= now and (now - previous_scan_at) > SCAN_GAP_THRESHOLD)
    report["scan_gap"] = {"previous_scan_at": utc_text(previous_scan_at) if previous_scan_at else None, "gap_hours": round((now - previous_scan_at).total_seconds() / 3600, 2) if previous_scan_at and previous_scan_at <= now else None, "late_freeze_enabled": scan_gap_detected}

    def predict() -> None:
        summary_odds_cache: dict[str, dict | None] = {}
        for league in selected:
            if league_sport(league.key) not in sports:
                continue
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
                        _capture_missing_price(existing, fixture, now, client, mode, summary_odds_cache)
                        report["predictions"].append({**existing, "already_frozen": True})
                    continue
                equivalent = next((row for row in state["fixtures"].values() if _same_event_match(row, fixture)), None)
                if equivalent:
                    _schedule_update(equivalent, fixture, now)
                    if equivalent.get("result") in {"pending", "hold"} and fixture.kickoff and fixture.kickoff > now:
                        _capture_missing_price(equivalent, fixture, now, client, mode, summary_odds_cache)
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
                sport = league_sport(league.key)
                deadline = fixture.kickoff - timedelta(minutes=freeze_before_minutes)
                late_freeze = scan_gap_detected and now <= fixture.kickoff - timedelta(minutes=LATE_FREEZE_BEFORE_MINUTES)
                if now > deadline and not late_freeze:
                    row = _no_prediction(league, fixture, f"freeze cutoff passed ({_freeze_window(freeze_before_minutes)} before kickoff); no new pick")
                    row.update({"freeze_before_minutes": freeze_before_minutes, "freeze_deadline_utc": utc_text(deadline), "freeze_deadline_sast": local_text(deadline)})
                    report["no_predictions"].append(row)
                    continue
                opens_at = fixture.kickoff - timedelta(hours=freeze_opens_before_hours)
                if now < opens_at:
                    row = _no_prediction(league, fixture, f"freeze opens {_freeze_opens_window(freeze_opens_before_hours)} before kickoff ({local_text(opens_at)}); not frozen yet")
                    row.update({"fixture_id": fixture.fixture_id, "kickoff_utc": utc_text(fixture.kickoff), "freeze_opens_before_hours": freeze_opens_before_hours, "freeze_opens_utc": utc_text(opens_at), "freeze_opens_sast": local_text(opens_at)})
                    # Provisional preview only: show what the model would pick right now
                    # without freezing it. The decision is re-made when the window opens.
                    provisional_value = sports_model.forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration) if sport in SPORTS else forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration)
                    if provisional_value is not None:
                        provisional_selection = sports_model.pick(provisional_value, sport=sport) if sport in SPORTS else pick(provisional_value)
                        if provisional_selection:
                            fixture = _with_summary_odds(client, fixture, provisional_selection, mode, summary_odds_cache)
                            row.update({"provisional": True, "market": provisional_selection.market, "selection": provisional_selection.selection, "probability": provisional_selection.probability, "baseline": provisional_selection.baseline, "edge": provisional_selection.edge})
                            # Draft-ticket assessment: stamp the provisional pick with the
                            # same gate evidence a freeze would record (scan-time odds +
                            # calibration), so the day ticket is known before freeze.
                            # Presentation-only: never persisted to the ledger and never
                            # settled; the pick is re-decided and re-stamped at freeze.
                            row["ticket"] = _ticket_stamp(fixture, provisional_selection, sport, now, calibration, ticket_suspended, sport_strengths=sport_strengths)
                            row["result"] = "pending"
                    report["no_predictions"].append(row)
                    continue
                value = sports_model.forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration) if sport in SPORTS else forecast(fixture, fixtures, as_of_day=now.astimezone(SAST).date(), calibration=calibration)
                if value is None:
                    reason = f"insufficient prior league or team samples (30 league, {SPORTS[sport].min_team_games} per team)" if sport in SPORTS else "insufficient prior league or venue samples (30 league, 3 per venue)"
                    report["no_predictions"].append(_no_prediction(league, fixture, reason))
                    continue
                selection = sports_model.pick(value, sport=sport) if sport in SPORTS else pick(value)
                if not selection:
                    reason = "no market clears its probability, baseline-edge and evidence gates"
                    candidate = sports_model.combo_candidate(value, sport) if sport in SPORTS else None
                    if candidate:
                        reason += f"; best winner_total {candidate['selection']} at {candidate['probability']:.1%} (gate {candidate['threshold']:.1%}), edge {candidate['edge']:.1%} vs {sports_model.COMBO_MIN_EDGE:.1%} required"
                    row = _no_prediction(league, fixture, reason)
                    if sport == "soccer":
                        row["combo_forecasts"] = combo_forecasts(value)
                    if candidate:
                        row["combo_candidate"] = candidate
                    report["no_predictions"].append(row)
                    continue
                fixture = _with_summary_odds(client, fixture, selection, mode, summary_odds_cache)
                if _awaiting_price(fixture, selection, now, freeze_before_minutes, previous_scan_at, late_freeze=late_freeze):
                    # Price waiting: the window is open but ESPN has published
                    # no usable moneyline for this pricable pick yet. Freeze
                    # nothing; the pick is re-decided from scratch at a later
                    # scan (the provisional row below keeps it visible and
                    # feeds the draft ticket with priced=False evidence).
                    row = _no_prediction(league, fixture, "awaiting price: freeze window is open but no usable ESPN moneyline has been captured for this fixture yet; not frozen unpriced — the pick is re-decided at a later scan before the freeze deadline")
                    row.update({"provisional": True, "awaiting_price": True, "fixture_id": fixture.fixture_id, "kickoff_utc": utc_text(fixture.kickoff), "market": selection.market, "selection": selection.selection, "probability": selection.probability, "baseline": selection.baseline, "edge": selection.edge, "freeze_before_minutes": freeze_before_minutes, "freeze_deadline_utc": utc_text(deadline), "freeze_deadline_sast": local_text(deadline), "freeze_opens_utc": utc_text(opens_at), "freeze_opens_sast": local_text(opens_at)})
                    row["ticket"] = _ticket_stamp(fixture, selection, sport, now, calibration, ticket_suspended, sport_strengths=sport_strengths)
                    row["result"] = "pending"
                    report["no_predictions"].append(row)
                    continue
                record = _record(fixture, league, selection, value, snapshot, now, freeze_before_minutes, calibration=calibration, ticket_suspended=ticket_suspended, late_freeze=late_freeze, context=_context_stamp(fixtures, fixture, sport), sport_strengths=sport_strengths)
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
                        combined[(final.event_id or final.source_url, final.home, final.away)] = final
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
            matches = [row for row in global_finals(day, league_sport(record["league"])) if _same_final(record, row)]
            final = _select_final(record, matches)
            if matches and final is None:
                _hold(record, "ESPN returned duplicate matching fixtures")
            elif final is not None:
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
    report["price_waits"] = sum(1 for row in report["no_predictions"] if row.get("awaiting_price"))
    if action == "benchmark":
        cache = {}
        for league in selected:
            fixtures = fixtures_by_league.get(league.key)
            if fixtures:
                report["benchmark"][league.key] = sports_model.benchmark(fixtures, as_of_day=now.astimezone(SAST).date(), observations=observations, calibration_cache=cache) if league_sport(league.key) in SPORTS else benchmark(fixtures, as_of_day=now.astimezone(SAST).date(), observations=observations, calibration_cache=cache)
        us_fixtures = [fixture for league in selected if league_sport(league.key) in SPORTS for fixture in (fixtures_by_league.get(league.key) or [])]
        report["rest_ablation"] = sports_model.rest_ablation(us_fixtures)

        def _goalie_summary_payload(fixture):
            try:
                return json.loads(client.get(espn_summary_url(fixture)).content)
            except Exception:  # noqa: BLE001 — oracle fetch is fail-soft per fixture
                return None

        # Kill-first oracle check on the finished NHL benchmark: perfect
        # starter knowledge, capped — if it cannot clear the bar, the
        # goalie model-input path closes permanently (see goalie_probe).
        report["goalie_oracle"] = goalie_probe.oracle_ablation(us_fixtures, _goalie_summary_payload)
        # Four-arm gate×calibration replay (PR-2026-12-31-01 decision path).
        report["gate_calibration_replay"] = sports_model.gate_calibration_replay(us_fixtures)
    if action != "benchmark":
        for row in state["fixtures"].values():
            if row.get("result") not in {"pending", "hold"} or league_sport(row["league"]) not in coverage_sports:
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
    # Fail-loud source status: an ESPN outage degrades the run and is
    # reported as such, while previously frozen picks are preserved. It is
    # never silently presented as a successful no-pick scan.
    report["warnings"] = list(dict.fromkeys(report["warnings"]))
    report["source_status"] = "unavailable" if report["errors"] else "degraded" if report["warnings"] else "ok"
    overall = report["metrics"]["overall"]
    report["accuracy_evidence"] = {
        "basis": "settled_frozen_picks_only",
        "settled_frozen_picks": overall["settled"],
        "current_model_settled_frozen_picks": overall["current_model_settled"],
        "pending_or_held_frozen_picks": overall["pending"],
        "frozen_calibration_observations": sum(1 for item in observations if item.source == "frozen" and item.sport in sports),
        "walk_forward_replay_observations": sum(1 for item in observations if item.source == "walk_forward" and item.sport in sports),
        "live_accuracy_status": "measured_on_settled_frozen_picks" if overall["settled"] >= 30 else "unproven_insufficient_settled_frozen_picks",
        "note": "Only settled frozen picks measure live accuracy. Walk-forward replay and calibration diagnostics are historical simulations, not live results.",
    }
    if action != "benchmark":
        # Persist only the compact calibration state needed to restore
        # curves later; the full diagnostic pairwise tables stay in the
        # in-memory report and would bloat the append-only ledger.
        state["calibration"] = compact_summary(report["calibration"])
        if action in {"auto", "predict"}:
            state["last_scan_at"] = utc_text(now)
            if mode == "live" and "nhl" in sports:
                # Evidence-only: inventories accumulate in ledger state
                # for the pre-registered goalie bar; never affects picks.
                # Runs before _dated_picks so this run's performance
                # report carries the current probe status.
                try:
                    report["goalie_probe"] = goalie_probe.collect_probe_events(state, fixtures_by_league.get("espn:nhl") or [], client, now)
                    report["metrics"]["goalie_probe"] = goalie_probe.metrics_summary(state)
                except Exception as error:  # noqa: BLE001 — the probe must never break a prediction run
                    report["goalie_probe"] = {"error": f"{type(error).__name__}: {error}"}
                    report["warnings"].append(f"goalie probe failed (non-fatal): {error}")
        report["tickets"] = _dated_picks(output, state, target, days, report)
        atomic_json(state_path, state)
        atomic_json(state_path.parent / "metrics.json", report["metrics"])
    output.mkdir(parents=True, exist_ok=True)
    # No duplicate latest.json: the in-memory report is rendered to
    # latest.txt/latest.md below, and the ledger remains the single durable
    # machine-readable record (benchmark.json keeps walk-forward results).
    atomic_json(output / "benchmark.json", {**report["benchmark"], **({"rest_ablation": report["rest_ablation"], "goalie_oracle": report["goalie_oracle"], "gate_calibration_replay": report["gate_calibration_replay"]} if action == "benchmark" else {})})
    (output / "latest.md").write_text(_markdown(report), encoding="utf-8")
    _write_ticket(output / "latest.txt", _plain_latest(report))
    return report, not report["errors"]

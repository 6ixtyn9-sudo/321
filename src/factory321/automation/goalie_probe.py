"""Pre-kickoff NHL goalie-information probe, run inside automation.

The freeze cutoff means any goalie-injury signal would have to be
visible in ESPN output well before puck drop. Before building
anything on that hope, the probe checks the premise on every live
``auto``/``predict`` run: for upcoming NHL fixtures inside the T-12h
window it fetches the summary payload (labelled T-2h once inside two
hours) and inventories goalie-shaped keys. Inventories accumulate in
the ledger state under ``goalie_probe`` so the assessment builds over
consecutive runs; finished or past-kickoff games are never fetched,
by construction of ``select_probe_fixtures``.

Candidate bar (pre-registered): a key present in at least 4 events
and at least 80% of all probed events, with at least one
starter/backup-plausible value. With no candidate after
``FEED_LIMITED_MIN_EVENTS`` events the probe closes as
feed-limited — no goalie factor gets built on a feed that does not
expose the information before kickoff. Inventories descend into
goalie-shaped subtrees (the live feed carries a top-level ``goalies``
object whose inner keys are the actual evidence) and keep a short
sample of string leaves, so stored evidence stays inspectable. The
probe is evidence-only: it never influences a probability, a pick,
or a ticket.
"""

from __future__ import annotations

import json
import math
import re
from datetime import UTC, datetime, timedelta

from .source import Client, Fixture, espn_summary_url

GOALIE_KEY = re.compile(r"goalie|goaltender|goal_tender|starter|probable", re.IGNORECASE)
STARTER_KEY = re.compile(r"starter|probable", re.IGNORECASE)
PROBE_LEAD = timedelta(hours=12)
LATE_LEAD = timedelta(hours=2)
CANDIDATE_MIN_EVENTS = 4
FEED_LIMITED_MIN_EVENTS = 10
MAX_STORED_EVENTS = 60
PRUNE_AFTER = timedelta(days=7)


def _classify(value: object) -> str:
    if isinstance(value, str):
        lowered = value.lower()
        if "starter" in lowered or "starting" in lowered:
            return "starter-like string"
        if "backup" in lowered or "reserve" in lowered:
            return "backup-like string"
        return "string"
    if isinstance(value, bool):
        return "boolean-true" if value else "boolean-false"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "null"


def inventory_summary(payload: object) -> dict[str, str]:
    """Map every path at or under a goalie-shaped key to a value
    classification (type, starter/backup readability, and a short
    sample for string leaves so stored evidence stays inspectable)."""
    found: dict[str, str] = {}

    def record(path: str, value: object) -> None:
        classification = _classify(value)
        if isinstance(value, str):
            classification = f"{classification}: {value[:40]}"
        found[path] = classification

    def walk(node: object, path: str, inside: bool) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else str(key)
                child_inside = inside or bool(GOALIE_KEY.search(str(key)))
                if child_inside:
                    record(child, value)
                walk(value, child, child_inside)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]", inside)

    walk(payload, "", False)
    return found


def _plausible(key: str, classification: str) -> bool:
    return (
        "starter-like" in classification
        or "backup-like" in classification
        or (bool(STARTER_KEY.search(key)) and "boolean-true" in classification)
    )


def assess(inventories: list[dict[str, str]]) -> dict:
    """Apply the pre-registered candidate bar to per-event inventories.

    A candidate key must be present in at least ``CANDIDATE_MIN_EVENTS``
    events and at least 80% of all probed events, with a plausible
    starter/backup value somewhere. No candidate is "collecting"
    until ``FEED_LIMITED_MIN_EVENTS`` events exist — closing on the
    first handful would repeat the shallow-inventory mistake.
    """
    events = len(inventories)
    threshold = max(CANDIDATE_MIN_EVENTS, math.ceil(0.8 * events)) if events else 0
    keys: set[str] = set().union(*(inv.keys() for inv in inventories)) if inventories else set()
    candidates = []
    for key in sorted(keys):
        present = sum(key in inv for inv in inventories)
        plausible = any(_plausible(key, inv.get(key, "")) for inv in inventories)
        if present >= threshold and plausible:
            candidates.append({"key": key, "events_present": present, "plausible_starter_backup_value": True})
    if candidates:
        verdict = "candidate: pre-kickoff goalie keys meet the bar; a stamped probe factor may be registered"
    elif events >= FEED_LIMITED_MIN_EVENTS:
        verdict = "feed-limited: no pre-kickoff goalie key met the bar; goalie factor closed"
    else:
        verdict = f"collecting: {events} pre-kickoff event(s) stored, no candidate yet"
    return {
        "events": events,
        "candidate_min_events": threshold,
        "candidates": candidates,
        "verdict": verdict,
    }


def select_probe_fixtures(fixtures: list[Fixture], now: datetime, limit: int = 5) -> list[tuple[Fixture, str]]:
    """Upcoming fixtures inside the T-12h probe window, pre-kickoff only.

    Finished games and fixtures whose kickoff has passed are excluded
    unconditionally — the probe must never learn from post-game output.
    """
    selected: list[tuple[Fixture, str]] = []
    for fixture in sorted(fixtures, key=lambda row: row.kickoff or datetime.max.replace(tzinfo=UTC)):
        if fixture.kickoff is None or fixture.status == "finished" or fixture.kickoff <= now:
            continue
        if now < fixture.kickoff - PROBE_LEAD:
            continue
        window = "T-2h" if now >= fixture.kickoff - LATE_LEAD else "T-12h"
        selected.append((fixture, window))
        if len(selected) >= limit:
            break
    return selected


def _store(state: dict) -> dict:
    """The persisted probe evidence dict inside ledger state (created on
    first use; an older ledger without the key simply starts empty)."""
    store = state.get("goalie_probe")
    if not isinstance(store, dict) or not isinstance(store.get("events"), dict):
        store = {"events": {}, "assessment": None}
        state["goalie_probe"] = store
    return store


def _prune(events: dict, now: datetime) -> None:
    for key, entry in list(events.items()):
        if not isinstance(entry, dict):
            del events[key]
            continue
        try:
            kickoff = datetime.fromisoformat(str(entry.get("kickoff_utc", "")))
        except ValueError:
            continue
        if kickoff.tzinfo is not None and kickoff < now - PRUNE_AFTER:
            del events[key]
    if len(events) > MAX_STORED_EVENTS:
        newest = sorted(events, key=lambda key: str(events[key].get("fetched_at", "")), reverse=True)[:MAX_STORED_EVENTS]
        for key in list(events):
            if key not in newest:
                del events[key]


def collect_probe_events(state: dict, fixtures: list[Fixture], client: Client, now: datetime, limit: int = 5) -> dict:
    """Fetch summaries for in-window fixtures, store inventories in
    ``state``, refresh the assessment, and return a run summary.

    Fail-soft per fixture: a fetch/parse error is recorded on that
    event entry and never propagates — the probe must not be able to
    break or delay the prediction run that hosts it.
    """
    store = _store(state)
    events: dict = store["events"]
    fetched: list[str] = []
    for fixture, window in select_probe_fixtures(fixtures, now, limit=limit):
        key = f"{fixture.fixture_id}@{window}"
        entry: dict = {
            "fixture_id": fixture.fixture_id,
            "kickoff_utc": fixture.kickoff.isoformat() if fixture.kickoff else None,
            "window": window,
            "fetched_at": now.isoformat(),
        }
        try:
            snapshot = client.get(espn_summary_url(fixture))
            entry["inventory"] = inventory_summary(json.loads(snapshot.content))
        except Exception as error:  # noqa: BLE001 — fail-soft per fixture, by design
            entry["error"] = f"{type(error).__name__}: {error}"
        events[key] = entry
        fetched.append(key)
    _prune(events, now)
    inventories = [
        entry["inventory"]
        for entry in events.values()
        if isinstance(entry, dict) and isinstance(entry.get("inventory"), dict)
    ]
    assessment = assess(inventories)
    store["assessment"] = assessment
    return {"fetched": fetched, "stored_events": len(events), "assessment": assessment}


def metrics_summary(state: dict) -> dict:
    """One-line probe status for metrics/presentation (defensive reads:
    state from before the probe existed yields an empty summary)."""
    store = state.get("goalie_probe") if isinstance(state, dict) else None
    if not isinstance(store, dict):
        return {"stored_events": 0, "verdict": None}
    assessment = store.get("assessment") if isinstance(store.get("assessment"), dict) else {}
    events = store.get("events") if isinstance(store.get("events"), dict) else {}
    return {"stored_events": len(events), "verdict": assessment.get("verdict")}

#!/usr/bin/env python3
"""Pre-kickoff NHL goalie-information probe (read-only).

The 60-minute freeze cutoff means any goalie-injury signal would have
to be visible in ESPN output well before puck drop. Before building
anything on that hope, this probe checks the premise: over the next
few NHL games, fetched ONLY before kickoff (T-12h window, labelled
T-2h once inside two hours), does the summary payload carry
goalie/starter-shaped keys with plausible starter/backup values?

Candidate bar (pre-registered): a key present in at least 4 of the
first 5 probed events (or in every event if fewer than 4 were
reachable) with at least one starter/backup-classifiable value.
Anything else closes as feed-limited — no goalie factor gets built on
a feed that does not expose the information before kickoff. Finished
or past-kickoff games are never fetched, by construction.

Usage: python scripts/nhl_goalie_probe.py [--limit 5] [--days 2]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from factory321.automation.espn import discover
from factory321.automation.source import SAST, Client, Fixture, espn_summary_url

GOALIE_KEY = re.compile(r"goalie|goaltender|goal_tender|starter|probable", re.IGNORECASE)
PROBE_LEAD = timedelta(hours=12)
LATE_LEAD = timedelta(hours=2)
CANDIDATE_MIN_EVENTS = 4


def _classify(value: object) -> str:
    if isinstance(value, str):
        lowered = value.lower()
        if "starter" in lowered or "starting" in lowered:
            return "starter-like string"
        if "backup" in lowered or "reserve" in lowered:
            return "backup-like string"
        return "string"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "null"


def inventory_summary(payload: object) -> dict[str, str]:
    """Map goalie-shaped dotted key paths in a summary payload to a
    value classification (type, plus starter/backup readability)."""
    found: dict[str, str] = {}

    def walk(node: object, path: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else str(key)
                if GOALIE_KEY.search(str(key)):
                    found[child] = _classify(value)
                walk(value, child)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{path}[{index}]")

    walk(payload, "")
    return found


def assess(inventories: list[dict[str, str]]) -> dict:
    """Apply the pre-registered candidate bar to per-event inventories."""
    events = len(inventories)
    threshold = CANDIDATE_MIN_EVENTS if events >= CANDIDATE_MIN_EVENTS else max(events, 1)
    keys: set[str] = set().union(*(inv.keys() for inv in inventories)) if inventories else set()
    candidates = []
    for key in sorted(keys):
        present = sum(key in inv for inv in inventories)
        plausible = any(
            "starter-like" in inv.get(key, "") or "backup-like" in inv.get(key, "") for inv in inventories
        )
        if present >= threshold and plausible:
            candidates.append({"key": key, "events_present": present, "plausible_starter_backup_value": True})
    return {
        "events": events,
        "candidate_min_events": threshold,
        "candidates": candidates,
        "verdict": (
            "candidate: pre-kickoff goalie keys meet the bar; a stamped probe factor may be registered"
            if candidates
            else "feed-limited: no pre-kickoff goalie key met the bar; goalie factor closed"
        ),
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


def run(limit: int = 5, days: int = 2, *, now: datetime | None = None, client: Client | None = None) -> dict:
    now = now or datetime.now(UTC)
    client = client or Client()
    data, _ = discover(client, now.astimezone(SAST).date(), days, now, 4, sports=("nhl",))
    fixtures = [row for rows in data.rows.values() for row in rows]
    selected = select_probe_fixtures(fixtures, now, limit=limit)
    events = []
    inventories: list[dict[str, str]] = []
    for fixture, window in selected:
        entry: dict = {"fixture_id": fixture.fixture_id, "kickoff_utc": fixture.kickoff.isoformat() if fixture.kickoff else None, "window": window}
        try:
            snapshot = client.get(espn_summary_url(fixture))
            inventory = inventory_summary(json.loads(snapshot.content))
        except Exception as error:  # noqa: BLE001 — probe stays fail-soft per event
            entry["error"] = f"{type(error).__name__}: {error}"
        else:
            entry["goalie_shaped_keys"] = inventory
            inventories.append(inventory)
        events.append(entry)
    return {"generated_at": now.isoformat(), "events": events, "assessment": assess(inventories)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=5, help="maximum upcoming games to probe")
    parser.add_argument("--days", type=int, default=2, help="discovery horizon in days")
    args = parser.parse_args()
    print(json.dumps(run(limit=args.limit, days=args.days), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

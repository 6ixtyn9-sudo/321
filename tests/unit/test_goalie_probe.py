"""NHL goalie probe: pre-kickoff-only selection, key inventory, and
the pre-registered candidate bar. No network."""

import importlib.util
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from factory321.automation.source import Fixture

PROBE = Path(__file__).resolve().parents[2] / "scripts" / "nhl_goalie_probe.py"
_spec = importlib.util.spec_from_file_location("nhl_goalie_probe", PROBE)
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


def fixture(fid, kickoff, status="scheduled"):
    return Fixture("espn:nhl", fid, "Alpha", "Beta", date(2026, 12, 30), kickoff, status)


def test_inventory_classifies_goalie_shaped_keys_only():
    payload = {
        "boxscore": {"teams": [{"goalie": {"starter": "A. Keeper", "jersey": 31}}]},
        "odds": {"home": {"moneyline": -150}},
        "status": "pre",
    }
    inventory = probe.inventory_summary(payload)
    assert inventory["boxscore.teams[0].goalie"] == "object"
    assert inventory["boxscore.teams[0].goalie.starter"] == "string"
    # Inventory is key-shaped: non-goalie keys are not recorded at all.
    assert "boxscore.teams[0].goalie.jersey" not in inventory
    assert not any("moneyline" in key for key in inventory)


def test_inventory_recognises_starter_and_backup_strings():
    payload = {"lineup": {"probable_starter": "starting goalie confirmed", "reserve_goalie": "backup plan"}}
    inventory = probe.inventory_summary(payload)
    assert inventory["lineup.probable_starter"] == "starter-like string"
    assert inventory["lineup.reserve_goalie"] == "backup-like string"


def test_assess_candidate_bar():
    base = {"a.goalie.starter": "starter-like string", "a.goalie.jersey": "number"}
    candidate = probe.assess([base, base, base, base, {}])
    assert [row["key"] for row in candidate["candidates"]] == ["a.goalie.starter"]

    too_sparse = probe.assess([base, base, base, {}, {}])
    assert too_sparse["candidates"] == []
    assert too_sparse["verdict"].startswith("feed-limited")

    implausible = probe.assess([{"a.goalie.starter": "string"}] * 5)
    assert implausible["candidates"] == []


def test_select_probe_fixtures_pre_kickoff_window_only():
    fixtures = [
        fixture("finished-future", NOW + timedelta(hours=3), status="finished"),
        fixture("already-started", NOW - timedelta(hours=1)),
        fixture("too-early", NOW + timedelta(hours=20)),
        fixture("no-kickoff", None),
        fixture("window-t12", NOW + timedelta(hours=6)),
        fixture("window-t2", NOW + timedelta(hours=1)),
    ]
    selected = probe.select_probe_fixtures(fixtures, NOW)
    assert [(f.fixture_id, window) for f, window in selected] == [
        ("window-t2", "T-2h"),
        ("window-t12", "T-12h"),
    ]

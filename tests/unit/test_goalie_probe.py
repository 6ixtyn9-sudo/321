"""NHL goalie probe: pre-kickoff-only selection, key inventory, the
pre-registered candidate bar, and collection into ledger state during
a run (no network — fake clients)."""

import json
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

from factory321.automation import goalie_probe, runner
from factory321.automation.presentation import _ticket_performance
from factory321.automation.source import Fixture

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
STARTER_PAYLOAD = {"boxscore": {"teams": [{"goalie": {"starter": "starting goalie confirmed"}}]}}


def fixture(fid, kickoff, status="scheduled"):
    return Fixture("espn:nhl", fid, "Alpha", "Beta", date(2026, 12, 30), kickoff, status)


class FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error
        self.urls = []

    def get(self, url):
        self.urls.append(url)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(content=json.dumps(self.payload).encode())


def test_inventory_classifies_goalie_shaped_keys_only():
    payload = {
        "boxscore": {"teams": [{"goalie": {"starter": "A. Keeper", "jersey": 31}}]},
        "odds": {"home": {"moneyline": -150}},
        "status": "pre",
    }
    inventory = goalie_probe.inventory_summary(payload)
    assert inventory["boxscore.teams[0].goalie"] == "object"
    assert inventory["boxscore.teams[0].goalie.starter"] == "string: A. Keeper"
    # Everything under a goalie-shaped key is inventoried; keys outside
    # any goalie subtree are not recorded at all.
    assert inventory["boxscore.teams[0].goalie.jersey"] == "number"
    assert not any("moneyline" in key for key in inventory)


def test_inventory_recognises_starter_and_backup_strings():
    payload = {"lineup": {"probable_starter": "starting goalie confirmed", "reserve_goalie": "backup plan"}}
    inventory = goalie_probe.inventory_summary(payload)
    assert inventory["lineup.probable_starter"].startswith("starter-like string")
    assert inventory["lineup.reserve_goalie"].startswith("backup-like string")


def test_inventory_descends_into_goalies_object():
    # The live ESPN shape: a top-level goalies container whose inner
    # keys carry the actual starter information.
    payload = {"goalies": [{"name": "J. Saros", "starter": True}, {"name": "B. Backup", "starter": False}]}
    inventory = goalie_probe.inventory_summary(payload)
    assert inventory["goalies"] == "array"
    assert inventory["goalies[0].starter"] == "boolean-true"
    assert inventory["goalies[1].starter"] == "boolean-false"
    assert inventory["goalies[0].name"] == "string: J. Saros"


def test_assess_candidate_bar():
    base = {"a.goalie.starter": "starter-like string", "a.goalie.jersey": "number"}
    candidate = goalie_probe.assess([base, base, base, base, {}])
    assert [row["key"] for row in candidate["candidates"]] == ["a.goalie.starter"]

    # Present in 3 of 5: below the 80% bar, and too few events to close.
    too_sparse = goalie_probe.assess([base, base, base, {}, {}])
    assert too_sparse["candidates"] == []
    assert too_sparse["verdict"].startswith("collecting")

    implausible = goalie_probe.assess([{"a.goalie.starter": "string"}] * 5)
    assert implausible["candidates"] == []

    # Ten barren events close the question as feed-limited.
    barren = goalie_probe.assess([{"a.goalie.jersey": "number"}] * 10)
    assert barren["verdict"].startswith("feed-limited")


def test_assess_boolean_starter_flag_is_plausible():
    inventory = {"goalies[0].starter": "boolean-true", "goalies[0].name": "string: J. Saros"}
    result = goalie_probe.assess([inventory] * 4)
    assert [row["key"] for row in result["candidates"]] == ["goalies[0].starter"]


def test_select_probe_fixtures_pre_kickoff_window_only():
    fixtures = [
        fixture("finished-future", NOW + timedelta(hours=3), status="finished"),
        fixture("already-started", NOW - timedelta(hours=1)),
        fixture("too-early", NOW + timedelta(hours=20)),
        fixture("no-kickoff", None),
        fixture("window-t12", NOW + timedelta(hours=6)),
        fixture("window-t2", NOW + timedelta(hours=1)),
    ]
    selected = goalie_probe.select_probe_fixtures(fixtures, NOW)
    assert [(f.fixture_id, window) for f, window in selected] == [
        ("window-t2", "T-2h"),
        ("window-t12", "T-12h"),
    ]


def test_collect_stores_inventories_in_state_and_assesses():
    state = {"fixtures": {}}
    client = FakeClient(payload=STARTER_PAYLOAD)
    fixtures = [
        fixture("finished-future", NOW + timedelta(hours=3), status="finished"),
        fixture("game-1", NOW + timedelta(hours=6)),
        fixture("game-2", NOW + timedelta(hours=1)),
    ]
    summary = goalie_probe.collect_probe_events(state, fixtures, client, NOW)
    # Finished game never fetched; both windows fetched pre-kickoff.
    assert len(client.urls) == 2
    assert summary["fetched"] == ["game-2@T-2h", "game-1@T-12h"]
    assert summary["stored_events"] == 2
    assert set(state["goalie_probe"]["events"]) == {"game-1@T-12h", "game-2@T-2h"}
    assert state["goalie_probe"]["assessment"]["events"] == 2
    assert goalie_probe.metrics_summary(state)["stored_events"] == 2


def test_collect_is_fail_soft_per_fixture():
    state = {"fixtures": {}}
    client = FakeClient(error=ConnectionError("down"))
    summary = goalie_probe.collect_probe_events(state, [fixture("game-1", NOW + timedelta(hours=6))], client, NOW)
    entry = state["goalie_probe"]["events"]["game-1@T-12h"]
    assert "ConnectionError" in entry["error"]
    assert summary["assessment"]["events"] == 0  # errored fetches never count as evidence


def test_metrics_and_performance_surface_probe_status():
    state = {"fixtures": {}, "goalie_probe": {"events": {"a@T-12h": {}, "b@T-12h": {}}, "assessment": {"verdict": "feed-limited: none"}}}
    metrics = runner._metrics(state)
    assert metrics["goalie_probe"] == {"stored_events": 2, "verdict": "feed-limited: none"}
    metrics["overall"] = {
        "issued": 0, "won": 0, "lost": 0, "pending": 0, "void": 0,
        "hit_rate": None, "model_brier": None, "raw_model_brier": None,
        "baseline_brier": None, "verdict": "insufficient_sample", "priced_settled": 0,
    }
    text = _ticket_performance(metrics)
    assert "NHL goalie probe: 2 pre-kickoff events stored" in text


def test_metrics_summary_tolerates_pre_probe_state():
    assert goalie_probe.metrics_summary({"fixtures": {}}) == {"stored_events": 0, "verdict": None}
    assert runner._metrics({"fixtures": {}})["goalie_probe"]["verdict"] is None

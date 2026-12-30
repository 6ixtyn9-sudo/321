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


def test_full_key_census_walks_every_path():
    payload = {"a": {"b": [1, {"c": 2}]}, "goalies": {}}
    assert goalie_probe.full_key_census(payload) == {"a", "a.b", "a.b[0]", "a.b[1]", "a.b[1].c", "goalies"}


def test_collect_accumulates_census_and_caches_discovery():
    payload = {
        "goalies": {
            "homeTeam": {"teamId": "12", "athletes": [{"displayName": "Home One"}]},
            "awayTeam": {"teamId": "9", "athletes": [{"displayName": "Away One"}]},
        },
        "extra_section": {"anything": 1},
    }
    state = {"fixtures": {}}
    client = FakeClient(payload=payload)
    fixtures = [fixture("game-1", NOW + timedelta(hours=6))]
    goalie_probe.collect_probe_events(state, fixtures, client, NOW)
    store = state["goalie_probe"]
    assert store["census"]["extra_section.anything"] == 1
    assert store["team_discovery"]["_league"]["injuries"]["status"] == "ok"
    assert store["team_discovery"]["12"]["roster"]["status"] == "ok"
    assert store["team_discovery"]["9"]["roster"]["status"] == "ok"
    urls_after_first = len(client.urls)
    goalie_probe.collect_probe_events(state, fixtures, client, NOW + timedelta(hours=1))
    # Successful endpoint discoveries are cached; only the summary re-fetches.
    assert len(client.urls) == urls_after_first + 1
    assert state["goalie_probe"]["census"]["extra_section.anything"] == 2


def athlete(aid, gp, minutes=None, **extra):
    row = {"id": aid, "statistics": [{"name": "games", "displayValue": str(gp)}]}
    if minutes is not None:
        row["minutes"] = minutes
    row.update(extra)
    return row


def finished_payload(home_starter="h1", away_starter="a1", flag_side=None):
    def side(prefix, starter_id):
        rows = [athlete(f"{prefix}1", 30, 3400 if starter_id == f"{prefix}1" else 300),
                athlete(f"{prefix}2", 10, 300 if starter_id == f"{prefix}1" else 3400)]
        if flag_side == prefix:
            rows[1 if starter_id == f"{prefix}1" else 0]["starter"] = True
        return {"athletes": rows}

    return {"goalies": {"homeTeam": side("h", home_starter), "awayTeam": side("a", away_starter)}}


def test_extract_merges_boxscore_toi_with_season_gp():
    # Real finished-game shape: top-level goalies carry season GP only;
    # the boxscore goalies category carries this game's TOI by keys index.
    def season_side(prefix):
        return {"teamId": prefix.upper(), "athletes": [athlete(f"{prefix}1", 30), athlete(f"{prefix}2", 10)]}

    def box_team(team_id, home_away, starter_id):
        return {
            "team": {"id": team_id},
            "homeAway": home_away,
            "players": [{
                "team": {"id": team_id},
                "statistics": [{
                    "name": "goalies",
                    "keys": ["goalsAgainst", "saves", "timeOnIce"],
                    "labels": ["GA", "SV", "TOI"],
                    "athletes": [{"athlete": {"id": starter_id}, "stats": ["2", "30", "59:42"]}],
                }],
            }],
        }

    home_box, away_box = box_team("H", "home", "h2"), box_team("A", "away", "a2")
    payload = {
        "goalies": {"homeTeam": season_side("h"), "awayTeam": season_side("a")},
        "boxscore": {
            "teams": [home_box | {"players": []}, away_box | {"players": []}],
            "players": home_box["players"] + away_box["players"],
        },
    }
    facts = goalie_probe.extract_goalie_facts(payload)
    # Boxscore says the GP-10 backup actually played; both sides unambiguous.
    assert facts["home"]["starter_id"] == "h2"
    assert facts["home"]["starter_source"] == "minutes"
    assert facts["home"]["ambiguous"] is False
    assert facts["away"]["starter_id"] == "a2"
    assert {g["id"]: g["gp"] for g in facts["home"]["goalies"]} == {"h1": 30.0, "h2": 10.0}


def test_extract_starter_by_minutes_majority():
    facts = goalie_probe.extract_goalie_facts(finished_payload())
    assert facts["home"]["starter_id"] == "h1"
    assert facts["home"]["starter_source"] == "minutes"
    assert facts["home"]["ambiguous"] is False


def test_extract_flag_contradicting_minutes_is_ambiguous():
    facts = goalie_probe.extract_goalie_facts(finished_payload(flag_side="h"))
    assert facts["home"]["starter_id"] == "h2"  # flag sits on the low-minutes athlete
    assert facts["home"]["ambiguous"] is True


def test_extract_split_minutes_and_missing_subtree_are_ambiguous():
    payload = {"goalies": {"homeTeam": {"athletes": [athlete("h1", 30, 1800), athlete("h2", 10, 1800)]},
                           "awayTeam": {"athletes": [athlete("a1", 30, 3400)]}}}
    facts = goalie_probe.extract_goalie_facts(payload)
    assert facts["home"]["ambiguous"] is True
    missing = goalie_probe.extract_goalie_facts({"odds": {}})
    assert missing["home"]["starter_id"] is None and missing["away"]["ambiguous"] is True


def nhl_game(day_offset, home="Alpha", away="Beta"):
    day = date(2026, 1, 1) + timedelta(days=day_offset)
    return Fixture("espn:nhl", f"g{day_offset}", home, away, day, datetime.combine(day, datetime.min.time(), UTC), "finished", (3, 2))


def test_oracle_ablation_insufficient_without_fetches():
    fixtures = [nhl_game(i) for i in range(35)]
    result = goalie_probe.oracle_ablation(fixtures, lambda fixture: None)
    assert result["n"] == 0
    assert result["excluded_fetch"] == 35
    assert result["verdict"].startswith("insufficient coverage")
    assert result["model_input_closed"] is False


def test_oracle_ablation_zero_effect_when_number_ones_always_start():
    fixtures = [nhl_game(i, "Alpha", "Beta") if i % 2 else nhl_game(i, "Beta", "Alpha") for i in range(75)]

    def fetch(fixture):
        return finished_payload(home_starter="h1", away_starter="a1")

    result = goalie_probe.oracle_ablation(fixtures, fetch)
    assert result["n"] >= 30
    assert result["arms"]["oracle_capped"]["mean_brier_delta"] == 0.0
    assert result["arms"]["oracle_capped"]["ci95"] == [0.0, 0.0]
    assert result["model_input_closed"] is True
    assert result["extraction_sources"] == {"minutes": result["n"] * 2}


def test_is_number_one_uses_prior_appearances_with_ties():
    appearances = goalie_probe.Counter({"h1": 10, "h2": 3})
    assert goalie_probe._is_number_one("h1", {"h1", "h2"}, appearances) is True
    assert goalie_probe._is_number_one("h2", {"h1", "h2"}, appearances) is False
    tied = goalie_probe.Counter({"h1": 5, "h2": 5})
    assert goalie_probe._is_number_one("h2", {"h1", "h2"}, tied) is True
    assert goalie_probe._is_number_one("h9", {"h1"}, tied) is False


def boxscore_only_payload(home_id, away_id):
    """Finished-summary shape with NO pre-game goalies block (live shape):
    season GP must come from reconstructed prior appearances, not payload."""

    def team(team_id, home_away, goalie_id):
        return {
            "team": {"id": team_id},
            "homeAway": home_away,
            "players": [{
                "team": {"id": team_id},
                "statistics": [{
                    "name": "goalies",
                    "keys": ["saves", "timeOnIce"],
                    "labels": ["SV", "TOI"],
                    "athletes": [{"athlete": {"id": goalie_id}, "stats": ["30", "59:42"]}],
                }],
            }],
        }

    home, away = team("H", "home", home_id), team("A", "away", away_id)
    return {"boxscore": {"teams": [home | {"players": []}, away | {"players": []}], "players": home["players"] + away["players"]}}


def test_oracle_runs_on_boxscore_only_payloads():
    fixtures = [nhl_game(i, "Alpha", "Beta") if i % 2 else nhl_game(i, "Beta", "Alpha") for i in range(75)]
    result = goalie_probe.oracle_ablation(fixtures, lambda fixture: boxscore_only_payload("h1", "a1"))
    assert result["n"] >= 30
    assert result["excluded_ambiguous"] == 0
    assert result["arms"]["oracle_capped"]["mean_brier_delta"] == 0.0
    assert result["extraction_sources"] == {"minutes": result["n"] * 2}
    assert result["gp_definition"].startswith("number one = most prior appearances")


def test_oracle_ablation_reports_arms_and_exclusions():
    fixtures = [nhl_game(i, "Alpha", "Beta") if i % 2 else nhl_game(i, "Beta", "Alpha") for i in range(75)]

    def fetch(fixture):
        if fixture.fixture_id.endswith("0"):
            return None
        home_one = not fixture.fixture_id.endswith("3")
        return finished_payload(home_starter="h1" if home_one else "h2", away_starter="a1")

    result = goalie_probe.oracle_ablation(fixtures, fetch)
    assert result["excluded_fetch"] == 8  # offsets 0, 10, ..., 70 — forecastable or not, fetch fails first
    assert result["n"] >= 30
    assert result["arms"]["oracle_capped"]["mean_brier_delta"] is not None
    assert result["arms"]["oracle_diagnostic_3pp"]["ci95"] is not None
    assert result["promotion_bar"] == 0.003  # summed scale: 0.0015/selection × 2
    assert result["promotion_bar_per_selection"] == 0.0015

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from factory321.automation import model, runner, sports_model
from factory321.automation.calibration import (
    COMBO_MARKETS,
    COMBO_SELECTIONS,
    Calibration,
    Observation,
)
from factory321.automation.calibration import VERSION as CALIBRATION_VERSION
from factory321.automation.espn import _fixture
from factory321.automation.source import ESPN_BASE, parse_espn

FIXTURES = Path("tests/fixtures/automation")


def history():
    data = json.loads((FIXTURES / "events.json").read_text())
    return [_fixture(final) for final in parse_espn(data, date(2026, 12, 27), f"{ESPN_BASE}/all/scoreboard") if final.league_id == "999"]


def target():
    return next(row for row in history() if row.fixture_id == "2001")


def forecast_value(combo, probability):
    probabilities = {
        "1x2": {"1": 0.65, "X": 0.20, "2": 0.15},
        "double_chance": {"1X": 0.85, "X2": 0.35, "12": 0.80},
        "over25": {"Over 2.5": 0.72, "Under 2.5": 0.28},
        "btts": {"Yes": 0.70, "No": 0.30},
    }
    baseline = {
        "1x2": {"1": 0.40, "X": 0.30, "2": 0.30},
        "double_chance": {"1X": 0.80, "X2": 0.60, "12": 0.70},
        "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50},
        "btts": {"Yes": 0.50, "No": 0.50},
    }
    for market in COMBO_MARKETS:
        binary = probabilities["over25"] if market == "1x2_over25" else probabilities["btts"]
        selections = [f"{result} & {goal}" for result in ("1", "X", "2") for goal in binary]
        probabilities[market] = model.joint_distribution(market, {selection: probabilities["1x2"][leg] * binary[goal] for selection in selections for leg, goal in [model.combo_parts(market, selection)]}, probabilities["1x2"], binary)
        baseline[market] = {selection: 0.20 if selection.startswith("1 &") else 0.15 for selection in selections}
    selection = "1 & Over 2.5" if combo == "1x2_over25" else "1 & Yes"
    probabilities[combo][selection] = probability
    probabilities[combo]["1 & Under 2.5" if combo == "1x2_over25" else "1 & No"] = 0.65 - probability
    return model.Forecast(probabilities, baseline, 1.5, 1.0, 0, 50, 5, 5, 10, 10)


@pytest.mark.parametrize(("market", "selection", "score", "won"), [
    ("1x2_over25", "1 & Over 2.5", (2, 1), True),
    ("1x2_over25", "1 & Over 2.5", (2, 0), False),
    ("1x2_over25", "X & Under 2.5", (1, 1), True),
    ("1x2_over25", "2 & Under 2.5", (0, 1), True),
    ("1x2_btts", "1 & Yes", (2, 1), True),
    ("1x2_btts", "1 & No", (2, 0), True),
    ("1x2_btts", "X & No", (0, 0), True),
    ("1x2_btts", "2 & Yes", (0, 1), False),
])
def test_combo_outcomes_require_both_legs(market, selection, score, won):
    assert model.outcome(market, selection, score) is won


def test_model_labels_are_descriptive():
    assert model.MODEL_VERSION == "soccer-model"
    assert sports_model.MODEL_VERSION == "winner-model"
    assert CALIBRATION_VERSION == "reliability-full-band"
    assert runner.compatible_version("reliability-" + "a1.0")
    assert not runner.compatible_version("reliability-unknown")


def test_combo_aliases_are_canonicalized():
    assert model.combo_parts("1x2_over25", "Home & Over 2.5") == ("1", "Over 2.5")
    assert model.combo_parts("1x2_over25", "Home & Over 3.5") == ("1", "Over 3.5")
    with pytest.raises(ValueError):
        model.combo_parts("1x2_over25", "Home & Over")  # no carried line: ambiguous once lines are derived
    assert model.combo_parts("1x2_btts", "Away & BTTS Yes") == ("2", "Yes")


def test_soccer_totals_line_is_derived_from_league_history():
    from types import SimpleNamespace

    from factory321.automation.calibration import _valid_selection

    reference = date(2026, 12, 27)

    def rows(total):
        return [SimpleNamespace(day=reference, score=(total - 1, 1)) for _ in range(40)]

    assert model._reference_total_line(rows(3), reference) == 3.5
    assert model._reference_total_line(rows(2), reference) == 2.5
    assert model._reference_total_line(rows(1), reference) == 1.5
    assert model.outcome("over25", "Over 3.5", (3, 1)) is True
    assert model.outcome("over25", "Over 3.5", (2, 1)) is False
    assert model.outcome("1x2_over25", "1 & Over 3.5", (3, 1)) is True
    assert model.outcome("1x2_over25", "1 & Over 3.5", (2, 1)) is False
    assert _valid_selection("soccer", "over25", "Over 3.5")
    assert _valid_selection("soccer", "1x2_over25", "2 & Under 3.5")
    assert not _valid_selection("soccer", "over25", "Over 3")
    assert not _valid_selection("soccer", "over25", "Over 2.25")


def test_picks_explain_when_no_combo_qualified():
    row = {"league": "espn:999", "sport": "soccer", "market": "1x2", "selection": "1", "selection_evidence": {"combo_forecasts": [{"qualifies": False}, {"qualifies": False}]}}
    note = runner._combo_note([row])
    assert "None met the gates" in note and "calibration-adaptive probability gates" in note and "8 pp edge" in note
    assert "Frozen combo picks: 1" in runner._combo_note([{**row, "market": "1x2_btts", "selection": "1 & Yes"}])
    qualifying = {**row, "selection_evidence": {"combo_forecasts": [{"qualifies": True}]}}
    assert "higher-ranked frozen selection is shown (one market per fixture)" in runner._combo_note([qualifying])
    assert "Historical combo evidence is unavailable" in runner._combo_note([{**row, "selection_evidence": {}}])
    legacy_candidates = {**row, "selection_evidence": {"combo_candidates": [{"selection": "1 & Yes"}]}}
    assert "1 qualifying combo candidate(s)" in runner._combo_note([legacy_candidates])


def test_joint_probabilities_are_normalized_and_match_single_marginals():
    value = model.forecast(target(), history(), as_of_day=date(2026, 12, 26))
    for market, binary in (("1x2_over25", "over25"), ("1x2_btts", "btts")):
        for probabilities in (value.probabilities, value.baseline):
            expected = [f"{result} & {goal}" for result in ("1", "X", "2") for goal in probabilities[binary]]
            assert set(probabilities[market]) == set(expected)
            assert sum(probabilities[market].values()) == pytest.approx(1)
            for result in ("1", "X", "2"):
                assert sum(probabilities[market][selection] for selection in expected if model.combo_parts(market, selection)[0] == result) == pytest.approx(probabilities["1x2"][result])
            for goal in probabilities[binary]:
                assert sum(probabilities[market][selection] for selection in expected if model.combo_parts(market, selection)[1] == goal) == pytest.approx(probabilities[binary][goal])


@pytest.mark.parametrize(("market", "selection"), [("1x2_over25", "1 & Over 2.5"), ("1x2_btts", "1 & Yes")])
def test_combo_can_win_market_selection(market, selection):
    value = forecast_value(market, 0.60)
    choice = model.pick(value)
    assert (choice.market, choice.selection) == (market, selection)
    assert choice.selection_evidence["rule"] == "joint score model; both legs supported"
    assert choice.selection_evidence["combo_candidates"]


def test_double_chance_protects_a_modest_favorite_with_draw_evidence():
    probabilities = {"1x2": {"1": 0.58, "X": 0.25, "2": 0.17}, "double_chance": {"1X": 0.83, "X2": 0.42, "12": 0.75}, "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50}, "btts": {"Yes": 0.50, "No": 0.50}}
    baseline = {"1x2": {"1": 0.40, "X": 0.30, "2": 0.30}, "double_chance": {"1X": 0.70, "X2": 0.60, "12": 0.70}, "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50}, "btts": {"Yes": 0.50, "No": 0.50}}
    value = model.Forecast(probabilities, baseline, 1.5, 1.0, 0, 50, 5, 5, 10, 10)
    choice = model.pick(value)
    assert (choice.market, choice.selection) == ("double_chance", "1X")
    assert choice.selection_evidence["rule"] == "draw protection for a modest favorite"


def test_winner_combo_candidate_reports_best_edge_and_gate():
    probabilities = {"winner": {"home": 0.62, "away": 0.38}, "winner_total": {"home & Over 226.5": 0.52, "home & Under 226.5": 0.10, "away & Over 226.5": 0.30, "away & Under 226.5": 0.08}}
    baseline = {"winner": {"home": 0.55, "away": 0.45}, "winner_total": {"home & Over 226.5": 0.47, "home & Under 226.5": 0.18, "away & Over 226.5": 0.25, "away & Under 226.5": 0.10}}
    value = model.Forecast(probabilities, baseline, 120.0, 106.5, 0.0, 100, 50, 50, 50, 50)
    candidate = sports_model.combo_candidate(value, "nba")
    assert candidate["selection"] == "home & Over 226.5"
    assert candidate["probability"] == pytest.approx(0.52)
    assert candidate["baseline"] == pytest.approx(0.47)
    assert candidate["edge"] == pytest.approx(0.05)
    assert candidate["threshold"] == sports_model.COMBO_MIN_PROBABILITY
    assert sports_model.combo_candidate(model.Forecast({}, {}, 1.5, 1.0, 0, 50, 5, 5, 10, 10), "nba") is None


def test_combo_selection_respects_both_legs_and_edge():
    value = forecast_value("1x2_over25", 0.60)
    value.probabilities["over25"] = {"Over 2.5": 0.55, "Under 2.5": 0.45}
    assert model.pick(value).market != "1x2_over25"
    value = forecast_value("1x2_btts", 0.25)
    assert model.pick(value).market != "1x2_btts"


def _synthetic_calibration(market, selection, probability, wins, count=30):
    observations = [
        Observation("soccer", market, selection, probability, index < wins, f"adaptive:{market}:{index}", date(2026, 12, 1), f"Home {index}", f"Away {index}")
        for index in range(count)
    ]
    return Calibration.fit(observations, sports=("soccer",))


def _goals_forecast(calibration, over_probability=0.58, over_baseline=0.50):
    probabilities = {
        "1x2": {"1": 0.40, "X": 0.30, "2": 0.30},
        "double_chance": {"1X": 0.70, "X2": 0.60, "12": 0.70},
        "over25": {"Over 2.5": over_probability, "Under 2.5": 1 - over_probability},
        "btts": {"Yes": 0.50, "No": 0.50},
    }
    baseline = {
        "1x2": {"1": 0.40, "X": 0.30, "2": 0.30},
        "double_chance": {"1X": 0.70, "X2": 0.60, "12": 0.70},
        "over25": {"Over 2.5": over_baseline, "Under 2.5": 1 - over_baseline},
        "btts": {"Yes": 0.50, "No": 0.50},
    }
    return model.Forecast(probabilities, baseline, 1.5, 1.0, 0, 50, 5, 5, 10, 10, probabilities, calibration)


def test_goals_gate_auto_relaxes_when_calibration_compresses_the_band():
    # Raw 62% Over selections historically landed near 55%: the nominal
    # gate mapped through the curve relaxes to ~55.3% instead of staying
    # unreachable at 62% in calibrated space.
    calibration = _synthetic_calibration("over25", "Over 2.5", 0.62, wins=16)
    assert calibration.curve("soccer", "over25").active
    assert model._adaptive_threshold("over25", 0.62, calibration) == pytest.approx(0.5526, abs=1e-3)
    # Without calibration the same 58% calibrated selection cannot clear
    # the nominal 62% gate, so no pick is made.
    assert model.pick(_goals_forecast(None)) is None
    choice = model.pick(_goals_forecast(calibration))
    assert (choice.market, choice.selection) == ("over25", "Over 2.5")
    assert choice.selection_evidence["ranked_markets"][0]["threshold"] == pytest.approx(0.5526, abs=1e-3)
    assert any("Calibration-adaptive probability gate" in reason for reason in choice.reasons)
    # The calibrated baseline-edge gate is unchanged: a 58% selection
    # against a 55% league baseline has no edge and still cannot qualify.
    assert model.pick(_goals_forecast(calibration, over_baseline=0.55)) is None


def test_goals_gate_stays_nominal_without_supported_calibration_evidence():
    sparse = _synthetic_calibration("over25", "Over 2.5", 0.62, wins=3, count=5)
    assert not sparse.curve("soccer", "over25").active
    assert model._adaptive_threshold("over25", 0.62, sparse) == 0.62
    assert model._adaptive_threshold("over25", 0.62, None) == 0.62
    # Non-goals markets are never adaptive.
    active = _synthetic_calibration("over25", "Over 2.5", 0.62, wins=16)
    assert model._adaptive_threshold("1x2", 0.55, active) == 0.55
    assert model._adaptive_threshold("double_chance", 0.72, active) == 0.72
    assert model.pick(_goals_forecast(sparse)) is None


def test_combo_leg_gate_auto_relaxes_with_calibration_evidence():
    value = forecast_value("1x2_over25", 0.60)
    value.probabilities["over25"] = {"Over 2.5": 0.57, "Under 2.5": 0.43}
    # A 57% calibrated goals leg does not meet the nominal 60% leg gate.
    assert model.pick(value).market != "1x2_over25"
    # When calibration evidence compresses the raw 60% band to ~50%, the
    # leg gate auto-relaxes (to the 52% floor) and the combo can qualify.
    calibration = _synthetic_calibration("over25", "Over 2.5", 0.60, wins=14)
    assert model._adaptive_threshold("over25", model.COMBO_LEG_MIN, calibration) == pytest.approx(0.52)
    calibrated = replace(value, raw_probabilities=value.probabilities, calibration=calibration)
    choice = model.pick(calibrated)
    assert (choice.market, choice.selection) == ("1x2_over25", "1 & Over 2.5")


def test_form_is_dynamic_and_neutral_sites_do_not_count_as_venue():
    rows = history()
    fixture = target()
    original = model.forecast(fixture, rows, as_of_day=date(2026, 12, 26))
    assert original.form["home"]["recent"]["games"] == 5
    assert original.form["home"]["venue"]["games"] == 4
    assert original.form["away"]["venue"]["games"] == 3
    changed = []
    for row in rows:
        if row.fixture_id in {"1025", "1037"}:
            row = replace(row, score=(4, 3))
        changed.append(row)
    revised = model.forecast(fixture, changed, as_of_day=date(2026, 12, 26))
    assert revised.form["goals"]["expected_total"] != original.form["goals"]["expected_total"]
    assert revised.probabilities != original.probabilities
    neutral = model.forecast(replace(fixture, neutral_site=True), rows, as_of_day=date(2026, 12, 26))
    assert neutral.form["neutral_site"] and neutral.form["home"]["venue"] is None and neutral.form["away"]["venue"] is None
    assert neutral.form["home"]["recent"]["games"] == 5


def test_combo_calibration_has_its_own_scope_and_preserves_marginals():
    values = forecast_value("1x2_btts", 0.60).probabilities
    observations = [Observation("soccer", "1x2_btts", "1 & Yes", 0.60, index < 2, f"espn:999:{index}", date(2026, 12, 1), f"Home {index}", f"Away {index}") for index in range(20)]
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert calibration.curve("soccer", "1x2_btts").active
    assert not calibration.curve("soccer", "all").active
    assert calibration.summary()["soccer_model_version"] == model.MODEL_VERSION
    adjusted = calibration.transform("soccer", values)["1x2_btts"]
    assert sum(adjusted.values()) == pytest.approx(1)
    assert adjusted["1 & Yes"] != values["1x2_btts"]["1 & Yes"]
    assert sum(adjusted[selection] for selection in COMBO_SELECTIONS["1x2_btts"] if selection.startswith("1 &")) == pytest.approx(values["1x2"]["1"])
    assert sum(adjusted[selection] for selection in COMBO_SELECTIONS["1x2_btts"] if selection.endswith("Yes")) == pytest.approx(values["btts"]["Yes"])


def test_old_soccer_receipts_are_removed_without_touching_nba(tmp_path):
    fixture = target()
    old = {"league": "espn:999", "fixture_id": "2001", "home": "Alpha", "away": "Beta", "kickoff_utc": fixture.kickoff.isoformat(), "market": "1x2", "selection": "1", "probability": 0.7, "baseline": 0.4, "result": "pending", "model_version": model.MODEL_VERSION + "-outdated", "sport": "soccer"}
    nba = {**old, "league": "espn:nba", "fixture_id": "nba-1", "sport": "nba", "market": "winner", "selection": "home", "model_version": sports_model.MODEL_VERSION}
    state = {"schema_version": 1, "fixtures": {"espn:999:2001": old, "espn:nba:nba-1": nba}, "calibration": {"version": CALIBRATION_VERSION, "scopes": {"soccer:1x2": {}, "nba:winner": {}}, "restored_scopes": ["soccer:1x2", "nba:winner"]}}
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(state))
    loaded = runner.load_state(path)
    assert list(loaded["fixtures"]) == ["espn:nba:nba-1"]
    # The NBA decision is untouched; as a current-model record it needs no
    # issuance stamp for _is_current_model (model_version itself is current).
    assert loaded["fixtures"]["espn:nba:nba-1"] == nba
    assert loaded["calibration"]["scopes"] == {"nba:winner": {}}
    assert loaded["calibration"]["restored_scopes"] == ["nba:winner"]


def test_descriptive_labels_migrate_without_rewriting_decisions(tmp_path):
    fixture = target()
    soccer = {"league": "espn:999", "fixture_id": "2001", "home": "Alpha", "away": "Beta", "kickoff_utc": fixture.kickoff.isoformat(), "market": "1x2", "selection": "1", "probability": 0.7, "baseline": 0.4, "result": "pending", "model_version": "soccer-dynamic-previous-label", "sport": "soccer", "form": {}, "selection_evidence": {}}
    nba = {**soccer, "league": "espn:nba", "fixture_id": "nba-1", "sport": "nba", "market": "winner", "selection": "home", "model_version": "espn-winner-previous-label"}
    state = {"schema_version": 1, "fixtures": {"espn:999:2001": soccer, "espn:nba:nba-1": nba}, "ticket_days": {"2026-12-27": {"sports": ["soccer"], "soccer_model_version": "soccer-dynamic-previous-label", "status": "no_picks"}, "2026-12-28": {"sports": ["nba"], "status": "no_picks"}, "2026-12-29": {"sports": ["soccer"], "soccer_model_version": "soccer-dc-unknown", "status": "no_picks"}}}
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(state))
    loaded = runner.load_state(path)
    assert loaded["fixtures"]["espn:999:2001"]["model_version"] == model.MODEL_VERSION
    assert loaded["fixtures"]["espn:nba:nba-1"]["model_version"] == sports_model.MODEL_VERSION
    assert loaded["fixtures"]["espn:999:2001"]["selection"] == "1"
    assert loaded["fixtures"]["espn:nba:nba-1"]["selection"] == "home"
    # The frozen soccer decision is retained but tagged with the model that
    # issued it; stale soccer no-pick evidence does not carry into the current model.
    assert loaded["fixtures"]["espn:999:2001"]["model_version_at_issuance"] == "soccer-dynamic-previous-label"
    assert loaded["ticket_days"] == {"2026-12-28": {"sports": ["nba"], "status": "no_picks"}}


def test_historical_dynamic_soccer_label_requires_a_positive_minor_identifier():
    assert runner._prior_dynamic_soccer_label("soccer-dc-" + "a1.1")
    assert not runner._prior_dynamic_soccer_label("soccer-dc-" + "a1.0")
    assert not runner._prior_dynamic_soccer_label("soccer-dc-unknown")


def test_stale_soccer_calibration_is_invalidated_by_model_change(tmp_path):
    observations = [Observation("soccer", "1x2_btts", "1 & Yes", 0.60, index < 2, f"espn:999:{index}", date(2026, 12, 1), f"Home {index}", f"Away {index}") for index in range(20)]
    summary = Calibration.fit(observations, sports=("soccer",)).summary()
    summary["soccer_model_version"] = "soccer-dynamic-previous-label"
    summary["version"] = "reliability-" + "a1.0"
    summary["restored_scopes"] = ["soccer:1x2_btts"]
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": 1, "fixtures": {}, "calibration": summary}))
    loaded = runner.load_state(path)["calibration"]
    # Feedback fitted to the superseded soccer model must not be restored
    # into the current soccer model, whatever markets it covers.
    assert "soccer_model_version" not in loaded
    assert loaded["version"] == CALIBRATION_VERSION
    assert loaded["restored_scopes"] == []
    assert not any(key.startswith("soccer:") for key in loaded["scopes"])
    assert Calibration.from_summary(loaded).curve("soccer", "1x2_btts") is None

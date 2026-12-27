import copy
import json
import math
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest

from soccer_factory.automation import model, runner, sports_model
from soccer_factory.automation.calibration import (
    MIN_BIN,
    MIN_FIXTURES,
    Calibration,
    Observation,
    frozen_observations,
    frozen_raw_probability,
    historical_observations,
    merge_observations,
    probability_bin,
)
from soccer_factory.automation.source import SAST, Fixture

FIXTURES = Path("tests/fixtures/automation")
NORTH = "espn:999"
PRE = datetime(2026, 12, 26, 10, tzinfo=UTC)
RUN_NOW = datetime(2026, 12, 27, 6, tzinfo=UTC)


def observation(index, probability, actual, *, sport="soccer", market="1x2", selection="1", day=date(2026, 12, 1), source="walk_forward", key=None, home=None, away=None, kickoff=None, settled_at=None, issued_at=None):
    return Observation(sport, market, selection, probability, actual, key if key is not None else f"test:{index}", day, home or f"Home {index}", away or f"Away {index}", kickoff, source, settled_at, issued_at)


def samples(probability, wins, count=20, *, start=0, sport="soccer", market="1x2", selection="1"):
    return [observation(start + index, probability, index < wins, sport=sport, market=market, selection=selection) for index in range(count)]


def forecast_value(probabilities=None, baseline=None):
    probabilities = probabilities or {
        "1x2": {"1": 0.60, "X": 0.25, "2": 0.15},
        "double_chance": {"1X": 0.85, "X2": 0.40, "12": 0.75},
        "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50},
        "btts": {"Yes": 0.50, "No": 0.50},
    }
    baseline = baseline or {
        "1x2": {"1": 0.40, "X": 0.30, "2": 0.30},
        "double_chance": {"1X": 0.85, "X2": 0.40, "12": 0.75},
        "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50},
        "btts": {"Yes": 0.50, "No": 0.50},
    }
    return model.Forecast(probabilities, baseline, 1.5, 1.0, 0.0, 50, 5, 5, 10, 10)


def ledger_record(index, probability=0.8, result="loss", *, fixture_id=None, home=None, away=None, kickoff=None, raw_probability=None, market="1x2", selection="1"):
    kickoff = kickoff or datetime.combine(date(2026, 12, 1) + timedelta(days=index), time(15), UTC)
    settled = kickoff + timedelta(hours=3) if result in {"win", "loss"} else None
    return {
        "league": NORTH, "league_name": "Northland First Division", "league_path": "espn/999", "model_version": model.MODEL_VERSION,
        "fixture_id": fixture_id or f"old-{index}", "home": home or f"Past Home {index}", "away": away or f"Past Away {index}",
        "kickoff_utc": kickoff.isoformat(), "original_kickoff_utc": kickoff.isoformat(), "kickoff_sast": kickoff.astimezone(SAST).strftime("%Y-%m-%d %H:%M SAST"),
        "issued_at": (kickoff - timedelta(days=1)).isoformat(), "market": market, "selection": selection,
        "probability": probability, "raw_probability": raw_probability if raw_probability is not None else probability,
        "baseline": 0.4, "edge": probability - 0.4, "result": result, "score": [2, 0] if result == "win" else [0, 2] if result == "loss" else None,
        "settled_at": settled.isoformat() if settled else None, "sport": "soccer",
    }


def execute(tmp_path, action="predict", now=RUN_NOW, **kwargs):
    return runner.run(action=action, target=date(2026, 12, 27), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", fixture_dir=FIXTURES, now=now, workers=1, sports="soccer", **kwargs)


@pytest.mark.parametrize(("left_wins", "right_wins", "direction", "inversion"), [(8, 16, "50_wins_less", False), (16, 8, "50_wins_more", True)])
def test_calibration_corrects_both_directions_and_reports_50_vs_60(left_wins, right_wins, direction, inversion):
    observations = samples(0.5, left_wins) + samples(0.6, right_wins, start=100)
    calibration = Calibration.fit(observations, sports=("soccer",))
    curve = calibration.curve("soccer", "1x2")
    assert curve.active and curve.fixtures == 40
    assert calibration.probability("soccer", "1x2", 0.5) == pytest.approx((left_wins + 5) / 30)
    assert calibration.probability("soccer", "1x2", 0.6) == pytest.approx((right_wins + 6) / 30)
    check = curve.summary()["50_vs_60"]
    assert check["direction"] == direction and check["rank_inversion"] is inversion
    assert check["calibrated_rank_inversion"] is inversion
    assert (calibration.probability("soccer", "1x2", 0.5) > calibration.probability("soccer", "1x2", 0.6)) is inversion


def test_sparse_samples_are_not_treated_as_clear_evidence():
    observations = samples(0.5, 0, MIN_BIN - 1) + samples(0.6, MIN_BIN - 1, MIN_BIN - 1, start=100)
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert not calibration.curve("soccer", "1x2").active
    assert calibration.probability("soccer", "1x2", 0.5) == 0.5
    assert calibration.probability("soccer", "1x2", 0.6) == 0.6
    assert calibration.curve("soccer", "1x2").summary()["50_vs_60"]["direction"] == "insufficient_sample"
    assert calibration.curve("soccer", "1x2").summary()["bins"][5]["calibrated"] is None

    observations += samples(0.7, 1, 2, start=200)
    assert len(observations) == MIN_FIXTURES
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert not calibration.curve("soccer", "1x2").active


def test_soccer_can_pool_market_evidence_when_an_individual_market_is_sparse():
    observations = samples(0.5, 8, 10, market="1x2", selection="1") + samples(0.6, 2, 10, start=100, market="double_chance", selection="1X")
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert not calibration.curve("soccer", "1x2").active
    assert not calibration.curve("soccer", "double_chance").active
    assert calibration.curve("soccer", "all").active
    assert calibration.probability("soccer", "1x2", 0.5) == pytest.approx(0.65)
    assert calibration.probability("soccer", "double_chance", 0.6) == pytest.approx(0.4)
    assert calibration.selection_info("soccer", "1x2", 0.5, 0.65)["fallback_scope"] == "soccer:all"


def test_calibration_summary_can_restore_active_feedback_when_history_is_unavailable():
    prior = Calibration.fit(samples(0.8, 2), sports=("soccer",))
    summary = prior.summary(PRE)
    restored = Calibration.fit([], sports=("soccer",)).with_prior(Calibration.from_summary(summary))
    assert restored.curve("soccer", "1x2").active
    assert restored.probability("soccer", "1x2", 0.8) == pytest.approx((2 + 8) / 30)
    assert "soccer:1x2" in restored.summary(PRE)["restored_scopes"]


def test_restored_summary_rejects_impossible_fixture_counts_and_preserves_probability_sums():
    summary = Calibration.fit(samples(0.8, 2), sports=("soccer",)).summary(PRE)
    direct = summary["scopes"]["soccer:1x2"]
    direct["bins"][8]["probability_sum"] = 15.123456789123
    restored = Calibration.from_summary(summary)
    assert restored.curve("soccer", "1x2").bins[8].probability_sum == pytest.approx(15.123456789123)
    direct["fixtures"] = direct["observations"] + 1
    assert Calibration.from_summary(summary).curve("soccer", "1x2") is None


def test_selection_audit_marks_cancelled_adjustments_as_unchanged():
    calibration = Calibration.fit(samples(0.8, 0), sports=("soccer",))
    info = calibration.selection_info("soccer", "1x2", 0.8, 0.8)
    assert not info["applied"] and info["adjustment_source"] == "unchanged"
    assert info["direct_calibrated_probability"] == pytest.approx(8 / 30)
    assert info["linked_adjustment_pp"] == pytest.approx((0.8 - 8 / 30) * 100)


def test_probability_bins_are_half_up_and_endpoints_are_included():
    assert [probability_bin(value) for value in (0, 0.44, 0.45, 0.5, 0.55, 0.6, 0.95, 1)] == [0, 4, 5, 5, 6, 6, 10, 10]
    for index in range(10):
        boundary = (index * 10 + 5) / 100
        assert probability_bin(math.nextafter(boundary, 0)) == index
        assert probability_bin(boundary) == index + 1
    with pytest.raises(ValueError):
        probability_bin(float("nan"))


def test_frozen_feedback_uses_raw_probability_and_only_known_settled_results():
    now = datetime(2026, 12, 26, 10, tzinfo=UTC)
    rows = [
        ledger_record(0, probability=0.8, raw_probability=0.6, result="win"),
        ledger_record(1, probability=0.6, result="loss"),
        ledger_record(2, probability=0.6, result="pending"),
        ledger_record(3, probability=0.6, result="void"),
        ledger_record(4, probability=0.6, result="win", kickoff=datetime(2026, 12, 26, 9, tzinfo=UTC)),
        ledger_record(5, probability=0.6, result="loss", kickoff=datetime(2026, 12, 27, 15, tzinfo=UTC)),
    ]
    rows[1].pop("raw_probability")
    rows[4]["settled_at"] = "2026-12-26T11:00:00Z"
    observations = frozen_observations(rows, as_of=now)
    assert [(row.probability, row.actual) for row in observations] == [(0.6, True), (0.6, False)]
    assert all(row.source == "frozen" for row in observations)


def test_espn_history_and_frozen_selection_are_counted_once():
    kickoff = datetime(2026, 12, 1, 15, tzinfo=UTC)
    history = observation(1, 0.65, True, key="espn:999:1", home="Alpha FC", away="Beta", kickoff=kickoff)
    other = observation(2, 0.35, False, selection="2", key="espn:999:1", home="Alpha FC", away="Beta", kickoff=kickoff)
    frozen = observation(3, 0.6, True, source="frozen", key="espn:999:old", home="Alpha", away="Beta", kickoff=kickoff + timedelta(minutes=5))
    merged = merge_observations([history, other], [frozen])
    assert len(merged) == 2
    assert next(row for row in merged if row.selection == "1") == frozen
    assert Calibration.fit(merged, sports=("soccer",)).curve("soccer", "1x2").fixtures == 1


def test_conflicting_duplicate_outcomes_are_excluded_and_earliest_frozen_receipt_wins():
    kickoff = datetime(2026, 12, 1, 15, tzinfo=UTC)
    earlier = observation(1, 0.6, True, source="frozen", key="espn:999:1", home="Alpha", away="Beta", kickoff=kickoff, issued_at=kickoff - timedelta(hours=2))
    later = observation(2, 0.7, True, source="frozen", key="espn:999:1", home="Alpha FC", away="Beta", kickoff=kickoff, issued_at=kickoff - timedelta(hours=1))
    assert merge_observations([later, earlier]) == [earlier]
    conflicting = observation(3, 0.6, False, source="walk_forward", key="espn:999:1", home="Alpha", away="Beta", kickoff=kickoff)
    assert merge_observations([earlier, conflicting]) == []


def test_fit_deduplicates_repeated_event_selection_without_collapsing_empty_keys():
    distinct = [observation(1, 0.6, True, key="", home="Alpha", away="Beta"), observation(2, 0.6, False, key="", home="Gamma", away="Delta")]
    assert len(merge_observations(distinct)) == 2
    observations = samples(0.6, 20)
    curve = Calibration.fit(observations + [observations[0]] * 10, sports=("soccer",)).curve("soccer", "1x2")
    assert curve.fixtures == curve.n == 20
    assert curve.bins[6].wins == 20
    assert Calibration.fit([observation(1, 0.6, True, selection="invalid")], sports=("soccer",)).curve("soccer", "1x2").n == 0
    assert Calibration.fit([observation(1, 0.6, True, sport="nba", market="winner", selection="draw")], sports=("nba",)).curve("nba", "winner").n == 0


def test_frozen_feedback_rejects_future_or_retroactive_issue_timestamps():
    valid = ledger_record(0, probability=0.8, result="win")
    future = copy.deepcopy(valid)
    future["issued_at"] = (PRE + timedelta(days=1)).isoformat()
    retroactive = copy.deepcopy(valid)
    retroactive["issued_at"] = (datetime.fromisoformat(valid["kickoff_utc"]) + timedelta(minutes=1)).isoformat()
    assert len(frozen_observations([valid, future, retroactive], as_of=PRE)) == 1
    direct = observation(1, 0.8, True, source="frozen", kickoff=datetime(2026, 12, 1, 15, tzinfo=UTC), settled_at=datetime(2026, 12, 1, 18, tzinfo=UTC), issued_at=PRE + timedelta(days=1))
    assert Calibration.fit([direct], sports=("soccer",), as_of=PRE).curve("soccer", "1x2").n == 0
    invalid_settlement = observation(2, 0.8, True, source="frozen", kickoff=datetime(2026, 12, 1, 15, tzinfo=UTC), settled_at=datetime(2026, 12, 1, 14, tzinfo=UTC))
    assert Calibration.fit([invalid_settlement], sports=("soccer",)).curve("soccer", "1x2").n == 0


def test_frozen_feedback_never_trains_on_an_adjusted_probability_as_raw():
    row = ledger_record(0, probability=0.8, result="win")
    row.pop("raw_probability")
    row["calibration"] = {"applied": True, "raw_probability": 0.6}
    assert frozen_observations([row], as_of=PRE)[0].probability == 0.6
    row["calibration"] = {"applied": True}
    assert frozen_observations([row], as_of=PRE) == []
    row["calibration"] = {"applied": False}
    assert frozen_observations([row], as_of=PRE)[0].probability == 0.8


def test_frozen_feedback_prefers_full_precision_raw_audit_and_checks_scores():
    row = ledger_record(0, probability=0.8, result="win", raw_probability=0.55)
    raw = math.nextafter(0.55, 0)
    row["raw_probabilities"] = {"1x2": {"1": raw}}
    assert frozen_raw_probability(row) == raw
    assert probability_bin(frozen_observations([row], as_of=PRE)[0].probability) == 5
    row.pop("raw_probabilities")
    row["calibration"] = {"applied": True, "raw_probability": raw}
    assert frozen_raw_probability(row) == raw
    row["score"] = [0, 2]
    assert frozen_observations([row], as_of=PRE) == []
    row["score"] = [True, 0]
    assert frozen_observations([row], as_of=PRE) == []


def test_unidentified_frozen_rows_do_not_collapse_or_inflate_fixture_counts():
    first = ledger_record(0, result="win")
    second = ledger_record(1, result="win", kickoff=datetime(2026, 12, 1, 15, tzinfo=UTC))
    for row in (first, second):
        row.pop("fixture_id")
    assert len(frozen_observations([first, second], as_of=PRE)) == 2
    assert Calibration.fit(frozen_observations([first, second], as_of=PRE), sports=("soccer",)).curve("soccer", "1x2").fixtures == 2
    first["home"] = first["away"] = ""
    assert frozen_observations([first], as_of=PRE) == []


def test_metrics_do_not_treat_missing_adjusted_raw_audit_as_raw():
    row = ledger_record(0, probability=0.8, result="win")
    row.pop("raw_probability")
    row["calibration"] = {"applied": True}
    assert runner._metrics({"fixtures": {"fixture": row}})["overall"]["raw_model_brier"] is None
    row["raw_probabilities"] = {"1x2": {"1": 0.6}}
    assert runner._metrics({"fixtures": {"fixture": row}})["overall"]["raw_model_brier"] == pytest.approx(0.16)


def test_settlement_without_timestamp_requires_a_safe_time_gap():
    now = datetime(2026, 12, 26, 0, 5, tzinfo=UTC)
    recent = ledger_record(0, result="win", kickoff=datetime(2026, 12, 25, 21, 30, tzinfo=UTC))
    older = ledger_record(1, result="win", kickoff=datetime(2026, 12, 25, 15, tzinfo=UTC))
    recent["settled_at"] = older["settled_at"] = None
    assert [item.fixture_key for item in frozen_observations([recent, older], as_of=now)] == [f"{NORTH}:old-1"]


def test_historical_feedback_waits_for_late_prior_day_games_and_rejects_naive_as_of():
    kickoff = datetime(2026, 12, 25, 23, 30, tzinfo=SAST)
    late = observation(1, 0.6, True, day=kickoff.date(), kickoff=kickoff)
    assert Calibration.fit([late], sports=("soccer",), as_of=datetime(2026, 12, 26, 0, tzinfo=SAST)).curve("soccer", "1x2").n == 0
    assert Calibration.fit([late], sports=("soccer",), as_of=kickoff + timedelta(hours=6)).curve("soccer", "1x2").n == 1
    with pytest.raises(ValueError, match="timezone"):
        Calibration.fit([], sports=("soccer",), as_of=datetime(2026, 12, 26))
    with pytest.raises(ValueError, match="timezone"):
        frozen_observations([], as_of=datetime(2026, 12, 26))


def test_replay_excludes_same_day_and_future_results_and_fit_is_point_in_time():
    rows = [Fixture("test", str(index), f"Home {index}", f"Away {index}", date(2026, 12, index), None, "finished", (1, 0)) for index in range(1, 5)]
    seen = []

    def fake_forecast(fixture, history, as_of_day=None):
        seen.append((fixture.day, [row.day for row in history], as_of_day))
        return model.Forecast({"1x2": {"1": 0.6}}, {}, 1, 1, 0, 30, 3, 3, 3, 3)

    observations = historical_observations(rows, "soccer", fake_forecast, lambda market, selection, score: True, date(2026, 12, 4))
    assert seen == [(date(2026, 12, 2), [date(2026, 12, 1)], date(2026, 12, 2)), (date(2026, 12, 3), [date(2026, 12, 1), date(2026, 12, 2)], date(2026, 12, 3))]
    assert len(observations) == 2
    future = [observation(index, 0.6, True, day=date(2026, 12, 4)) for index in range(20)]
    assert Calibration.fit(future, sports=("soccer",), before_day=date(2026, 12, 4)).curve("soccer", "1x2").n == 0


def test_soccer_pick_uses_calibrated_gates_and_keeps_raw_audit():
    value = forecast_value()
    assert model.pick(value).selection == "1"
    value.baseline["double_chance"]["X2"] = 0.75
    calibration = Calibration.fit(samples(0.5, 8) + samples(0.6, 2, start=100), sports=("soccer",))
    assert model.pick(value, calibration=calibration) is None

    value = forecast_value({
        "1x2": {"1": 0.54, "X": 0.26, "2": 0.20},
        "double_chance": {"1X": 0.80, "X2": 0.46, "12": 0.74},
        "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50},
        "btts": {"Yes": 0.50, "No": 0.50},
    })
    calibration = Calibration.fit(samples(0.5, 18), sports=("soccer",))
    choice = model.pick(value, calibration=calibration)
    assert choice.market == "1x2" and choice.selection == "1"
    assert choice.raw_probability == 0.54 and choice.probability > 0.55
    assert choice.calibration["applied"] and choice.edge == pytest.approx(choice.probability - choice.baseline)
    assert "Raw model 54.0%" in choice.reasons[-1]


def test_tied_distribution_anchor_is_deterministic_and_invalid_values_are_rejected():
    calibration = Calibration.fit(samples(1 / 3, 0), sports=("soccer",))
    probabilities = {"1": 1 / 3, "X": 1 / 3, "2": 1 / 3}
    forward = calibration.transform("soccer", {"1x2": probabilities})["1x2"]
    reverse = calibration.transform("soccer", {"1x2": dict(reversed(list(probabilities.items())))})["1x2"]
    assert forward == reverse
    assert forward["1"] < forward["X"] == forward["2"]
    asymmetric = {"1": 0.1, "X": 0.2, "2": 0.7}
    assert Calibration._normalise(asymmetric) == Calibration._normalise(dict(reversed(list(asymmetric.items()))))
    for value in (-0.1, 1.1, float("nan"), float("inf"), True):
        with pytest.raises(ValueError):
            calibration.transform("soccer", {"1x2": {"1": value}})


def test_soccer_double_chance_feedback_keeps_probabilities_coherent():
    calibration = Calibration.fit(samples(0.5, 18, market="double_chance", selection="1X") + samples(0.6, 2, start=100, market="double_chance", selection="X2"), sports=("soccer",))
    raw = forecast_value({
        "1x2": {"1": 0.30, "X": 0.20, "2": 0.50},
        "double_chance": {"1X": 0.50, "X2": 0.70, "12": 0.80},
        "over25": {"Over 2.5": 0.50, "Under 2.5": 0.50},
        "btts": {"Yes": 0.50, "No": 0.50},
    }).probabilities
    adjusted = calibration.transform("soccer", raw)
    assert adjusted != raw
    singles, doubles = adjusted["1x2"], adjusted["double_chance"]
    assert sum(singles.values()) == pytest.approx(1)
    assert doubles["1X"] == pytest.approx(singles["1"] + singles["X"])
    assert doubles["X2"] == pytest.approx(singles["X"] + singles["2"])
    assert doubles["12"] == pytest.approx(singles["1"] + singles["2"])
    assert sum(doubles.values()) == pytest.approx(2)


@pytest.mark.parametrize("sport", ["nba", "nfl"])
def test_sports_winner_feedback_can_reverse_a_raw_favorite(sport):
    probabilities = {"home": 0.60, "away": 0.40} if sport == "nba" else {"home": 0.60, "away": 0.38, "draw": 0.02}
    baseline = {"home": 0.40, "away": 0.60} if sport == "nba" else {"home": 0.40, "away": 0.55, "draw": 0.05}
    value = model.Forecast({"winner": probabilities}, {"winner": baseline}, 100, 90, 0, 50, 5, 5, 10, 10)
    calibration = Calibration.fit(samples(0.6, 0, sport=sport, market="winner", selection="home"), sports=(sport,))
    assert sports_model.pick(value, sport=sport).selection == "home"
    choice = sports_model.pick(value, calibration=calibration, sport=sport)
    assert choice.selection == "away" and choice.probability > 0.6
    assert choice.calibration["scope"] == f"{sport}:winner"
    assert sum(calibration.transform(sport, value.probabilities)["winner"].values()) == pytest.approx(1)


def test_runner_uses_durable_frozen_feedback_without_rewriting_receipts(tmp_path):
    records = [ledger_record(index, probability=0.7) for index in range(20)]
    state = {"schema_version": 1, "fixtures": {f"{row['league']}:{row['fixture_id']}": row for row in records}}
    (tmp_path / "ledger.json").write_text(json.dumps(state))
    original = copy.deepcopy(state["fixtures"])
    report, ok = execute(tmp_path)
    assert ok
    assert report["calibration"]["scopes"]["soccer:1x2"]["status"] == "active"
    assert report["calibration"]["scopes"]["soccer:1x2"]["sources"]["frozen"] == 20
    alpha = next(row for row in report["predictions"] if row["fixture_id"] == "2001")
    assert alpha["raw_probabilities"]["1x2"]["1"] != alpha["probabilities"]["1x2"]["1"]
    assert alpha["raw_probability"] is not None and alpha["calibration"] is not None
    assert "PROBABILITY CALIBRATION" in (tmp_path / "reports" / "latest.txt").read_text()
    assert "soccer:1x2: active" in (tmp_path / "reports" / "latest.txt").read_text()
    persisted = runner.load_state(tmp_path / "ledger.json")
    assert all(persisted["fixtures"][key] == row for key, row in original.items())
    card = (tmp_path / "reports" / "PICKS_2026-12-27.txt").read_bytes()
    second, ok = execute(tmp_path, now=RUN_NOW + timedelta(hours=1))
    assert ok and all(row.get("already_frozen") for row in second["predictions"])
    assert (tmp_path / "reports" / "PICKS_2026-12-27.txt").read_bytes() == card


@pytest.mark.parametrize(("offset", "restored"), [(-1, True), (1, False)])
def test_runner_restores_only_prior_calibration_known_at_the_run_time(tmp_path, monkeypatch, offset, restored):
    prior = Calibration.fit(samples(0.7, 2), sports=("soccer",)).summary(RUN_NOW + timedelta(hours=offset))
    (tmp_path / "ledger.json").write_text(json.dumps({"schema_version": 1, "fixtures": {}, "calibration": prior}))
    monkeypatch.setattr(runner, "calibration_observations", lambda *args, **kwargs: [])
    report, ok = execute(tmp_path)
    assert ok
    assert ("soccer:1x2" in report["calibration"]["restored_scopes"]) is restored
    alpha = next(row for row in report["predictions"] if row["fixture_id"] == "2001")
    assert (alpha["raw_probabilities"]["1x2"]["1"] != alpha["probabilities"]["1x2"]["1"]) is restored


def test_auto_settles_before_learning_for_new_picks(tmp_path, monkeypatch):
    records = [ledger_record(index, probability=0.7) for index in range(19)]
    pending = ledger_record(19, probability=0.8, result="pending", fixture_id="2001", home="Alpha", away="Beta", kickoff=datetime(2026, 12, 27, 15, tzinfo=UTC))
    records.append(pending)
    state = {"schema_version": 1, "fixtures": {f"{row['league']}:{row['fixture_id']}": row for row in records}}
    (tmp_path / "ledger.json").write_text(json.dumps(state))
    monkeypatch.setattr(runner, "calibration_observations", lambda *args, **kwargs: [])
    now = datetime(2026, 12, 27, 17, tzinfo=UTC)
    report, ok = execute(tmp_path, action="auto", now=now, freeze_before_minutes=0)
    assert ok
    assert report["calibration"]["scopes"]["soccer:1x2"]["fixtures"] == 20
    assert report["calibration"]["scopes"]["soccer:1x2"]["status"] == "active"
    alpha = runner.load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]
    assert alpha["result"] == "win" and alpha["probability"] == 0.8
    gamma = next(row for row in report["predictions"] if row["fixture_id"] == "2002")
    assert gamma["raw_probabilities"]["1x2"]["1"] != gamma["probabilities"]["1x2"]["1"]


def test_benchmark_reports_raw_and_calibrated_scores(tmp_path):
    report, ok = execute(tmp_path, action="benchmark")
    assert ok
    data = report["benchmark"][NORTH]
    assert data["1x2"]["n"] == 6
    assert data["1x2"]["raw_model_brier"] is not None
    assert data["1x2"]["model_brier"] == data["1x2"]["raw_model_brier"]
    assert "raw_selected" in data


def test_runner_benchmark_never_replays_same_day_results_for_feedback(tmp_path, monkeypatch):
    flags = []

    def replay(fixtures, as_of_day=None, *, include_as_of=False):
        flags.append(include_as_of)
        return []

    monkeypatch.setattr(runner, "calibration_observations", replay)
    report, ok = execute(tmp_path, action="benchmark")
    assert ok and flags == [False]
    assert report["calibration"]["scopes"]["soccer:1x2"]["observations"] == 0


@pytest.mark.parametrize("sport", ["soccer", "nba", "nfl"])
def test_benchmarks_apply_date_start_as_of_to_frozen_evidence(monkeypatch, sport):
    day = date(2026, 12, 26)
    league = NORTH if sport == "soccer" else f"espn:{sport}"
    fixture = Fixture(league, "fixture", "Home", "Away", day, None, "finished", (2, 0))
    if sport == "soccer":
        module = model
        value = forecast_value()
    else:
        module = sports_model
        probabilities = {"home": 0.5, "away": 0.5} if sport == "nba" else {"home": 0.49, "away": 0.49, "draw": 0.02}
        value = model.Forecast({"winner": probabilities}, {"winner": probabilities}, 100, 90, 0, 50, 5, 5, 10, 10)
    monkeypatch.setattr(module, "forecast", lambda *args, **kwargs: value)
    original = Calibration.fit
    seen = []

    def capture(cls, observations, **kwargs):
        seen.append(kwargs)
        return original(observations, **kwargs)

    monkeypatch.setattr(Calibration, "fit", classmethod(capture))
    module.benchmark([fixture], as_of_day=day, observations=[])
    assert seen == [{"sports": (sport,), "before_day": day, "as_of": datetime.combine(day, time.min, SAST)}]


@pytest.mark.parametrize(("sport", "market", "selection"), [
    ("soccer", "1x2", "1"), ("soccer", "double_chance", "1X"),
    ("soccer", "over25", "Over 2.5"), ("soccer", "btts", "Yes"),
    ("nba", "winner", "home"), ("nfl", "winner", "home"),
])
def test_entire_probability_band_is_calibrated_ranked_and_compared(sport, market, selection):
    observations = []
    for index in range(11):
        observations.extend(samples(index / 10, 20 - 2 * index, start=index * 100, sport=sport, market=market, selection=selection))
    calibration = Calibration.fit(observations, sports=(sport,))
    curve = calibration.curve(sport, market)
    assert curve.active and curve.fixtures == 220
    summary = curve.summary()
    assert [item["label"] for item in summary["bins"]] == list(range(0, 101, 10))
    assert summary["supported_bands"] == summary["ranked_bands"] == 11
    assert summary["expected_calibration_error"] == pytest.approx(6 / 11, abs=1e-6)
    assert summary["max_calibration_error"] == 1
    for index, item in enumerate(summary["bins"]):
        expected = (20 - index) / 30
        assert item["n"] == 20 and item["wins"] == 20 - 2 * index
        assert item["calibrated"] == pytest.approx(expected, abs=1e-6)
        assert item["observed_rank"] == item["calibrated_rank"] == index + 1
        assert item["adjustment_pp"] == pytest.approx((expected - index / 10) * 100, abs=1e-6)
        assert calibration.probability(sport, market, index / 10) == pytest.approx(expected)
    assert [(row["lower_label"], row["higher_label"]) for row in summary["band_comparisons"]] == [(index * 10, (index + 1) * 10) for index in range(10)]
    assert all(row["direction"] == "lower_wins_more" and row["rank_inversion"] and row["calibrated_rank_inversion"] for row in summary["band_comparisons"])
    assert len(summary["rank_inversions"]) == len(summary["calibrated_rank_inversions"]) == len(summary["pairwise_comparisons"]) == 55
    assert summary["eligible_pair_count"] == 55
    assert any((row["lower_label"], row["higher_label"]) == (0, 100) for row in summary["rank_inversions"])
    assert any((row["lower_label"], row["higher_label"]) == (20, 80) for row in summary["rank_inversions"])
    info = calibration.selection_info(sport, market, 0.8, calibration.probability(sport, market, 0.8))
    assert info["raw_probability"] == 0.8 and info["observed_rank"] == info["calibrated_rank"] == 9
    assert info["adjustment_source"] == "direct" and info["bin_range"] == [0.75, 0.85]


def test_unsupported_bands_stay_raw_and_supported_neighbors_fade_continuously():
    observations = samples(0.5, 0) + samples(0.6, 9, 9, start=100)
    calibration = Calibration.fit(observations, sports=("soccer",))
    curve = calibration.curve("soccer", "1x2")
    assert curve.active
    assert curve.value(0.5) == pytest.approx(1 / 6)
    for value in (0.4, 0.44, 0.45, 0.55, 0.6, 0.61, 0.649, 1):
        assert curve.value(value) == pytest.approx(value)
    assert curve.value(0.45 - 1e-8) == pytest.approx(curve.value(0.45 + 1e-8), abs=1e-6)
    assert curve.value(0.55 - 1e-8) == pytest.approx(curve.value(0.55 + 1e-8), abs=1e-6)
    assert curve.support(0.6) == 0
    summary = curve.summary()
    assert summary["bins"][4]["evidence"] == "raw" and summary["bins"][4]["calibrated"] is None
    assert summary["bins"][6]["n"] == 9 and summary["bins"][6]["evidence"] == "raw"
    assert summary["bins"][6]["win_rate"] == 1 and summary["bins"][6]["calibrated"] is None
    assert summary["bins"][6]["observed_rank"] is None
    assert summary["band_comparisons"][5]["status"] == "insufficient_sample"


def test_supported_adjacent_bands_interpolate_and_noncentral_inversions_are_reported():
    observations = samples(0.2, 18) + samples(0.3, 2, start=100) + samples(0.8, 16, start=200) + samples(0.9, 4, start=300)
    calibration = Calibration.fit(observations, sports=("soccer",))
    curve = calibration.curve("soccer", "1x2")
    assert curve.value(0.25) == pytest.approx((20 / 30 + 5 / 30) / 2)
    assert curve.value(0.85) == pytest.approx((24 / 30 + 13 / 30) / 2)
    assert curve.value(0.2) > curve.value(0.3)
    assert curve.value(0.8) > curve.value(0.9)
    summary = curve.summary()
    assert summary["band_comparisons"][2]["direction"] == "lower_wins_more"
    assert summary["band_comparisons"][8]["calibrated_direction"] == "lower_more"
    assert {(row["lower_label"], row["higher_label"]) for row in summary["rank_inversions"]} == {(20, 30), (20, 80), (20, 90), (80, 90)}
    pair = next(row for row in summary["pairwise_comparisons"] if (row["lower_label"], row["higher_label"]) == (20, 80))
    assert pair["direction"] == "lower_wins_more" and pair["calibrated_direction"] == "lower_less"
    assert summary["bins"][2]["observed_rank"] == 1
    assert summary["bins"][8]["observed_rank"] == 2
    assert summary["bins"][9]["observed_rank"] == 3
    assert summary["bins"][3]["observed_rank"] == 4


def test_tied_observed_rates_share_ranks_and_do_not_claim_an_inversion():
    observations = samples(0.2, 10) + samples(0.4, 10, start=100) + samples(0.8, 10, start=200)
    summary = Calibration.fit(observations, sports=("soccer",)).curve("soccer", "1x2").summary()
    assert [summary["bins"][index]["observed_rank"] for index in (2, 4, 8)] == [1, 1, 1]
    assert not summary["rank_inversions"]
    assert not summary["calibrated_rank_inversions"]
    assert summary["bins"][2]["calibrated_rank"] == 3
    assert summary["bins"][8]["calibrated_rank"] == 1


@pytest.mark.parametrize(("sport", "market", "values", "selection", "other"), [
    ("soccer", "over25", {"Over 2.5": 0.8, "Under 2.5": 0.2}, "Over 2.5", "Under 2.5"),
    ("soccer", "btts", {"Yes": 0.8, "No": 0.2}, "Yes", "No"),
    ("nba", "winner", {"home": 0.8, "away": 0.2}, "home", "away"),
    ("nfl", "winner", {"home": 0.8, "away": 0.18, "draw": 0.02}, "home", "away"),
])
def test_linked_complements_keep_raw_audit_and_normalize(sport, market, values, selection, other):
    calibration = Calibration.fit(samples(0.8, 2, sport=sport, market=market, selection=selection), sports=(sport,))
    original = copy.deepcopy(values)
    adjusted = calibration.transform(sport, {market: values})[market]
    assert values == original
    assert adjusted[selection] == pytest.approx(1 / 3)
    assert sum(adjusted.values()) == pytest.approx(1)
    assert adjusted[other] > values[other]
    info = calibration.selection_info(sport, market, values[other], adjusted[other])
    assert info["evidence"] == "raw" and info["adjustment_source"] == "linked"
    assert info["raw_probability"] == values[other] and info["calibrated_probability"] == adjusted[other]
    if sport == "nfl":
        assert adjusted["draw"] > values["draw"]


@pytest.mark.parametrize(("sport", "market", "values", "first", "second"), [
    ("soccer", "over25", {"Over 2.5": 0.6, "Under 2.5": 0.4}, "Over 2.5", "Under 2.5"),
    ("nba", "winner", {"home": 0.6, "away": 0.4}, "home", "away"),
])
def test_binary_markets_combine_evidence_from_both_supported_bands(sport, market, values, first, second):
    observations = samples(0.6, 0, sport=sport, market=market, selection=first) + samples(0.4, 0, start=100, sport=sport, market=market, selection=second)
    calibration = Calibration.fit(observations, sports=(sport,))
    adjusted = calibration.transform(sport, {market: values})[market]
    assert adjusted[first] == pytest.approx((0.2 + (1 - 4 / 30)) / 2)
    assert adjusted[second] == pytest.approx(1 - adjusted[first])
    assert sum(adjusted.values()) == pytest.approx(1)
    assert calibration.selection_info(sport, market, values[first], adjusted[first])["adjustment_source"] == "direct_and_linked"


def test_double_chance_only_reconstructs_a_coherent_distribution():
    calibration = Calibration.fit(samples(0.8, 2, market="double_chance", selection="1X"), sports=("soccer",))
    raw = {"double_chance": {"1X": 0.8, "X2": 0.5, "12": 0.7}}
    adjusted = calibration.transform("soccer", raw)["double_chance"]
    assert adjusted["1X"] == pytest.approx(1 / 3)
    assert sum(adjusted.values()) == pytest.approx(2)
    assert all(0 <= value <= 1 for value in adjusted.values())
    assert raw["double_chance"] == {"1X": 0.8, "X2": 0.5, "12": 0.7}


def test_both_soccer_linked_scopes_contribute_without_rewriting_raw_probabilities():
    observations = samples(0.5, 18, market="1x2", selection="1") + samples(0.8, 2, start=100, market="double_chance", selection="1X")
    calibration = Calibration.fit(observations, sports=("soccer",))
    raw = {"1x2": {"1": 0.5, "X": 0.3, "2": 0.2}, "double_chance": {"1X": 0.8, "X2": 0.5, "12": 0.7}}
    original = copy.deepcopy(raw)
    adjusted = calibration.transform("soccer", raw)
    assert raw == original
    singles, doubles = adjusted["1x2"], adjusted["double_chance"]
    assert singles == pytest.approx({"1": 0.4875, "X": 0.1325, "2": 0.38})
    assert doubles == pytest.approx({"1X": singles["1"] + singles["X"], "X2": singles["X"] + singles["2"], "12": singles["1"] + singles["2"]})
    assert sum(singles.values()) == pytest.approx(1) and sum(doubles.values()) == pytest.approx(2)
    assert calibration.selection_info("soccer", "1x2", 0.5, singles["1"])["adjustment_source"] == "direct_and_linked"
    assert calibration.selection_info("soccer", "double_chance", 0.8, doubles["1X"])["linked_scopes"] == ["1x2"]


def test_soccer_pooled_fallback_reports_its_contributing_markets():
    observations = samples(0.8, 2, market="1x2", selection="1")
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert calibration.curve("soccer", "all").active
    assert calibration.probability("soccer", "over25", 0.8) == pytest.approx(1 / 3)
    assert calibration.selection_info("soccer", "over25", 0.8, 1 / 3)["fallback_scope"] == "soccer:all"
    assert calibration.curve("soccer", "all").summary()["market_counts"] == {"1x2": 20}
    observations.extend(samples(0.8, 2, start=100, market="double_chance", selection="1X"))
    calibration = Calibration.fit(observations, sports=("soccer",))
    assert calibration.probability("soccer", "over25", 0.8) == pytest.approx(0.24)
    assert calibration.selection_info("soccer", "over25", 0.8, 0.24)["fallback_scope"] == "soccer:all"
    assert calibration.curve("soccer", "all").summary()["market_counts"] == {"1x2": 20, "double_chance": 20}


def test_summary_restores_direct_bins_and_rebuilds_full_band_diagnostics():
    summary = Calibration.fit(samples(0.2, 18) + samples(0.3, 2, start=100), sports=("soccer",)).summary(PRE)
    for scope in summary["scopes"].values():
        scope.pop("market_counts", None)
        scope.pop("band_comparisons", None)
        scope.pop("rank_inversions", None)
        for item in scope["bins"]:
            item.pop("observed_rank", None)
            item.pop("calibrated_rank", None)
    restored = Calibration.from_summary(summary)
    assert restored.probability("soccer", "1x2", 0.2) == pytest.approx(20 / 30)
    assert restored.probability("soccer", "1x2", 0.3) == pytest.approx(5 / 30)
    data = restored.curve("soccer", "1x2").summary()
    assert len(data["band_comparisons"]) == 10
    assert data["bins"][2]["observed_rank"] == 1
    assert data["rank_inversions"][0]["lower_label"] == 20


def test_human_reports_show_all_bands_and_noncentral_rank_changes():
    observations = samples(0.2, 18) + samples(0.3, 2, start=100) + samples(0.8, 16, start=200) + samples(0.9, 4, start=300)
    summary = Calibration.fit(observations, sports=("soccer",)).summary(PRE)
    text = "\n".join(runner._calibration_lines({"calibration": summary}))
    assert "0–100%" in text and "Unsupported bands retain raw" in text
    for label in range(0, 101, 10):
        assert f"{label}%" in text
    assert "obs rank 1, adj rank 2" in text and "obs rank 2, adj rank 1" in text
    assert "20% > 30% observed" in text and "80% > 90% observed" in text
    assert "20% 90.0% > 30% 10.0%" in text
    assert "80% 80.0% > 90% 20.0%" in text
    assert "Full-band ECE" in text

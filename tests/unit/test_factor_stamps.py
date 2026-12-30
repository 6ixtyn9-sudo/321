"""Phase 0 factor-programme instrumentation (docs/321-factor-programme.md).

Schema-v2 ticket stamps record the calibration haircut (adjustment_pp,
calibrated - raw, negative = haircut) and rest/form evidence at freeze.
Derivation must never read them: these tests pin the stamp contents, the
sign convention, None-vs-0.0 semantics, price-capture preservation, and
byte-identical derivation with/without the shadow log.
"""

from datetime import UTC, date, datetime, time, timedelta
from types import SimpleNamespace

import pytest

from factory321.automation import runner, sports_model
from factory321.automation.source import Fixture


class _Curve:
    def __init__(self, active=True, ece=0.02):
        self.active = active
        self.expected_calibration_error = ece


class _Calibration:
    def __init__(self, curve=None):
        self._curve = curve or _Curve()

    def curve(self, sport, market):
        return self._curve


MOMENT = datetime(2026, 12, 30, 6, tzinfo=UTC)


def _fixture(odds=None, kickoff=None):
    return Fixture(
        "espn:nba", "f1", "Strong", "Weak", date(2026, 12, 30), kickoff,
        "scheduled", None, odds=odds or {"book": "DraftKings", "home": 2.0, "away": 1.8},
    )


def _stamp(selection, moment=MOMENT, **kwargs):
    return runner._ticket_stamp(_fixture(), selection, "nba", moment, _Calibration(), False, **kwargs)


def test_stamp_adjustment_pp_uses_calibration_info_and_fixed_sign():
    # Miami profile: raw 67.7% haircut to 61.7% -> adjustment_pp -6.0 (negative).
    selection = SimpleNamespace(
        market="winner", selection="home", probability=0.617,
        raw_probability=0.677, calibration={"adjustment_pp": -6.043},
    )
    assert _stamp(selection)["adjustment_pp"] == pytest.approx(-6.043)
    # Denver profile: curve raised it -> positive, never flipped to negative.
    selection = SimpleNamespace(
        market="winner", selection="home", probability=0.601,
        raw_probability=0.589, calibration={"adjustment_pp": 1.273},
    )
    assert _stamp(selection)["adjustment_pp"] == pytest.approx(1.273)


def test_stamp_adjustment_pp_falls_back_to_raw_probability():
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.758)
    assert _stamp(selection)["adjustment_pp"] == pytest.approx(-5.8)
    # No raw/calibration evidence (synthetic selections): None, never 0.0.
    bare = SimpleNamespace(market="winner", selection="home", probability=0.70)
    assert _stamp(bare)["adjustment_pp"] is None


def test_stamp_schema_v2_rest_evidence_from_context():
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.70)
    context = {"history_finished_games": 51, "home": {"rest_days": 4.0}, "away": {"rest_days": 7.0}}
    stamp = _stamp(selection, context=context)
    assert stamp["stamp_schema_version"] == 2
    assert stamp["rest_days_home"] == pytest.approx(4.0)
    assert stamp["rest_days_away"] == pytest.approx(7.0)
    assert stamp["rest_delta_days"] == pytest.approx(-3.0)
    assert stamp["rest_elo"] is None and stamp["blend_weight"] is None
    assert stamp["form_status"] == "partial_history"


def test_stamp_schema_v2_rest_evidence_from_form_and_defaults():
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.70)
    form = {"rest_elo": -4.0, "blend_weight": 0.35, "rest_days_home": 1, "rest_days_away": 3}
    stamp = _stamp(selection, form_evidence=form)
    assert stamp["rest_days_home"] == 1 and stamp["rest_days_away"] == 3
    assert stamp["rest_delta_days"] == -2
    assert stamp["rest_elo"] == pytest.approx(-4.0) and stamp["blend_weight"] == pytest.approx(0.35)
    assert stamp["form_status"] == "ok"
    # Context rest days win over form integers when both are present;
    # form-only fields (rest_elo/blend) still come from the form dict.
    context = {"history_finished_games": 9, "home": {"rest_days": 4.0}, "away": {"rest_days": 7.0}}
    mixed = _stamp(selection, form_evidence=form, context=context)
    assert mixed["rest_days_home"] == pytest.approx(4.0) and mixed["rest_elo"] == pytest.approx(-4.0)
    # Nothing recorded: schema v2 present, evidence None (never 0 days).
    bare = _stamp(selection)
    assert bare["stamp_schema_version"] == 2
    assert bare["rest_days_home"] is None and bare["rest_delta_days"] is None
    assert bare["rest_elo"] is None and bare["blend_weight"] is None and bare["form_status"] is None


def test_price_capture_preserves_freeze_evidence_fields():
    kickoff = datetime(2026, 12, 30, 15, tzinfo=UTC)
    priced = _fixture(kickoff=kickoff)
    selection = SimpleNamespace(
        market="winner", selection="home", probability=0.70,
        raw_probability=0.758, calibration={"adjustment_pp": -5.8},
    )
    unpriced = Fixture("espn:nba", "f1", "Strong", "Weak", date(2026, 12, 30), kickoff, "scheduled", None, odds=None)
    stamp = runner._ticket_stamp(
        unpriced, selection, "nba", MOMENT, _Calibration(), False,
        form_evidence={"rest_elo": -4.0, "blend_weight": 0.35, "rest_days_home": 1, "rest_days_away": 3},
    )
    assert stamp["priced"] is False and stamp["adjustment_pp"] == pytest.approx(-5.8)
    record = {
        "league": "espn:nba", "fixture_id": "f1", "sport": "nba", "market": "winner",
        "selection": "home", "probability": 0.70, "result": "pending",
        "kickoff_utc": "2026-12-30T15:00:00Z", "freeze_deadline_utc": "2026-12-30T14:00:00Z",
        "ticket": stamp,
    }
    moment = datetime(2026, 12, 30, 13, 0, tzinfo=UTC)
    assert runner._capture_missing_price(record, priced, moment, None, "fixture", {}) is True
    assert record["ticket"]["priced"] is True and record["ticket"]["price_captured_at"] == "2026-12-30T13:00:00Z"
    # Freeze-time evidence is never recomputed at capture time.
    assert record["ticket"]["adjustment_pp"] == pytest.approx(-5.8)
    assert record["ticket"]["rest_days_home"] == 1 and record["ticket"]["rest_elo"] == pytest.approx(-4.0)
    assert record["ticket"]["stamp_schema_version"] == 2 and record["ticket"]["form_status"] == "ok"


def test_sports_model_form_carries_explicit_rest_days():
    def game(day, home, away, fid):
        return Fixture("espn:nba", fid, home, away, day, datetime.combine(day, time(15), UTC), "finished", (100, 90))

    reference = date(2026, 12, 27)
    rows = [game(reference - timedelta(days=1), "Alpha", "Gamma", "a-last"),
            game(reference - timedelta(days=4), "Beta", "Gamma", "b-last")]
    assert sports_model._rest_days(rows, reference, "alpha", "beta") == (1, 4)
    assert sports_model._rest_days(rows, reference, "alpha", "nobody") == (1, None)
    # Forecast-level: both teams played recently, rest days land in form.
    history = []
    for index in range(18):
        history.append(game(reference - timedelta(days=90 - 4 * index), "Alpha", "Gamma", f"a{index}"))
        history.append(game(reference - timedelta(days=88 - 4 * index), "Beta", "Gamma", f"b{index}"))
    history.append(game(reference - timedelta(days=1), "Alpha", "Gamma", "a-fin"))
    history.append(game(reference - timedelta(days=4), "Beta", "Gamma", "b-fin"))
    fixture = Fixture("espn:nba", "alpha-beta", "Alpha", "Beta", reference, datetime.combine(reference, time(15), UTC), "scheduled")
    value = sports_model.forecast(fixture, history, as_of_day=reference)
    assert value is not None and value.form is not None
    assert value.form["rest_days_home"] == 1 and value.form["rest_days_away"] == 4
    assert value.form["rest_delta_days"] == -3


def _legacy_row(fixture_id, probability, decimal, stamp_extra):
    return {
        "league": "espn:nba", "league_name": "NBA", "fixture_id": fixture_id, "sport": "nba",
        "market": "winner", "selection": "home", "probability": probability,
        "result": "pending", "kickoff_utc": "2026-12-30T15:00:00Z", "issued_at": "2026-12-30T06:00:00Z",
        "ticket": {
            "rule": "ticket-standard", "priced": True, "decimal": decimal,
            "ev": round(probability * decimal - 1, 6), "ece_pp": 2.0,
            "calibration_active": True, "eligible": True, "qualifies": True,
            "min_ev": 0.05, "min_probability": None, "cover_multiple": None,
            "max_legs": 4, "max_tickets": 4, "max_per_league": 2,
            "sport_strength": None, "suspended": False, **stamp_extra,
        },
    }


def test_shadow_flags_leave_derivation_byte_identical():
    from factory321.automation.presentation import compute_shadow_flags, derive_tickets

    rows = [
        _legacy_row("deep", 0.617, 2.0, {"adjustment_pp": -6.0, "rest_days_home": 1.0, "rest_days_away": 3.0}),
        _legacy_row("v1", 0.70, 2.0, {}),  # schema v1: no adjustment/rest fields
    ]
    plain = derive_tickets(rows)
    shadow_log: list[dict] = []
    shadowed = derive_tickets(rows, shadow_log)
    assert shadowed == plain and len(plain) == 1
    assert [entry["fixture_id"] for entry in shadow_log] == ["deep", "v1"]
    deep = shadow_log[0]["flags"]
    assert deep["haircut_deep"] is True and deep["haircut_positive"] is False
    assert deep["rest_disadvantage"] is True and deep["rest_advantage"] is False
    # v1 stamps: flags are None (not recorded), never False.
    assert all(value is None for value in shadow_log[1]["flags"].values())
    # Direct helper: away-backed rest advantage mirrors the sign.
    flags = compute_shadow_flags({"adjustment_pp": 6.0, "rest_days_home": 1.0, "rest_days_away": 3.0}, backed_home=False)
    assert flags.haircut_positive is True and flags.rest_advantage is True and flags.rest_disadvantage is False
    # Booleans/garbage are not numeric evidence.
    flags = compute_shadow_flags({"adjustment_pp": True, "rest_days_home": "x", "rest_days_away": 3.0}, backed_home=True)
    assert flags.haircut_deep is None and flags.rest_advantage is None

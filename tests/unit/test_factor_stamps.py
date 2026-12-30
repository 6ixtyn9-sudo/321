"""Phase 0 factor-programme instrumentation.

Ticket stamps record the calibration haircut (adjustment_pp,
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


def test_stamp_adjustment_pp_fallback_requires_calibration_block():
    # Calibration block present but without a stamped adjustment: derive
    # from (probability - raw_probability).
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.758, calibration={})
    assert _stamp(selection)["adjustment_pp"] == pytest.approx(-5.8)
    # No calibration block at all: None even when raw == probability —
    # never a fabricated 0.0 claiming a curve existed and changed nothing.
    uncalibrated = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.70)
    assert _stamp(uncalibrated)["adjustment_pp"] is None
    bare = SimpleNamespace(market="winner", selection="home", probability=0.70)
    assert _stamp(bare)["adjustment_pp"] is None


def test_stamp_rest_evidence_from_context():
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.70)
    context = {"history_finished_games": 51, "home": {"rest_days": 4.0}, "away": {"rest_days": 7.0}}
    stamp = _stamp(selection, context=context)
    assert stamp["rest_days_home"] == pytest.approx(4.0)
    assert stamp["rest_days_away"] == pytest.approx(7.0)
    assert stamp["rest_delta_days"] == pytest.approx(-3.0)
    assert stamp["rest_elo"] is None and stamp["blend_weight"] is None
    assert stamp["form_status"] == "partial_history"


def test_stamp_rest_evidence_from_form_and_defaults():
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
    # Nothing recorded: evidence fields present but None (never 0 days).
    bare = _stamp(selection)
    assert bare["rest_days_home"] is None and bare["rest_delta_days"] is None
    assert bare["rest_elo"] is None and bare["blend_weight"] is None and bare["form_status"] is None


def test_rest_days_are_path_independent_integers_and_soccer_form_neutral():
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.70)
    fractional = _stamp(selection, context={"history_finished_games": 9, "home": {"rest_days": 1.4}, "away": {"rest_days": 0.5}})
    integer = _stamp(selection, form_evidence={"rest_elo": 4.0, "blend_weight": 0.35, "rest_days_home": 1, "rest_days_away": 0})
    for key in ("rest_days_home", "rest_days_away", "rest_delta_days"):
        assert fractional[key] == integer[key]
    assert fractional["rest_days_home"] == 1 and fractional["rest_delta_days"] == 1
    # Soccer form dicts carry their own blend semantics (no rest_elo key):
    # they must not stamp US form status or US blend/rest_elo values.
    soccer = _stamp(
        selection,
        form_evidence={"blend_weight": 0.3, "home": {}, "away": {}},
        context={"history_finished_games": 9, "home": {"rest_days": 2.0}, "away": {"rest_days": 2.0}},
    )
    assert soccer["form_status"] == "partial_history"
    assert soccer["rest_elo"] is None and soccer["blend_weight"] is None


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
    assert record["ticket"]["form_status"] == "ok"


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
        _legacy_row("legacy", 0.70, 2.0, {}),  # older stamp: no adjustment/rest fields
    ]
    plain = derive_tickets(rows)
    shadow_log: list[dict] = []
    shadowed = derive_tickets(rows, shadow_log)
    assert shadowed == plain and len(plain) == 1
    assert [entry["fixture_id"] for entry in shadow_log] == ["deep", "legacy"]
    deep = shadow_log[0]["flags"]
    assert deep["haircut_deep"] is True and deep["haircut_positive"] is False
    assert deep["rest_disadvantage"] is True and deep["rest_advantage"] is False
    # Older stamps: flags are None (not recorded), never False.
    assert all(value is None for value in shadow_log[1]["flags"].values())
    # Direct helper: away-backed rest advantage mirrors the sign.
    flags = compute_shadow_flags({"adjustment_pp": 6.0, "rest_days_home": 1.0, "rest_days_away": 3.0}, backed_home=False)
    assert flags.haircut_positive is True and flags.rest_advantage is True and flags.rest_disadvantage is False
    # Booleans/garbage are not numeric evidence.
    flags = compute_shadow_flags({"adjustment_pp": True, "rest_days_home": "x", "rest_days_away": 3.0}, backed_home=True)
    assert flags.haircut_deep is None and flags.rest_advantage is None


def test_capture_is_once_only_and_never_rotates_price():
    import copy

    kickoff = datetime(2026, 12, 30, 15, tzinfo=UTC)
    unpriced = Fixture("espn:nba", "f1", "Strong", "Weak", date(2026, 12, 30), kickoff, "scheduled", None, odds=None)
    selection = SimpleNamespace(market="winner", selection="home", probability=0.70, raw_probability=0.758, calibration={"adjustment_pp": -5.8})
    stamp = runner._ticket_stamp(unpriced, selection, "nba", MOMENT, _Calibration(), False)
    record = {
        "league": "espn:nba", "fixture_id": "f1", "sport": "nba", "market": "winner",
        "selection": "home", "probability": 0.70, "result": "pending",
        "kickoff_utc": "2026-12-30T15:00:00Z", "freeze_deadline_utc": "2026-12-30T14:00:00Z",
        "ticket": stamp,
    }
    before = copy.deepcopy(stamp)
    priced = _fixture(kickoff=kickoff)
    assert runner._capture_missing_price(record, priced, datetime(2026, 12, 30, 13, 0, tzinfo=UTC), None, "fixture", {}) is True
    # Everything except the price-capture keys is freeze evidence: unchanged.
    frozen_before = {k: v for k, v in before.items() if k not in runner._PRICE_CAPTURE_KEYS}
    frozen_after = {k: v for k, v in record["ticket"].items() if k not in runner._PRICE_CAPTURE_KEYS}
    assert frozen_after == frozen_before
    # A second scan with a different price must not rotate the first capture.
    repriced = _fixture(kickoff=kickoff, odds={"book": "DraftKings", "home": 1.5, "away": 2.5})
    assert runner._capture_missing_price(record, repriced, datetime(2026, 12, 30, 13, 30, tzinfo=UTC), None, "fixture", {}) is False
    assert record["ticket"]["decimal"] == pytest.approx(2.0)


def test_derivation_keys_off_stamp_fields_not_rule_label():
    from factory321.automation.presentation import derive_tickets

    ev_row = _legacy_row("ev-regime", 0.60, 2.0, {"rule": "ticket-legacy"})
    hitrate_row = _legacy_row("hitrate-regime", 0.60, 2.0, {
        "rule": "ticket-legacy", "min_ev": None, "min_probability": 0.65,
        "cover_multiple": 2.5, "ev": -0.4, "qualifies": False,
    })
    tickets = derive_tickets([ev_row, hitrate_row])
    assert [leg["fixture_id"] for leg in tickets[0]["legs"]] == ["ev-regime"]
    # Identical stamp fields under a different label derive identically.
    relabelled = _legacy_row("ev-regime", 0.60, 2.0, {"rule": "ticket-hitrate"})
    assert derive_tickets([relabelled])[0]["legs"] == tickets[0]["legs"]


def test_backed_home_classification_fails_safe_on_unknown_codes():
    from factory321.automation.presentation import _backed_home

    expected = {
        "home": True, "1": True, "1X": True,
        "away": False, "2": False, "X2": False,
        "X": None, "12": None, "Over 2.5": None, "Under 2.5": None,
        "Yes": None, "No": None, "1 & Over 2.5": None, "something-new": None,
    }
    for code, want in expected.items():
        assert _backed_home({"selection": code}) is want, code


def test_load_state_counts_prior_model_exclusions(tmp_path):
    import json as _json

    record = {
        "league": "espn:999", "fixture_id": "s1", "home": "Alpha", "away": "Beta",
        "kickoff_utc": "2026-12-27T15:00:00+00:00", "market": "1x2", "selection": "1",
        "probability": 0.6, "baseline": 0.5, "result": "win", "model_version": "soccer-dynamic",
    }
    path = tmp_path / "ledger.json"
    path.write_text(_json.dumps({"schema_version": runner.STATE_VERSION, "fixtures": {"espn:999:s1": record}}))
    loaded = runner.load_state(path)
    assert loaded["fixtures"] == {}
    assert loaded["_dropped_records"] == ["espn:999:s1"]
    assert loaded["_dropped_prior_records"] == ["espn:999:s1"]

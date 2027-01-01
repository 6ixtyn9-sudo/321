"""Phase 0 lifecycle panel: canonical tiers, devigged basis, statistic, stamping.

Render-only guarantee under test: the panel stamps ``implied_devig``
and renders evidence, but ticket derivation must ignore every
lifecycle field (byte-identical tickets with and without them).
"""

import copy
import math
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from factory321.automation import lifecycle, runner
from factory321.automation.presentation import derive_tickets

NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)


# --- canonical tier resolution -------------------------------------------

def test_tier_of_stamped_anchor_flag():
    assert lifecycle.tier_of({"anchor": True}) == "anchor"
    assert lifecycle.tier_of({"anchor": False}) == "filler"


def test_tier_of_legacy_hitrate_qualifier_is_anchor():
    stamp = {"qualifies": True, "min_probability": 0.65}
    assert lifecycle.tier_of(stamp) == "anchor"


def test_tier_of_legacy_ev_rule_leg_never_anchor():
    stamp = {"qualifies": True, "min_ev": 0.05}
    assert lifecycle.tier_of(stamp) == "filler"


def test_tier_of_legacy_non_qualifier_is_filler():
    stamp = {"qualifies": False, "min_probability": 0.65}
    assert lifecycle.tier_of(stamp) == "filler"


def test_ticket_anchor_delegates_to_canonical_tier():
    from factory321.automation.presentation import _ticket_anchor

    assert _ticket_anchor({"anchor": True}) is True
    assert _ticket_anchor({"anchor": False}) is False
    assert _ticket_anchor({"qualifies": True, "min_probability": 0.65}) is True
    assert _ticket_anchor({"qualifies": True, "min_ev": 0.05}) is False


# --- devigged implied basis ----------------------------------------------

def test_devigged_derived_leg_is_margin_free():
    value = lifecycle.devigged_implied(
        market="double_chance", selection="1X", decimal=1.25, derived=True, moneyline=None)
    assert value == pytest.approx(0.8)


def test_devigged_winner_two_way():
    value = lifecycle.devigged_implied(
        market="winner", selection="home", decimal=1.5, derived=False,
        moneyline={"home": 1.5, "away": 3.0})
    assert value == pytest.approx(2 / 3)


def test_devigged_1x2_full_market():
    value = lifecycle.devigged_implied(
        market="1x2", selection="X", decimal=3.0, derived=False,
        moneyline={"home": 2.0, "draw": 3.0, "away": 4.0})
    assert value == pytest.approx((1 / 3) / (1 / 2 + 1 / 3 + 1 / 4))


def test_devigged_1x2_missing_draw_refuses():
    value = lifecycle.devigged_implied(
        market="1x2", selection="1", decimal=2.0, derived=False,
        moneyline={"home": 2.0, "away": 4.0})
    assert value is None


def test_devigged_winner_missing_counterpart_refuses():
    value = lifecycle.devigged_implied(
        market="winner", selection="away", decimal=3.0, derived=False,
        moneyline={"away": 3.0})
    assert value is None


def test_devigged_invalid_decimal_refuses():
    assert lifecycle.devigged_implied(
        market="winner", selection="home", decimal=None, derived=False,
        moneyline={"home": 2.0, "away": 2.0}) is None
    assert lifecycle.devigged_implied(
        market="double_chance", selection="1X", decimal=1.0, derived=True,
        moneyline=None) is None


def test_stamped_implied_devig_resolution():
    stamped = {"implied_devig": 0.55, "derived": False, "decimal": 2.0}
    assert lifecycle.stamped_implied_devig(stamped) == pytest.approx(0.55)
    derived_legacy = {"derived": True, "decimal": 1.25}
    assert lifecycle.stamped_implied_devig(derived_legacy) == pytest.approx(0.8)
    direct_legacy = {"derived": False, "decimal": 1.25}
    assert lifecycle.stamped_implied_devig(direct_legacy) is None


# --- sunset statistic ------------------------------------------------------

def _legs(n, wins, implied, days_ago=1):
    return [{"hit": i < wins, "implied": implied,
             "when": (NOW - timedelta(days=days_ago)).isoformat()} for i in range(n)]


def test_statistic_below_n_min_never_fires():
    stat = lifecycle.sunset_statistic("filler", _legs(59, 0, 0.8), NOW)
    assert stat.n_eff < lifecycle.SUNSET_N_MIN
    assert not stat.would_sunset


def test_statistic_fires_on_degraded_tier_at_n_min():
    stat = lifecycle.sunset_statistic("filler", _legs(80, 0, 0.8), NOW)
    assert stat.n_eff >= lifecycle.SUNSET_N_MIN
    assert stat.would_sunset


def test_statistic_clean_tier_does_not_fire():
    stat = lifecycle.sunset_statistic("anchor", _legs(80, 64, 0.8), NOW)
    assert stat.dev == pytest.approx(0.0, abs=1e-9)
    assert not stat.would_sunset


def test_statistic_zero_variance_guard():
    legs = [{"hit": True, "implied": 0.5, "when": NOW.isoformat()} for _ in range(5)]
    stat = lifecycle.sunset_statistic("anchor", legs, NOW)
    assert stat.se == 0.0
    assert math.isinf(stat.z) and stat.z > 0


# --- panel population ------------------------------------------------------

def _record(fixture_id, stamp, result="win", market="double_chance", selection="1X"):
    return {"fixture_id": fixture_id, "market": market, "selection": selection,
            "league": "espn:1", "sport": "soccer", "probability": 0.8, "baseline": 0.5,
            "result": result, "kickoff_utc": "2026-12-31T20:00:00+00:00",
            "settled_at": "2026-12-31T22:00:00+00:00", "ticket": stamp}


def _stamp(**overrides):
    stamp = {"rule": "ticket-hitrate-cover", "priced": True, "decimal": 1.25,
             "derived": True, "qualifies": True, "anchor": True,
             "min_probability": 0.65, "filler_min_probability": 0.55,
             "min_anchors": 3, "cover_multiple": 2.5}
    stamp.update(overrides)
    return stamp


def test_panel_population_exclusions_and_pending():
    records = [
        _record("a1", _stamp()),                                            # testable anchor
        _record("f1", _stamp(anchor=False, derived=False, decimal=2.0,
                             rule="ticket-standard", min_probability=None)),  # legacy direct: excluded
        _record("u1", _stamp(qualifies=False)),                             # unqualified: ignored
        _record("p1", _stamp(rule="ticket-hitrate-cover"), result="pending"),  # pending
    ]
    panel = lifecycle.tier_panel(records, now=NOW, active_rule="ticket-hitrate-cover")
    assert panel["testable"] == 1
    assert panel["excluded"] == 1
    assert panel["pending_by_rule"] == {"ticket-hitrate-cover": 1}
    lines = "\n".join(panel["lines"])
    assert "ticket-hitrate-cover · anchor: n=1" in lines
    assert "awaiting settlement · ticket-hitrate-cover: 1 qualified priced legs" in lines
    assert "nothing here acts — Phase 0 renders only" in lines


def test_panel_issued_legs_render_alongside_not_pooled():
    records = [_record("a1", _stamp()), _record("a2", _stamp())]
    panel = lifecycle.tier_panel(records, now=NOW, active_rule="ticket-hitrate-cover",
                                 issued_leg_ids={"a1"})
    assert panel["testable"] == 2
    assert panel["issued"]["anchor"].n == 1
    assert "issued legs (on derived tickets" in "\n".join(panel["lines"])


def test_panel_active_rule_feasibility_framing_and_quiet_pool_guard():
    records = [_record("a1", _stamp())]
    panel = lifecycle.tier_panel(
        records, now=NOW, active_rule="ticket-hitrate-cover",
        issuance_by_rule={"ticket-hitrate-cover": 3, "ticket-hitrate": 2},
        priced_stamps_14d_by_rule={"ticket-hitrate-cover": 2})
    lines = "\n".join(panel["lines"])
    assert "feasibility advisory · ticket-hitrate-cover (active rule): 3 ticket(s)" in lines
    assert "pool quiet (<10 priced stamps/14d) — feasibility governor muted" in lines
    assert "issuance reference · ticket-hitrate (inactive rule): 2 ticket(s)" in lines


# --- freeze/capture stamping ------------------------------------------------

def test_freeze_stamp_carries_implied_devig():
    fixture = SimpleNamespace(odds={"home": 2.0, "away": 2.0, "book": "DraftKings"})
    selection = SimpleNamespace(market="winner", selection="home", probability=0.7,
                                raw_probability=0.7)
    stamp = runner._ticket_stamp(fixture, selection, "nba", NOW, None, False)
    assert stamp["implied_devig"] == pytest.approx(0.5)
    assert stamp["decimal"] == 2.0 and stamp["priced"] is True


def test_freeze_stamp_implied_devig_none_without_counterpart():
    fixture = SimpleNamespace(odds={"home": 2.0, "book": "DraftKings"})
    selection = SimpleNamespace(market="winner", selection="home", probability=0.7,
                                raw_probability=0.7)
    stamp = runner._ticket_stamp(fixture, selection, "nba", NOW, None, False)
    assert stamp["priced"] is True
    assert stamp["implied_devig"] is None


def test_capture_whitelist_includes_implied_devig():
    assert "implied_devig" in runner._PRICE_CAPTURE_KEYS


# --- derivation never reads lifecycle fields --------------------------------

def _cover_row(fixture_id, league, decimal, probability, *, anchor):
    return {"league": league, "fixture_id": fixture_id, "sport": "soccer",
            "market": "double_chance", "selection": "1X", "home": "Alpha",
            "away": "Beta", "probability": probability, "baseline": 0.5,
            "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00",
            "ticket": {"rule": "ticket-hitrate-cover", "priced": True,
                       "book": "DraftKings", "decimal": decimal, "ev": 0.1,
                       "ece_pp": 2.0, "calibration_active": True, "eligible": True,
                       "qualifies": True, "min_probability": 0.65,
                       "filler_min_probability": 0.55, "min_anchors": 3,
                       "anchor": anchor, "cover_multiple": 2.5, "max_legs": 4,
                       "max_per_league": 2, "max_tickets": 4, "suspended": False}}


def test_derivation_ignores_implied_devig_field():
    rows = [
        _cover_row("a1", "espn:1", 1.25, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.25, 0.78, anchor=True),
        _cover_row("a3", "espn:3", 1.25, 0.75, anchor=True),
        _cover_row("f1", "espn:4", 1.60, 0.60, anchor=False),
    ]
    with_field = copy.deepcopy(rows)
    for row in with_field:
        row["ticket"]["implied_devig"] = 0.123456
    assert derive_tickets(rows) == derive_tickets(with_field)


def test_metrics_carries_tier_panel_lines():
    state = {"fixtures": {"a1": _record("a1", _stamp())}}
    metrics = runner._metrics(state)
    assert metrics["tier_panel_lines"]
    assert metrics["tier_panel_lines"][0].startswith("TIER PANEL")

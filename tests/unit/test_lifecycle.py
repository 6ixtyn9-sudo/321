"""Rule-lifecycle tier panel (Phase 0, render-only) — unit coverage.

Red-team anchors for the evidence definitions the auto-sunset engine
will eventually run on (design doc: 321-auto-sunset-sunrise-design).
The panel must stay a renderer: nothing here issues, gates, suspends or
rewrites stamps, and derivation must not read any of it.

The three invariants under test:

- tier resolution matches derivation's ``_ticket_anchor`` semantics
  across stamp eras (frozen flag, legacy hit-rate, EV-rule);
- the devigged-implied basis is consistent: derived legs are
  margin-free by construction, direct legs are normalised against every
  side of their market, and undevigable legs are excluded from the test
  population rather than pooled into it with a vig bias;
- the sunset statistic is the pre-registered margin-2pp / n_min-60 /
  DEFF-1.5 / 90-day-half-life test, and identical stamps with and
  without lifecycle fields derive identical tickets.
"""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from factory321.automation import lifecycle, runner
from factory321.automation.presentation import derive_tickets
from factory321.automation.source import Fixture

KICKOFF = datetime(2026, 12, 30, 15, tzinfo=UTC)


# ---------------------------------------------------------------------------
# Unit: tier resolution across stamp eras
# ---------------------------------------------------------------------------


def test_tier_of_cover_flag_wins():
    assert lifecycle.tier_of({"anchor": True}) is True
    assert lifecycle.tier_of({"anchor": False, "qualifies": True, "min_probability": 0.65}) is False


def test_tier_of_legacy_hitrate_legs_are_anchors():
    # Pre-cover stamps carry no anchor field; a qualified hit-rate leg
    # cleared the probability gate, so it counts as an anchor.
    assert lifecycle.tier_of({"qualifies": True, "min_probability": 0.65}) is True
    assert lifecycle.tier_of({"qualifies": False, "min_probability": 0.65}) is False


def test_tier_of_ev_rule_legs_never_anchor():
    assert lifecycle.tier_of({"qualifies": True, "min_ev": 0.05}) is False
    assert lifecycle.tier_of(None) is False


def test_tier_of_matches_presentation_anchor():
    from factory321.automation.presentation import _ticket_anchor

    stamps = [
        {"anchor": True},
        {"anchor": False},
        {"qualifies": True, "min_probability": 0.65},
        {"qualifies": False, "min_probability": 0.65},
        {"qualifies": True, "min_ev": 0.05},
        {},
        None,
    ]
    for stamp in stamps:
        assert lifecycle.tier_of(stamp) == _ticket_anchor(stamp)


# ---------------------------------------------------------------------------
# Unit: devigged implied basis
# ---------------------------------------------------------------------------


def test_devigged_implied_derived_is_margin_free():
    odds = {"decimal": 2.4, "derived": True, "moneyline": {"home": 2.0, "draw": 3.2, "away": 3.4}}
    assert lifecycle.devigged_implied(odds) == pytest.approx(1 / 2.4, abs=1e-6)


def test_devigged_implied_two_sided_winner():
    # home 2.0 vs away 1.8: book sum 1.0556, devigged home = 0.5/1.0556.
    odds = {
        "decimal": 2.0,
        "derived": False,
        "selection": "home",
        "moneyline": {"home": 2.0, "away": 1.8},
    }
    assert lifecycle.devigged_implied(odds) == pytest.approx(0.5 / (0.5 + 1 / 1.8), abs=1e-6)


def test_devigged_implied_three_way_1x2_needs_all_sides():
    odds = {
        "decimal": 2.5,
        "derived": False,
        "selection": "1",
        "moneyline": {"home": 2.5, "draw": 3.2, "away": 2.8},
    }
    book_sum = 1 / 2.5 + 1 / 3.2 + 1 / 2.8
    assert lifecycle.devigged_implied(odds) == pytest.approx((1 / 2.5) / book_sum, abs=1e-6)
    # A 1x2 leg priced with the draw side missing must refuse, not
    # two-way-normalise a three-way market.
    partial = {
        "decimal": 2.5,
        "derived": False,
        "selection": "1",
        "moneyline": {"home": 2.5, "away": 2.8},
    }
    assert lifecycle.devigged_implied(partial) is None


def test_devigged_implied_refuses_bad_data():
    assert lifecycle.devigged_implied(None) is None
    assert lifecycle.devigged_implied({}) is None
    assert (
        lifecycle.devigged_implied(
            {
                "decimal": 1.0,
                "derived": False,
                "selection": "home",
                "moneyline": {"home": 1.0, "away": 2.0},
            }
        )
        is None
    )
    # Unknown market / missing label: fail closed.
    assert (
        lifecycle.devigged_implied(
            {"decimal": 2.0, "derived": False, "moneyline": {"home": 2.0, "away": 1.8}}
        )
        is None
    )
    # Book sum at or below 1.0 (mid-priced or arbitrage data): refuse.
    assert (
        lifecycle.devigged_implied(
            {
                "decimal": 2.0,
                "derived": False,
                "selection": "home",
                "moneyline": {"home": 2.0, "away": 2.2},
            }
        )
        is None
    )
    # No counterpart captured: not devigable.
    assert (
        lifecycle.devigged_implied(
            {"decimal": 2.0, "derived": False, "selection": "home", "moneyline": {"home": 2.0}}
        )
        is None
    )


# ---------------------------------------------------------------------------
# Unit: the pre-registered sunset statistic (render-only)
# ---------------------------------------------------------------------------


def test_sunset_statistic_empty_and_degenerate():
    empty = lifecycle.sunset_statistic([])
    assert empty["n_raw"] == 0 and empty["would_fire"] is False
    degenerate = lifecycle.sunset_statistic([(0.0, 0.0), (0.0, 0.0)])
    assert degenerate["se"] is None and degenerate["would_fire"] is False


def test_sunset_statistic_below_n_min_never_fires():
    # Ten legs far below implied: real evidence of a broken tier, but the
    # pre-registered n_min holds the engine back — no action below 60.
    devs = [(float(i % 6), -0.30 if i % 2 else -0.25) for i in range(10)]
    stat = lifecycle.sunset_statistic(devs)
    assert stat["n_eff"] < 60 and stat["would_fire"] is False
    assert "below n_min" in stat["reason"]


def test_sunset_statistic_fires_on_broken_tier_at_n_min():
    devs = [(float(i % 14), -0.10) for i in range(70)]
    stat = lifecycle.sunset_statistic(devs)
    assert stat["n_eff"] >= 60
    assert stat["z"] < lifecycle.SUNSET_Z_CRIT
    assert stat["would_fire"] is True


def test_sunset_statistic_null_does_not_fire():
    devs = [(float(i % 14), 0.05) for i in range(70)]
    stat = lifecycle.sunset_statistic(devs)
    assert stat["would_fire"] is False
    # Even a small negative wobble inside the margin must not fire.
    devs = [(float(i % 14), -0.01) for i in range(70)]
    assert lifecycle.sunset_statistic(devs)["would_fire"] is False


def test_sunset_statistic_decay_reduces_effective_n():
    mixed = [(float(i % 4), -0.10) for i in range(70)] + [(180.0, -0.10) for _ in range(70)]
    fresh = [(float(i % 4), -0.10) for i in range(140)]
    assert lifecycle.sunset_statistic(mixed)["n_eff"] < lifecycle.sunset_statistic(fresh)["n_eff"]


# ---------------------------------------------------------------------------
# Unit: tier panel population, basis and attribution
# ---------------------------------------------------------------------------


def _record(
    fixture_id,
    rule,
    tier_flag,
    *,
    derived=False,
    decimal=2.0,
    implied_devig=None,
    result="win",
    kickoff="2026-12-30T15:00:00Z",
    qualifies=True,
    min_probability=0.65,
):
    stamp = {
        "rule": rule,
        "priced": True,
        "decimal": decimal,
        "derived": derived,
        "ev": 0.2,
        "eligible": True,
        "qualifies": qualifies,
    }
    if min_probability is not None:
        stamp["min_probability"] = min_probability
    if tier_flag is not None:
        stamp["anchor"] = tier_flag
    if implied_devig is not None:
        stamp["implied_devig"] = implied_devig
    return {
        "fixture_id": fixture_id,
        "sport": "soccer",
        "league": "espn:3914",
        "market": "double_chance",
        "selection": "1X",
        "result": result,
        "kickoff_utc": kickoff,
        "ticket": stamp,
    }


def test_tier_panel_excludes_undevigable_direct_legs():
    records = [
        _record(
            "a", "ticket-hitrate-cover", True, derived=True, decimal=1.5, result="win"
        ),  # dev implied 0.667
        _record(
            "b", "ticket-hitrate-cover", False, implied_devig=0.45, decimal=2.2, result="loss"
        ),  # filler, devigged
        _record(
            "c", "ticket-standard", None, min_probability=None, decimal=1.9, result="win"
        ),  # legacy direct: vig-in, excluded
    ]
    panel = lifecycle.tier_panel(records, issued_tickets=[], now=datetime(2026, 12, 31, tzinfo=UTC))
    rules = {cell["rule"] for cell in panel["cells"]}
    assert "ticket-standard" not in rules  # its only leg is undevigable
    assert panel["basis"]["direct_vig_excluded"] == 1
    assert panel["basis"]["devigged"] == 2
    anchor_cell = next(
        cell
        for cell in panel["cells"]
        if cell["tier"] == "anchor" and cell["rule"] == "ticket-hitrate-cover"
    )
    assert anchor_cell["n"] == 1 and anchor_cell["statistic"]["would_fire"] is False


def test_tier_panel_cells_and_pooled_rows():
    records = [
        _record(f"a{i}", "ticket-hitrate-cover", True, derived=True, decimal=1.4, result="win")
        for i in range(3)
    ] + [
        _record(
            f"b{i}", "ticket-hitrate-cover", False, implied_devig=0.5, decimal=2.0, result="loss"
        )
        for i in range(2)
    ]
    panel = lifecycle.tier_panel(records, issued_tickets=[], now=None)
    cells = {(cell["rule"], cell["tier"]): cell for cell in panel["cells"]}
    assert cells[("ticket-hitrate-cover", "anchor")]["n"] == 3
    assert cells[("ticket-hitrate-cover", "filler")]["n"] == 2
    pooled_anchor = cells[("all rules", "anchor")]
    assert pooled_anchor["n"] == 3
    # Every cell is advisory-only: nothing fires on 5 legs.
    assert all(cell["statistic"]["would_fire"] is False for cell in panel["cells"])


def test_tier_panel_issued_attribution_never_pools_into_population():
    records = [
        _record(f"a{i}", "ticket-hitrate-cover", True, derived=True, decimal=1.4, result="win")
        for i in range(3)
    ]
    issued = [
        {"date": "2026-12-30", "rule": "ticket-hitrate-cover", "fixture_ids": ["a0", "a1", "a2"]}
    ]
    panel = lifecycle.tier_panel(records, issued_tickets=issued, now=None)
    assert panel["issued_legs"][0]["tier"] == "anchor" and panel["issued_legs"][0]["n"] == 3
    # Population counts stay rule-pool-based (3), not replaced by issued legs.
    assert panel["basis"]["devigged"] == 3


def test_tier_panel_trailing_issuance_counts():
    records = [_record("a", "ticket-hitrate-cover", True, derived=True)]
    issued = [
        {"date": "2026-12-25", "rule": "ticket-hitrate-cover", "fixture_ids": ["a"]},
        {
            "date": "2026-12-12",
            "rule": "ticket-hitrate-cover",
            "fixture_ids": ["a"],
        },  # 19 days old: outside window
        {
            "date": "2026-12-12",
            "rule": "ticket-standard",
            "fixture_ids": ["z"],
        },  # outside window -> 0
    ]
    panel = lifecycle.tier_panel(
        records, issued_tickets=issued, now=datetime(2026, 12, 31, tzinfo=UTC)
    )
    trailing = {row["rule"]: row["tickets_14d"] for row in panel["trailing_issuance_14d"]}
    assert trailing["ticket-hitrate-cover"] == 1
    assert trailing["ticket-standard"] == 0


def test_tier_panel_empty_ledger_is_fail_closed():
    panel = lifecycle.tier_panel([], issued_tickets=[], now=None)
    assert panel["cells"] == [] and panel["basis"]["devigged"] == 0
    lines = lifecycle.render_tier_panel(panel)
    assert any("fail-closed" in line for line in lines)


def test_render_tier_panel_renders_every_section():
    records = [
        _record("a", "ticket-hitrate-cover", True, derived=True, result="win"),
        _record("b", "ticket-hitrate-cover", False, implied_devig=0.5, result="loss"),
    ]
    panel = lifecycle.tier_panel(
        records,
        issued_tickets=[
            {"date": "2026-12-30", "rule": "ticket-hitrate-cover", "fixture_ids": ["a", "b"]}
        ],
        now=None,
        active_rule="ticket-hitrate-cover",
    )
    lines = lifecycle.render_tier_panel(panel)
    text = "\n".join(lines)
    assert "TIER PANEL" in text and "RENDER-ONLY" in text
    assert "implied(devig)" in text and "basis:" in text
    assert "issued legs" in text and "feasibility advisory" in text
    assert lifecycle.render_tier_panel(None) == []


def test_render_tier_panel_active_rule_framing_and_pending():
    records = [_record("a", "ticket-hitrate-cover", True, derived=True, result="pending")]
    issued = [
        {"date": "2026-12-30", "rule": "ticket-hitrate-cover", "fixture_ids": []},
        {"date": "2026-12-30", "rule": "ticket-legacy", "fixture_ids": []},
    ]
    panel = lifecycle.tier_panel(
        records, issued_tickets=issued, now=None, active_rule="ticket-hitrate-cover"
    )
    text = "\n".join(lifecycle.render_tier_panel(panel))
    assert "feasibility advisory · ticket-hitrate-cover (active rule)" in text
    assert "issuance reference · ticket-legacy (inactive rule)" in text
    # Pending qualified priced legs render explicitly instead of vanishing.
    assert "awaiting settlement · ticket-hitrate-cover: 1 qualified priced legs" in text


def test_issued_ticket_evidence_attributes_governing_rule_by_freeze_day():
    # A pool whose legs froze across a rule boundary is attributed to the
    # rule active at the LAST freeze (the final derivation pass), not the
    # kickoff date's rule. Kickoff 2026-12-31 (cover era) but freezes on
    # 2026-12-29/30 (standard→hit-rate boundary): governing rule must be
    # ticket-hitrate.
    rows = []
    for i, (issued_at, decimal, probability) in enumerate(
        [
            ("2026-12-29T20:00:00Z", 1.5, 0.75),
            ("2026-12-30T06:00:00Z", 1.6, 0.72),
            ("2026-12-30T06:00:00Z", 2.4, 0.60),
            ("2026-12-30T06:00:00Z", 1.8, 0.70),
        ]
    ):
        rows.append(
            {
                "fixture_id": f"g{i}",
                "sport": "soccer",
                "league": f"espn:41{i}",
                "league_name": "L",
                "home": f"H{i}",
                "away": f"A{i}",
                "selection": "1X",
                "market": "double_chance",
                "kickoff_utc": "2026-12-31T15:00:00Z",
                "issued_at": issued_at,
                "probability": probability,
                "result": "win",
                "ticket": {
                    "rule": "ticket-hitrate-cover",
                    "priced": True,
                    "decimal": decimal,
                    "derived": True,
                    "ev": probability * decimal - 1,
                    "eligible": True,
                    "qualifies": probability >= 0.55,
                    "min_probability": 0.65,
                    "filler_min_probability": 0.55,
                    "min_anchors": 3,
                    "anchor": probability >= 0.65,
                    "gate_source": "calibrated",
                    "cover_multiple": 2.5,
                    "max_legs": 4,
                    "max_per_league": 2,
                    "max_tickets": 4,
                },
            }
        )
    evidence = runner._issued_ticket_evidence(rows)
    assert evidence, "expected at least one derived ticket on this pool"
    assert all(entry["rule"] == "ticket-hitrate" for entry in evidence)
    assert all(entry["date"] == "2026-12-31" for entry in evidence)


# ---------------------------------------------------------------------------
# Unit: stamping (freeze and late capture) — evidence-only fields
# ---------------------------------------------------------------------------


def _fixture(odds=None, kickoff=KICKOFF, league="espn:nba"):
    return Fixture(
        league, "f1", "Strong", "Weak", kickoff.date(), kickoff, "scheduled", None, odds=odds
    )


def test_ticket_stamp_records_implied_devig():
    now = datetime(2026, 12, 30, 6, tzinfo=UTC)
    fixture = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 1.8})
    stamp = runner._ticket_stamp(
        fixture,
        SimpleNamespace(market="winner", selection="home", probability=0.7),
        "nba",
        now,
        None,
        False,
    )
    assert stamp["priced"] is True
    assert stamp["implied_devig"] == pytest.approx(0.5 / (0.5 + 1 / 1.8), abs=1e-6)
    # Unpriced stamps still record the field as None (schema stability).
    bare = runner._ticket_stamp(
        _fixture(),
        SimpleNamespace(market="winner", selection="home", probability=0.7),
        "nba",
        now,
        None,
        False,
    )
    assert bare["priced"] is False and bare["implied_devig"] is None


def test_capture_missing_price_stamps_implied_devig():
    now = datetime(2026, 12, 30, 13, 0, tzinfo=UTC)
    record = {
        "league": "espn:nba",
        "fixture_id": "f1",
        "sport": "nba",
        "market": "winner",
        "selection": "home",
        "probability": 0.7,
        "result": "pending",
        "kickoff_utc": "2026-12-30T15:00:00Z",
        "freeze_deadline_utc": "2026-12-30T14:00:00Z",
        "issued_at": "2026-12-30T06:00:00Z",
        "ticket": {
            "rule": "ticket-standard",
            "min_ev": 0.05,
            "max_legs": 4,
            "max_per_league": 2,
            "max_tickets": 4,
            "priced": False,
            "book": None,
            "decimal": None,
            "derived": False,
            "ev": None,
            "ece_pp": 2.0,
            "calibration_active": True,
            "eligible": False,
            "qualifies": False,
            "suspended": False,
        },
    }
    priced_fixture = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 1.8})
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is True
    assert record["ticket"]["implied_devig"] == pytest.approx(0.5 / (0.5 + 1 / 1.8), abs=1e-6)


# ---------------------------------------------------------------------------
# Unit: derivation is untouched by lifecycle fields
# ---------------------------------------------------------------------------


def test_derivation_ignores_lifecycle_fields():
    rows = []
    for i, (decimal, probability, result) in enumerate(
        [(1.5, 0.75, "win"), (1.6, 0.72, "win"), (2.4, 0.60, "pending"), (1.8, 0.70, "loss")]
    ):
        rows.append(
            {
                "fixture_id": f"x{i}",
                "sport": "soccer",
                "league": f"espn:39{i}",
                "league_name": "L",
                "home": f"H{i}",
                "away": f"A{i}",
                "selection": "1X",
                "market": "double_chance",
                "kickoff_utc": "2026-12-30T15:00:00Z",
                "probability": probability,
                "result": result,
                "ticket": {
                    "rule": "ticket-hitrate-cover",
                    "priced": True,
                    "decimal": decimal,
                    "derived": True,
                    "ev": probability * decimal - 1,
                    "eligible": True,
                    "qualifies": probability >= 0.55,
                    "min_probability": 0.65,
                    "filler_min_probability": 0.55,
                    "min_anchors": 3,
                    "anchor": probability >= 0.65,
                    "gate_source": "calibrated",
                    "cover_multiple": 2.5,
                    "max_legs": 4,
                    "max_per_league": 2,
                    "max_tickets": 4,
                    "implied_devig": round(1 / decimal, 6),
                },
            }
        )
    baseline = derive_tickets([dict(row) for row in rows])
    stripped = []
    for row in rows:
        clone = dict(row)
        clone["ticket"] = {k: v for k, v in row["ticket"].items() if k != "implied_devig"}
        stripped.append(clone)
    assert derive_tickets(stripped) == baseline

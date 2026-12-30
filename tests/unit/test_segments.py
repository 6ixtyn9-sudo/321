"""Pre-registered segment registry (PR-2026-12-30-01/-02) and the
shared backed-side classification."""

import pytest

from factory321.automation import runner, segments
from factory321.automation.presentation import _factor_lines


def settled(result="win", probability=0.62, raw_probability=0.68, selection="home", ticket=None):
    row = {
        "result": result,
        "probability": probability,
        "raw_probability": raw_probability,
        "baseline": 0.5,
        "selection": selection,
        "market": "winner",
        "league": "espn:nba",
        "sport": "nba",
    }
    if ticket is not None:
        row["ticket"] = ticket
    return row


def test_backed_side_single_source_of_truth():
    assert segments.backed_side({"selection": "home"}) == "home"
    assert segments.backed_side({"selection": "1"}) == "home"
    assert segments.backed_side({"selection": "1X"}) == "home"
    assert segments.backed_side({"selection": "away"}) == "away"
    assert segments.backed_side({"selection": "2"}) == "away"
    assert segments.backed_side({"selection": "X2"}) == "away"
    for code in ("X", "draw", "12", "over", "under", "Yes", "No", "home & Over 5.5", ""):
        assert segments.backed_side({"selection": code}) is None
    assert segments.backed_side({}) is None


def test_segment_below_min_n_suppresses_delta_but_keeps_counts():
    rows = [settled(ticket={"adjustment_pp": -6.0}) for _ in range(3)]
    spec = next(s for s in segments.SEGMENTS if s.id == "PR-2026-12-30-01/deep")
    rendered = segments.render_segment(spec, rows)
    assert rendered["n"] == 3 and rendered["wins"] == 3 and rendered["losses"] == 0
    assert rendered["hit_rate"] is None
    assert rendered["mean_probability"] is None
    assert rendered["delta_pp"] is None
    assert rendered["sigma_pp"] is None
    assert rendered["display"] == "collecting (n=3)"


def test_segment_at_display_and_review_thresholds():
    rows = [settled(result="win" if i < 18 else "loss", ticket={"adjustment_pp": -6.0}) for i in range(30)]
    spec = next(s for s in segments.SEGMENTS if s.id == "PR-2026-12-30-01/deep")
    rendered = segments.render_segment(spec, rows)
    assert rendered["hit_rate"] == pytest.approx(0.6)
    assert rendered["mean_probability"] == pytest.approx(0.62)
    assert rendered["delta_pp"] == pytest.approx(-2.0)
    assert rendered["sigma_pp"] == pytest.approx((0.62 * 0.38 / 30) ** 0.5 * 100, abs=0.05)
    assert rendered["display"] == "active"

    fifty = segments.render_segment(spec, rows + rows[:20])
    assert fifty["display"] == "reviewable"


def test_all_picks_deep_segment_uses_record_adjustment_without_stamp():
    rows = [settled(raw_probability=0.70, probability=0.60)]  # record adj -10pp, no ticket stamp
    rendered = {row["id"]: row for row in segments.segment_metrics(rows)}
    assert rendered["PR-2026-12-30-01/all-deep"]["n"] == 1
    assert rendered["PR-2026-12-30-01/deep"]["n"] == 0


def test_rest_segments_use_backed_side_delta_from_stamp():
    stamp = {"rest_days_home": 2, "rest_days_away": 5}
    home_backed = settled(selection="home", ticket=stamp)   # backed delta -3
    away_backed = settled(selection="away", ticket=stamp)   # backed delta +3
    no_side = settled(selection="over", ticket=stamp)       # no single side
    rendered = {row["id"]: row for row in segments.segment_metrics([home_backed, away_backed, no_side])}
    assert rendered["PR-2026-12-30-02/rest-disadvantage"]["n"] == 1
    assert rendered["PR-2026-12-30-02/rest-advantage"]["n"] == 1


def test_rest_stamp_coverage_counts_stamped_settled_only():
    rows = [
        settled(ticket={"rest_days_home": 3, "rest_days_away": 1}),
        settled(ticket={"rest_days_home": None, "rest_days_away": 1}),
        settled(result="pending", ticket={"rest_days_home": 3, "rest_days_away": 1}),
        settled(),
    ]
    coverage = segments.rest_stamp_coverage(rows)
    assert coverage == {"settled": 3, "with_rest_days": 1, "coverage": round(1 / 3, 4)}


def test_metrics_factors_carry_segments_display_and_coverage():
    records = {
        f"espn:nba:{i}": settled(ticket={"adjustment_pp": -6.0, "rest_days_home": 1, "rest_days_away": 4})
        for i in range(3)
    }
    factors = runner._metrics({"fixtures": records})["factors"]
    assert [row["id"] for row in factors["segments"]] == [spec.id for spec in segments.SEGMENTS]
    assert factors["rest_coverage"]["with_rest_days"] == 3
    sport_bucket = factors["sections"][0]["buckets"][0]
    assert sport_bucket["display"] == "collecting (n=3)"


def test_factor_lines_hide_deltas_below_min_n_and_render_segments():
    metrics = {"factors": {
        "sections": [{"title": "Sport", "buckets": [
            {"label": "nba", "picks": 5, "wins": 5, "losses": 0, "win_rate": 1.0, "mean_probability": 0.6, "delta_pp": 40.0},
        ]}],
        "segments": [{
            "id": "PR-2026-12-30-01/deep", "title": "deep", "n": 3, "wins": 1, "losses": 2,
            "hit_rate": None, "mean_probability": None, "delta_pp": None, "sigma_pp": None,
            "display": "collecting (n=3)",
        }],
        "rest_coverage": {"settled": 3, "with_rest_days": 2, "coverage": round(2 / 3, 4)},
    }}
    text = "\n".join(_factor_lines(metrics))
    assert "collecting — delta hidden until n≥30" in text
    assert "delta +40.0pp" not in text
    assert "PR-2026-12-30-01/deep" in text and "collecting (n=3)" in text
    assert "Rest stamp coverage: 2/3" in text

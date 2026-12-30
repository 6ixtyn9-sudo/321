"""Rest ablation harness (PR-2026-12-30-02): paired Brier arms with a
day-cluster bootstrap and the pre-registered flip rule."""

from datetime import UTC, date, datetime, time, timedelta

from factory321.automation import sports_model
from factory321.automation.source import Fixture

START = date(2026, 1, 1)


def game(day_offset, home, away, home_score=110, away_score=100, league="espn:nba"):
    day = START + timedelta(days=day_offset)
    return Fixture(league, f"{home}-{away}-{day_offset}", home, away, day, datetime.combine(day, time(19), UTC), "finished", (home_score, away_score))


def rested_b_fixtures():
    """A plays daily; B returns after long rests (cap binds), then every
    5 days against A (rest delta -4: cap2 vs cap3 differ, rest_off differs)."""
    rows = []
    for offset in range(30):                    # A vs B daily: equal rest
        rows.append(game(offset, "Alpha", "Beta"))
    for offset in range(30, 58):                # A vs C daily: B rests
        rows.append(game(offset, "Alpha", "Gamma"))
    for offset in (58, 63, 68, 73, 78):         # B (rested) hosts A
        rows.append(game(offset, "Beta", "Alpha", 112, 100))
        for fill in range(offset + 1, min(offset + 5, 79)):   # A stays busy in between
            if fill < 78 and all(row.day != START + timedelta(days=fill) for row in rows):
                rows.append(game(fill, "Alpha", "Gamma"))
    return rows


def test_rest_ablation_arms_differ_where_rest_binds():
    result = sports_model.rest_ablation(rested_b_fixtures())
    nba = result["sports"]["nba"]
    assert nba["n"] >= 30
    assert nba["arms"] == ["baseline", "rest_off", "rest_cap3"]
    assert nba["rest_off"]["mean_brier_delta"] not in (None, 0.0)
    assert nba["rest_cap3"]["mean_brier_delta"] not in (None, 0.0)
    assert nba["rest_off"]["ci95"] is not None and len(nba["rest_off"]["ci95"]) == 2
    assert result["flip_rest_row"] is False  # NHL has no coverage; rule needs both sports
    # Summed scale pinned 2026-12-30: 0.0015/selection × 2 winner selections.
    assert result["min_interesting_brier_delta"] == 0.003
    assert result["min_interesting_brier_delta_per_selection"] == 0.0015
    assert result["brier_scale"] == "summed over selections per fixture"


def test_rest_ablation_is_deterministic():
    fixtures = rested_b_fixtures()
    assert sports_model.rest_ablation(fixtures) == sports_model.rest_ablation(fixtures)


def test_rest_ablation_equal_rest_gives_zero_deltas():
    rows = [game(offset, "Alpha", "Beta") for offset in range(45)]  # both rest 1 day, every day
    result = sports_model.rest_ablation(rows)
    nba = result["sports"]["nba"]
    assert nba["n"] > 0
    assert nba["rest_off"]["mean_brier_delta"] == 0.0
    assert nba["rest_cap3"]["mean_brier_delta"] == 0.0
    assert nba["rest_off"]["ci95"] == [0.0, 0.0]


def test_rest_ablation_insufficient_coverage_without_finished_games():
    result = sports_model.rest_ablation([])
    assert result["sports"]["nba"]["n"] == 0
    assert result["sports"]["nhl"]["rest_off"]["mean_brier_delta"] is None
    assert result["flip_rest_row"] is False
    assert result["verdict"].startswith("insufficient coverage")

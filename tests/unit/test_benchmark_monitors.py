"""PR-2026-12-31-01 calibration-harm monitor, gate×calibration replay,
pinned summed-Brier scale, and BENCHMARK-section rendering."""

from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from factory321.automation import presentation, segments, sports_model
from factory321.automation.runner import run
from factory321.automation.source import Fixture

START = date(2026, 1, 1)


def game(day_offset, home, away, home_score=3, away_score=2, league="espn:nhl"):
    day = START + timedelta(days=day_offset)
    return Fixture(league, f"g{day_offset}", home, away, day, datetime.combine(day, time(19), UTC), "finished", (home_score, away_score))


def alternating(n=80):
    return [game(i, "Alpha", "Beta") if i % 2 else game(i, "Beta", "Alpha") for i in range(n)]


def test_brier_scale_is_pinned_summed():
    assert sports_model.MIN_INTERESTING_BRIER_DELTA_PER_SELECTION == 0.0015
    assert sports_model.summed_min_interesting_brier_delta(2) == 0.003
    assert round(sports_model.summed_min_interesting_brier_delta(3), 10) == 0.0045
    assert sports_model.BRIER_SCALE == "summed over selections per fixture"


def test_calibration_harm_monitor_registered():
    spec = segments.CALIBRATION_HARM_MONITOR
    assert spec.id == "PR-2026-12-31-01"
    assert spec.bar_per_selection == 0.0015
    assert spec.min_n == 300
    assert segments.BENCHMARK_MONITORS == (spec,)


def test_benchmark_emits_calibration_monitor():
    result = sports_model.benchmark(alternating())
    monitor = result["calibration_monitor"]
    assert monitor["id"] == "PR-2026-12-31-01"
    assert monitor["scope"] == "nhl:winner"
    assert monitor["n"] >= 30
    assert monitor["mean_brier_delta_calibrated_minus_raw"] is not None
    assert monitor["ci95"] is not None and len(monitor["ci95"]) == 2
    assert monitor["bar_summed"] == 0.003
    assert monitor["selections_per_fixture"] == 2
    assert monitor["review_triggered"] is False  # n < 300 minimum


def test_gate_calibration_replay_arms():
    result = sports_model.gate_calibration_replay(alternating())
    assert result["gate"] == 0.65
    assert result["brier_scale"] == "summed over selections per fixture"
    nhl = result["sports"]["nhl"]
    arms = nhl["arms"]
    assert set(arms) == {"gated_calibrated", "gated_raw", "calibrated_gated_raw_scored", "raw_gated_calibrated_scored", "full_calibrated", "full_raw"}
    assert arms["full_calibrated"]["n"] == arms["full_raw"]["n"] >= 30
    assert arms["gated_calibrated"]["n"] <= arms["full_calibrated"]["n"]
    assert arms["gated_raw"]["n"] <= arms["full_raw"]["n"]
    # Fixed-subset arms share their gating source's subset exactly.
    assert arms["calibrated_gated_raw_scored"]["n"] == arms["gated_calibrated"]["n"]
    assert arms["raw_gated_calibrated_scored"]["n"] == arms["gated_raw"]["n"]
    assert arms["calibrated_gated_raw_scored"]["hit_rate"] == arms["gated_calibrated"]["hit_rate"]
    for arm in arms.values():
        assert arm["hit_rate"] is None or 0.0 <= arm["hit_rate"] <= 1.0
        assert arm["mean_brier_summed"] is None or arm["mean_brier_summed"] >= 0.0


def fabricated_report():
    return {
        "benchmark": {
            "espn:nhl": {
                "winner": {"model_brier": 0.49112, "raw_model_brier": 0.49156, "baseline_brier": 0.50014, "n": 551},
                "calibration_monitor": {
                    "id": "PR-2026-12-31-01",
                    "scope": "nhl:winner",
                    "n": 551,
                    "mean_brier_delta_calibrated_minus_raw": -0.00044,
                    "ci95": [-0.0012, 0.0003],
                    "bar_summed": 0.003,
                    "selections_per_fixture": 2,
                    "review_triggered": False,
                },
            }
        },
        "rest_ablation": {
            "verdict": "rest row unchanged: no arm met the pre-registered flip rule",
            "sports": {"nhl": {"n": 551, "rest_off": {"mean_brier_delta": 0.000289, "ci95": [-0.00015, 0.000721]}, "rest_cap3": {"mean_brier_delta": 0.000023, "ci95": [-0.00007, 0.000121]}}},
        },
        "goalie_oracle": {
            "n": 0,
            "fixtures": 636,
            "verdict": "insufficient coverage: 0 oracle-classifiable fixtures (< 30)",
            "arms": {"oracle_capped": {"mean_brier_delta": None, "ci95": None}, "oracle_diagnostic_3pp": {"mean_brier_delta": None, "ci95": None}},
        },
        "gate_calibration_replay": {
            "gate": 0.65,
            "sports": {"nhl": {"arms": {
                "gated_calibrated": {"n": 3, "hit_rate": 0.3333, "mean_brier_summed": 0.41},
                "gated_raw": {"n": 3, "hit_rate": 0.3333, "mean_brier_summed": 0.42},
                "calibrated_gated_raw_scored": {"n": 3, "hit_rate": 0.3333, "mean_brier_summed": 0.44},
                "raw_gated_calibrated_scored": {"n": 3, "hit_rate": 0.3333, "mean_brier_summed": 0.40},
                "full_calibrated": {"n": 551, "hit_rate": 0.5, "mean_brier_summed": 0.49112},
                "full_raw": {"n": 551, "hit_rate": 0.5, "mean_brier_summed": 0.49156},
            }}},
        },
    }


def test_benchmark_extra_lines_render_all_monitors():
    lines = presentation._benchmark_extra_lines(fabricated_report())
    text = "\n".join(lines)
    assert "Rest ablation nhl" in text
    assert "Rest ablation verdict: rest row unchanged" in text
    assert "Goalie oracle" in text and "insufficient coverage" in text
    assert "Calibration monitor PR-2026-12-31-01 nhl:winner" in text
    assert "bar 0.003 (2 selections/fixture)" in text
    assert "monitoring" in text
    assert "Gate×calibration replay nhl" in text
    assert "Gate×calibration fixed-subset nhl" in text
    assert "cal-gated picks scored raw" in text


def test_monitor_bar_rendering_avoids_float_artifacts():
    # 0.0015 * 3 selections reprs as 0.0045000000000000005; the rendered
    # line must show the clean bar (spotted live on the NFL monitor,
    # whose winner market tracks 3 selections).
    report = fabricated_report()
    report["benchmark"]["espn:nhl"]["calibration_monitor"]["bar_summed"] = 0.0015 * 3
    report["benchmark"]["espn:nhl"]["calibration_monitor"]["selections_per_fixture"] = 3
    text = "\n".join(presentation._benchmark_extra_lines(report))
    assert "bar 0.0045 (3 selections/fixture)" in text
    assert "0.0045000000000000005" not in text


def test_benchmark_mode_suppresses_live_accuracy_sections(tmp_path):
    report, ok = run(
        action="benchmark",
        target=date(2026, 12, 27),
        days=1,
        leagues="all",
        mode="fixture",
        state_path=tmp_path / "ledger.json",
        output=tmp_path / "reports",
        fixture_dir=Path("tests/fixtures/automation"),
        now=datetime(2026, 12, 26, 10, tzinfo=UTC),
    )
    assert ok
    text = presentation._plain_latest(report)
    assert "LIVE ACCURACY" not in text
    assert "FACTOR CENSUS (SETTLED FROZEN PICKS)" not in text
    assert "Benchmark replay issues no picks" in text
    assert "BENCHMARK" in text
    assert "summed over selections" in text

import json
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml

from soccer_factory.automation.model import forecast, outcome, pick, prior_results
from soccer_factory.automation.runner import DEFAULT_STATE, load_state, run
from soccer_factory.automation.source import SAST, SourceError, espn_url, parse_espn, team_matches

FIXTURES = Path("tests/fixtures/automation")
ACTIVE_WORKFLOW = Path(".github/workflows/soccer-automation.yml")
WORKFLOW_HANDOFF = Path("soccer-automation.yml")
NORTH = "espn:999"
SOUTH = "espn:998"
PRE = datetime(2026, 12, 26, 10, tzinfo=UTC)
POST = datetime(2026, 12, 27, 18, tzinfo=UTC)
PICKS = "PICKS_2026-12-27.txt"


def workflow_document():
    handoff = yaml.load(WORKFLOW_HANDOFF.read_text(), Loader=yaml.BaseLoader)
    active = yaml.load(ACTIVE_WORKFLOW.read_text(), Loader=yaml.BaseLoader)
    if active != handoff:
        assert active["on"]["workflow_dispatch"]["inputs"]["settlement_policy"]["type"] == "choice"
        persist = next(step for step in active["jobs"]["soccer"]["steps"] if "git push origin" in step.get("run", ""))
        assert "data/PICKS.txt" in persist["run"]
    return handoff


def execute(tmp_path, action="predict", now=PRE, fixture_dir=FIXTURES, state_name="ledger.json", leagues="all", **kwargs):
    return run(action=action, target=date(2026, 12, 27), days=1, leagues=leagues, mode="fixture", state_path=tmp_path / state_name, output=tmp_path / "reports", fixture_dir=fixture_dir, now=now, **kwargs)


def history():
    from soccer_factory.automation.espn import _fixture
    payload = json.loads((FIXTURES / "events.json").read_text())
    return [_fixture(final) for final in parse_espn(payload, date(2026, 12, 27), espn_url(date(2026, 12, 27))) if final.league_id == "999"]


def test_global_espn_fixture_and_team_aliases():
    payload = json.loads((FIXTURES / "scoreboard-20261227.json").read_text())
    finals = parse_espn(payload, date(2026, 12, 27), espn_url(date(2026, 12, 27)))
    assert len(finals) == 1
    final = finals[0]
    assert (final.home, final.away, final.score, final.status) == ("Alpha", "Beta", (2, 0), "finished")
    assert final.league_id == "999"
    assert final.kickoff == datetime(2026, 12, 27, 15, tzinfo=UTC)
    assert team_matches("Alpha FC", final.home, final.home_aliases)
    assert team_matches("Man City", "Manchester City")


def test_espn_extra_time_without_regulation_score_is_not_final():
    payload = json.loads((FIXTURES / "scoreboard-20261227.json").read_text())
    kind = payload["events"][0]["competitions"][0]["status"]["type"]
    kind.update(name="STATUS_FULL_TIME_PENALTIES", description="Full Time after penalties")
    final = parse_espn(payload, date(2026, 12, 27), "https://example.test")[0]
    assert final.status == "unknown" and final.score is None
    payload["events"][0]["competitions"][0]["regulationScore"] = {"home": "2", "away": "0"}
    assert parse_espn(payload, date(2026, 12, 27), "https://example.test")[0].score == (2, 0)


def test_point_in_time_model_and_market_outcomes():
    rows = history()
    assert len(rows) == 44
    assert sum(row.status == "finished" for row in rows) == 42
    target = next(row for row in rows if row.fixture_id == "2001")
    assert (target.home, target.away, target.status) == ("Alpha", "Beta", "scheduled")
    assert target.kickoff == datetime(2026, 12, 27, 15, tzinfo=UTC)
    assert target.kickoff.astimezone(SAST).hour == 17
    value = forecast(target, rows, as_of_day=date(2026, 12, 26))
    assert value is not None
    assert value.league_games == 42 and value.home_venue_games == 4 and value.away_venue_games == 3
    assert abs(sum(value.probabilities["1x2"].values()) - 1) < 1e-9
    assert pick(value).market == "1x2_btts"
    assert all(row.day < date(2026, 12, 26) for row in prior_results(rows, date(2026, 12, 27), as_of_day=date(2026, 12, 26)))
    assert outcome("1x2", "1", (2, 0))
    assert outcome("double_chance", "1X", (0, 0))
    assert outcome("over25", "Over 2.5", (2, 1))
    assert not outcome("btts", "Yes", (2, 0))
    assert outcome("1x2_btts", "1 & No", (2, 0))
    assert outcome("1x2_over25", "2 & Over 2.5", (1, 2))
    with pytest.raises(ValueError):
        outcome("1x2", "invalid", (1, 0))


def test_runner_predicts_globally_and_freezes_once(tmp_path):
    report, ok = execute(tmp_path)
    assert ok and report["discovery"]["directory_leagues"] == 2
    assert {row["league"] for row in report["predictions"]} == {NORTH}
    assert len(report["predictions"]) == 2
    assert any(row["league"] == SOUTH and "insufficient" in row["reason"] for row in report["no_predictions"])
    state = load_state(tmp_path / "ledger.json")
    assert len(state["fixtures"]) == 2
    issued = state["fixtures"][f"{NORTH}:2001"]["issued_at"]
    second, ok = execute(tmp_path, now=datetime(2026, 12, 26, 11, tzinfo=UTC))
    assert ok and len(second["predictions"]) == 2
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"] == issued


def test_global_settlement_is_idempotent_and_leaves_missing_results_pending(tmp_path):
    execute(tmp_path)
    report, ok = execute(tmp_path, action="settle", now=POST)
    assert ok
    alpha = next(row for row in report["settlements"] if row["home"] == "Alpha")
    gamma = next(row for row in report["settlements"] if row["home"] == "Gamma")
    assert (alpha["result"], alpha["score"], alpha["settlement_source"]) == ("win", [2, 0], "espn")
    assert gamma["result"] == "pending"
    assert report["metrics"]["overall"]["won"] == 1
    first_settled = alpha["settled_at"]
    execute(tmp_path, action="settle", now=datetime(2026, 12, 27, 19, tzinfo=UTC))
    assert load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["settled_at"] == first_settled


def test_single_picks_file_uses_existing_ledger_and_refreshes_settlement(tmp_path):
    first, ok = execute(tmp_path)
    assert ok and first["tickets"][0]["file"] == PICKS
    path = tmp_path / "reports" / PICKS
    initial = path.read_text()
    assert "321 SPORTS PICKS" in initial and "=== 2026-12-27 ===" in initial
    assert "File date: 2026-12-27 (SAST scan date)" in initial
    assert "Decision frozen at: 2026-12-26 12:00 SAST" in initial
    assert "ID espn:999:2001" in initial and "Alpha to win + BTTS No" in initial
    assert "No bookmaker odds, staking or ROI" in initial
    assert "321 SPORTS AUTOMATION REPORT" in (tmp_path / "reports" / "latest.txt").read_text()
    (tmp_path / "reports" / "auto_tickets_2026-12-27.txt").write_text("old duplicate")
    (tmp_path / "reports" / "picks_2026-12-27.txt").write_text("old duplicate")
    execute(tmp_path, now=datetime(2026, 12, 26, 11, tzinfo=UTC))
    assert path.read_text() == initial
    assert not (tmp_path / "reports" / "auto_tickets_2026-12-27.txt").exists()
    assert not (tmp_path / "reports" / "picks_2026-12-27.txt").exists()
    frozen = load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"]
    execute(tmp_path, action="settle", now=POST)
    settled = path.read_text()
    assert "WON | score 2–0 | espn" in settled and "PENDING" in settled
    assert "Decision frozen at: 2026-12-26 12:00 SAST" in settled
    assert load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"] == frozen
    execute(tmp_path, action="settle", now=datetime(2026, 12, 27, 19, tzinfo=UTC))
    assert path.read_text() == settled
    assert "won 1" in (tmp_path / "reports" / "auto_tickets_performance.txt").read_text()


def test_no_pick_ticket_records_empty_scan_without_replacing_it_on_failure(tmp_path, monkeypatch):
    report, ok = execute(tmp_path, leagues="southland")
    assert ok and not report["predictions"]
    path = tmp_path / "reports" / PICKS
    assert "Status: NO PICKS" in path.read_text()
    state = load_state(tmp_path / "ledger.json")
    assert state["ticket_days"]["2026-12-27"]["status"] == "no_picks"
    first = state["ticket_days"]["2026-12-27"]["scanned_at"]
    execute(tmp_path, leagues="southland", now=datetime(2026, 12, 26, 11, tzinfo=UTC))
    assert load_state(tmp_path / "ledger.json")["ticket_days"]["2026-12-27"]["scanned_at"] == first
    prior_card = path.read_bytes()
    from soccer_factory.automation import runner
    def unavailable(*args, **kwargs):
        raise SourceError("ESPN unavailable for test")
    monkeypatch.setattr(runner, "discover", unavailable)
    failed, ok = run(action="auto", target=date(2026, 12, 27), days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=datetime.now(UTC), sports="soccer", workers=1)
    assert not ok and failed["errors"]
    assert path.read_bytes() == prior_card
    assert "UNAVAILABLE" in (tmp_path / "reports" / "latest.txt").read_text()
    assert load_state(tmp_path / "ledger.json")["ticket_days"]["2026-12-27"]["scanned_at"] == first


def test_benchmark_does_not_write_picks_file(tmp_path):
    report, ok = execute(tmp_path, action="benchmark")
    assert ok and report["tickets"] == []
    assert not (tmp_path / "reports" / PICKS).exists()
    assert not (tmp_path / "ledger.json").exists()
    assert "Benchmark mode does not issue picks" in (tmp_path / "reports" / "latest.txt").read_text()


def test_default_layout_places_single_picks_file_at_data_root(tmp_path):
    output = tmp_path / "data" / "automation" / "reports"
    report, ok = run(action="predict", target=date(2026, 12, 27), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "data" / "automation" / "ledger.json", output=output, fixture_dir=FIXTURES, now=PRE)
    assert ok and report["picks_file"] == PICKS
    assert (tmp_path / "data" / PICKS).exists()
    assert not (output / PICKS).exists()
    assert not list(output.glob("auto_tickets_????-??-??.txt"))


def test_dated_picks_roll_once_and_preserve_current_dates(tmp_path):
    execute(tmp_path)
    directory = tmp_path / "reports"
    original = directory / PICKS
    initial = original.read_text()
    undated = directory / "PICKS.txt"
    original.rename(undated)
    execute(tmp_path)
    assert not undated.exists() and original.read_text() == initial
    report, ok = run(action="predict", target=date(2026, 12, 28), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "ledger.json", output=directory, fixture_dir=FIXTURES, now=PRE)
    assert ok and report["picks_file"] == "PICKS_2026-12-28.txt"
    assert not original.exists() and not undated.exists()
    assert [path.name for path in directory.glob("PICKS*.txt")] == ["PICKS_2026-12-28.txt"]
    rolled = (directory / "PICKS_2026-12-28.txt").read_text()
    assert "File date: 2026-12-28 (SAST scan date)" in rolled
    assert "=== 2026-12-27 ===" in rolled and rolled.count("ID espn:999:2001") == 1


def test_empty_checkout_does_not_republish_unbacked_old_picks(tmp_path):
    execute(tmp_path)
    path = tmp_path / "reports" / PICKS
    (tmp_path / "ledger.json").unlink()
    report, ok = execute(tmp_path, leagues="southland")
    assert ok and report["tickets"][0]["status"] == "no_picks"
    assert "ID espn:999:2001" not in path.read_text()
    assert "current ESPN model" in path.read_text()
    assert (tmp_path / "ledger.json").exists()


def test_failed_scan_does_not_rewrite_current_frozen_ticket(tmp_path, monkeypatch):
    execute(tmp_path)
    path = tmp_path / "reports" / PICKS
    original = path.read_bytes()
    from soccer_factory.automation import runner
    def unavailable(*args, **kwargs):
        raise SourceError("ESPN unavailable for test")
    monkeypatch.setattr(runner, "discover", unavailable)
    monkeypatch.setattr(runner, "_espn", unavailable)
    report, ok = run(action="auto", target=date(2026, 12, 27), days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=datetime.now(UTC), sports="soccer", workers=1)
    assert not ok and report["errors"]
    assert path.read_bytes() == original
    assert "UNAVAILABLE" in (tmp_path / "reports" / "latest.txt").read_text()


def test_settle_recovers_pending_league_from_stored_espn_path(tmp_path):
    execute(tmp_path)
    fixture_dir = tmp_path / "fixture-copy"
    shutil.copytree(FIXTURES, fixture_dir)
    data = json.loads((fixture_dir / "events.json").read_text())
    data["events"] = [row for row in data["events"] if row["id"] not in {"2001", "2002", "3001"}]
    (fixture_dir / "events.json").write_text(json.dumps(data))
    report, ok = execute(tmp_path, action="settle", now=POST, fixture_dir=fixture_dir)
    assert ok and report["discovery"]["selected_leagues"] == 1
    assert any(row["home"] == "Alpha" and row["result"] == "pending" for row in report["settlements"])


def test_missing_espn_fixture_is_reported_without_a_traceback(tmp_path):
    report, ok = execute(tmp_path, fixture_dir=tmp_path / "missing")
    assert not ok and report["errors"]
    assert any("missing ESPN fixture snapshot" in warning for warning in report["warnings"])


def test_fixture_mode_refuses_canonical_state(tmp_path):
    with pytest.raises(ValueError, match="canonical ledger"):
        run(action="predict", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture", state_path=DEFAULT_STATE, output=tmp_path, fixture_dir=FIXTURES, now=PRE)
    with pytest.raises(ValueError, match="canonical picks"):
        run(action="predict", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture", state_path=tmp_path / "ledger.json", output=Path("data/automation/reports"), fixture_dir=FIXTURES, now=PRE)


def test_benchmark_is_walk_forward_and_reports_insufficient_sample(tmp_path):
    report, ok = execute(tmp_path, action="benchmark")
    assert ok and report["benchmark"][NORTH]["1x2"]["n"] == 6
    assert report["benchmark"][NORTH]["1x2"]["verdict"] == "insufficient_sample"
    assert report["benchmark"][SOUTH]["1x2"]["n"] == 0
    assert report["benchmark"][NORTH]["1x2_over25"]["n"] == 6
    assert report["benchmark"][NORTH]["1x2_btts"]["n"] == 6


def test_workflow_handoff_is_autonomous_global_and_durable():
    document = workflow_document()
    assert list(document["on"]) == ["schedule", "workflow_dispatch"]
    assert document["on"]["schedule"] == [{"cron": "17 */3 * * *"}]
    assert document["on"]["workflow_dispatch"]["inputs"]["leagues"]["default"] == "all"
    assert document["on"]["workflow_dispatch"]["inputs"]["days"]["options"] == [str(day) for day in range(1, 15)]
    assert document["on"]["workflow_dispatch"]["inputs"]["settlement_policy"]["type"] == "string"
    assert document["permissions"]["contents"] == "write"
    steps = document["jobs"]["soccer"]["steps"]
    run_step = next(step for step in steps if step.get("id") == "run")
    assert run_step["env"]["ACTION"] == "${{ inputs.action || 'auto' }}"
    assert run_step["env"]["MODE"] == "${{ inputs.mode || 'live' }}"
    assert run_step["env"]["DAYS"] == "${{ inputs.days || '3' }}"
    assert run_step["env"]["LEAGUES"] == "${{ inputs.leagues || 'all' }}"
    assert run_step["env"]["POLICY"] == "${{ inputs.settlement_policy || 'crosscheck' }}"
    assert '--output "$RUNNER_TEMP/soccer-fixture-reports"' in run_step["run"]
    assert any("test_soccer_autonomy.py" in step.get("run", "") for step in steps)
    assert any(step.get("uses") == "actions/upload-artifact@v4" for step in steps)
    persist = next(step for step in steps if "git push origin" in step.get("run", ""))
    assert "inputs.mode || 'live'" in persist["if"] and "inputs.action || 'auto'" in persist["if"]
    assert "data/PICKS*.txt" in persist["run"] and "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]


def test_workflow_handoff_persists_single_picks_file_and_summary():
    document = workflow_document()
    steps = document["jobs"]["soccer"]["steps"]
    persist = next(step for step in steps if "git push origin" in step.get("run", ""))
    assert "data/PICKS*.txt" in persist["run"] and "latest.txt" in persist["run"]
    assert "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]
    summary = next(step for step in steps if step.get("name") == "Publish job summary")
    assert "latest.md" in summary["run"] and "$RUNNER_TEMP/soccer-fixture-reports" in summary["run"]
    fixture_artifact = next(step for step in steps if step.get("name") == "Upload fixture reports")
    assert fixture_artifact["with"]["path"] == "${{ runner.temp }}/soccer-fixture-reports/**"

import json
import shutil
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml
from bs4 import BeautifulSoup

from soccer_factory.automation.model import forecast, outcome, pick, prior_results
from soccer_factory.automation.runner import DEFAULT_STATE, load_state, run
from soccer_factory.automation.source import (
    DIRECTORY_URL,
    SAST,
    espn_url,
    filter_leagues,
    parse_directory,
    parse_espn,
    parse_matchlist,
    team_matches,
)

FIXTURES = Path("tests/fixtures/automation")
NORTH = "northland/first-division/northland"
SOUTH = "southland/premier/southland"
PRE = datetime(2026, 12, 26, 10, tzinfo=UTC)
POST = datetime(2026, 12, 27, 18, tzinfo=UTC)


def leagues():
    return parse_directory((FIXTURES / "directory.html").read_bytes())


def history(league):
    return parse_matchlist((FIXTURES / "history.html").read_bytes(), league, date(2026, 12, 26))


def execute(tmp_path, action="predict", now=PRE, fixture_dir=FIXTURES, state_name="ledger.json", leagues="all", **kwargs):
    return run(action=action, target=date(2026, 12, 27), days=1, leagues=leagues, mode="fixture", state_path=tmp_path / state_name, output=tmp_path / "reports", fixture_dir=fixture_dir, now=now, **kwargs)


def test_directory_discovers_hundreds_without_a_league_registry():
    links = "".join(f'<a href="/en-gb/leagues/country-{i}/division-{i}/code-{i}">Country {i} - Division {i}</a>' for i in range(200))
    discovered = parse_directory(f"<html><body>{links}</body></html>".encode())
    assert len(discovered) == 200
    assert discovered[199].key == "country-199/division-199/code-199"
    assert [row.key for row in filter_leagues(discovered, "country-42")] == ["country-42/division-42/code-42"]
    assert filter_leagues(discovered, "all") == discovered
    assert DIRECTORY_URL.endswith("/en-gb/leagues")


def test_generic_matchlist_handles_multiple_leagues_and_kickoffs():
    north, south = leagues()
    north_rows, south_rows = history(north), history(south)
    assert len(north_rows) == 44
    assert len(south_rows) == 1
    assert sum(row.status == "finished" for row in north_rows) == 42
    target = next(row for row in north_rows if row.fixture_id == "2001")
    assert (target.home, target.away, target.status) == ("Alpha", "Beta", "scheduled")
    assert target.kickoff == datetime(2026, 12, 27, 15, tzinfo=UTC)
    assert target.kickoff.astimezone(SAST).hour == 17
    assert south_rows[0].league == SOUTH


def test_matchlist_does_not_mistake_kickoff_for_score_or_same_day_score_for_final():
    league = leagues()[0]
    html = (FIXTURES / "history.html").read_text()
    soup = BeautifulSoup(html, "lxml")
    row = next(anchor.find_parent("tr") for anchor in soup.find_all("a", href=True) if anchor["href"].endswith("/2001"))
    cells = row.find_all("td", recursive=False)
    cells[1].clear(); cells[1].append("Alpha vs Beta")
    cells[2].clear(); cells[2].append("2:0")
    cells[3].clear(); cells[3].append("(1:0)")
    rows = parse_matchlist(str(soup).encode(), league, date(2026, 12, 27))
    target = next(row for row in rows if row.fixture_id == "2001")
    assert target.status == "unknown"
    assert target.score == (2, 0)
    assert target.half_time == (1, 0)


def test_kickoff_is_not_a_score_when_names_are_split_across_cells():
    league = leagues()[0]
    soup = BeautifulSoup((FIXTURES / "history.html").read_text(), "lxml")
    row = next(anchor.find_parent("tr") for anchor in soup.find_all("a", href=True) if anchor["href"].endswith("/2001"))
    cells = row.find_all("td", recursive=False)
    for index, name in ((2, "Alpha"), (3, "Beta")):
        cells[index].a.clear()
        cells[index].a.append(name)
    target = next(row for row in parse_matchlist(str(soup).encode(), league, date(2026, 12, 26)) if row.fixture_id == "2001")
    assert (target.home, target.away, target.status, target.score) == ("Alpha", "Beta", "scheduled", None)
    assert target.kickoff == datetime(2026, 12, 27, 15, tzinfo=UTC)


def test_global_espn_parser_resolves_home_away_and_regulation():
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


def test_point_in_time_model_and_market_outcomes():
    league = leagues()[0]
    rows = history(league)
    target = next(row for row in rows if row.fixture_id == "2001")
    value = forecast(target, rows, as_of_day=date(2026, 12, 26))
    assert value is not None
    assert value.league_games == 42 and value.home_venue_games == 4 and value.away_venue_games == 3
    assert abs(sum(value.probabilities["1x2"].values()) - 1) < 1e-9
    assert pick(value).market == "1x2"
    assert not prior_results(rows, date(2026, 12, 27), as_of_day=date(2026, 12, 26))[-1].day >= date(2026, 12, 26)
    assert outcome("1x2", "1", (2, 0))
    assert outcome("double_chance", "1X", (0, 0))
    assert outcome("over25", "Over 2.5", (2, 1))
    assert not outcome("btts", "Yes", (2, 0))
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
    assert ok and first["tickets"][0]["file"] == "PICKS.txt"
    path = tmp_path / "reports" / "PICKS.txt"
    initial = path.read_text()
    assert "321 SPORTS PICKS" in initial and "=== 2026-12-27 ===" in initial
    assert "Decision frozen at: 2026-12-26 12:00 SAST" in initial
    assert "ID northland/first-division/northland:2001" in initial
    assert "No bookmaker odds, staking or ROI" in initial
    assert "321 SPORTS AUTOMATION REPORT" in (tmp_path / "reports" / "latest.txt").read_text()
    assert not list((tmp_path / "reports").glob("auto_tickets_????-??-??.txt"))
    assert not list((tmp_path / "reports").glob("picks_????-??-??.txt"))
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
    path = tmp_path / "reports" / "PICKS.txt"
    assert "Status: NO PICKS" in path.read_text()
    state = load_state(tmp_path / "ledger.json")
    assert state["ticket_days"]["2026-12-27"]["status"] == "no_picks"
    first = state["ticket_days"]["2026-12-27"]["scanned_at"]
    execute(tmp_path, leagues="southland", now=datetime(2026, 12, 26, 11, tzinfo=UTC))
    assert load_state(tmp_path / "ledger.json")["ticket_days"]["2026-12-27"]["scanned_at"] == first
    assert "Status: NO PICKS" in path.read_text()
    prior_card = path.read_bytes()

    from soccer_factory.automation import runner
    from soccer_factory.automation.source import SourceError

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
    assert not (tmp_path / "reports" / "PICKS.txt").exists()
    assert not (tmp_path / "ledger.json").exists()
    assert "Benchmark mode does not issue picks" in (tmp_path / "reports" / "latest.txt").read_text()


def test_default_layout_places_single_picks_file_at_data_root(tmp_path):
    output = tmp_path / "data" / "automation" / "reports"
    report, ok = run(action="predict", target=date(2026, 12, 27), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "data" / "automation" / "ledger.json", output=output, fixture_dir=FIXTURES, now=PRE)
    assert ok and report["picks_file"] == "PICKS.txt"
    assert (tmp_path / "data" / "PICKS.txt").exists()
    assert not (output / "PICKS.txt").exists()
    assert not list(output.glob("auto_tickets_????-??-??.txt"))
    assert not list(output.glob("picks_????-??-??.txt"))


def test_empty_stale_checkout_does_not_erase_published_frozen_ticket(tmp_path):
    execute(tmp_path)
    path = tmp_path / "reports" / "PICKS.txt"
    original = path.read_bytes()
    (tmp_path / "ledger.json").unlink()
    report, ok = execute(tmp_path, leagues="southland")
    assert ok and report["tickets"][0]["status"] == "frozen_preserved"
    assert path.read_bytes() == original
    assert not (tmp_path / "ledger.json").exists()


def test_failed_scan_does_not_rewrite_frozen_ticket(tmp_path, monkeypatch):
    execute(tmp_path)
    path = tmp_path / "reports" / "PICKS.txt"
    original = path.read_bytes()
    from soccer_factory.automation import runner
    from soccer_factory.automation.source import SourceError

    def unavailable(*args, **kwargs):
        raise SourceError("ESPN unavailable for test")

    monkeypatch.setattr(runner, "discover", unavailable)
    report, ok = run(action="auto", target=date(2026, 12, 27), days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=datetime.now(UTC), sports="soccer", workers=1)
    assert not ok and report["errors"]
    assert path.read_bytes() == original
    assert "UNAVAILABLE" in (tmp_path / "reports" / "latest.txt").read_text()


def test_settle_recovers_pending_leagues_from_stored_paths_when_directory_is_missing(tmp_path):
    execute(tmp_path)
    fixture_dir = tmp_path / "fixture-copy"
    shutil.copytree(FIXTURES, fixture_dir)
    (fixture_dir / "directory.html").unlink()
    report, ok = execute(tmp_path, action="settle", now=POST, fixture_dir=fixture_dir)
    assert ok and report["discovery"]["selected_leagues"] == 1
    assert any(row["home"] == "Alpha" and row["result"] == "win" for row in report["settlements"])
    assert any("missing fixture snapshot" in warning for warning in report["warnings"])


def test_auto_prediction_cap_does_not_skip_pending_settlement(tmp_path):
    execute(tmp_path)
    fixture_dir = tmp_path / "fixture-copy"
    shutil.copytree(FIXTURES, fixture_dir)
    soup = BeautifulSoup((fixture_dir / "directory.html").read_text(), "lxml")
    anchors = soup.find_all("a", href=True)
    anchors[0].insert_before(anchors[1].extract())
    (fixture_dir / "directory.html").write_text(str(soup), encoding="utf-8")
    report, ok = execute(tmp_path, action="auto", now=POST, fixture_dir=fixture_dir, max_leagues=1)
    assert ok and report["discovery"]["selected_leagues"] == 2
    assert any(row["home"] == "Alpha" and row["result"] == "win" for row in report["settlements"])


def test_source_disagreement_holds_instead_of_grading(tmp_path):
    execute(tmp_path)
    fixture_dir = tmp_path / "fixture-copy"
    shutil.copytree(FIXTURES, fixture_dir)
    soup = BeautifulSoup((fixture_dir / "history.html").read_text(), "lxml")
    row = next(anchor.find_parent("tr") for anchor in soup.find_all("a", href=True) if anchor["href"].endswith("/2001"))
    cells = row.find_all("td", recursive=False)
    cells[1].clear(); cells[1].append("Alpha vs Beta")
    cells[2].clear(); cells[2].append("FT 1:0")
    cells[3].clear(); cells[3].append("(1:0)")
    (fixture_dir / "history.html").write_text(str(soup), encoding="utf-8")
    report, ok = execute(tmp_path, action="settle", now=POST, fixture_dir=fixture_dir)
    assert ok
    alpha = next(row for row in report["settlements"] if row["home"] == "Alpha")
    assert alpha["result"] == "hold" and "disagrees" in alpha["hold_reason"]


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


def test_workflow_is_autonomous_global_and_durable():
    document = yaml.load(Path(".github/workflows/soccer-automation.yml").read_text(), Loader=yaml.BaseLoader)
    assert list(document["on"]) == ["schedule", "workflow_dispatch"]
    assert document["on"]["schedule"] == [{"cron": "17 */3 * * *"}]
    assert document["on"]["workflow_dispatch"]["inputs"]["leagues"]["default"] == "all"
    assert document["on"]["workflow_dispatch"]["inputs"]["days"]["options"] == [str(day) for day in range(1, 15)]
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
    assert "data/PICKS.txt" in persist["run"] and "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]


def test_active_workflow_persists_single_picks_file_and_summary():
    document = yaml.load(Path(".github/workflows/soccer-automation.yml").read_text(), Loader=yaml.BaseLoader)
    steps = document["jobs"]["soccer"]["steps"]
    persist = next(step for step in steps if "git push origin" in step.get("run", ""))
    assert "data/PICKS.txt" in persist["run"] and "latest.txt" in persist["run"]
    assert "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]
    summary = next(step for step in steps if step.get("name") == "Publish job summary")
    assert "latest.md" in summary["run"] and "$RUNNER_TEMP/soccer-fixture-reports" in summary["run"]
    fixture_artifact = next(step for step in steps if step.get("name") == "Upload fixture reports")
    assert fixture_artifact["with"]["path"] == "${{ runner.temp }}/soccer-fixture-reports/**"

import json
import shutil
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
import yaml

from factory321.automation.model import forecast, outcome, pick, prior_results
from factory321.automation.runner import (
    DEFAULT_STATE,
    _auto_ticket,
    _schedule_update,
    _ticket_day,
    load_state,
    run,
)
from factory321.automation.source import (
    SAST,
    Fixture,
    SourceError,
    espn_url,
    parse_espn,
    team_matches,
)

FIXTURES = Path("tests/fixtures/automation")
ACTIVE_WORKFLOW = Path(".github/workflows/321-automation.yml")
if not ACTIVE_WORKFLOW.exists():  # transition fallback until the workflow file is renamed
    ACTIVE_WORKFLOW = Path(".github/workflows/soccer-automation.yml")
NORTH = "espn:999"
SOUTH = "espn:998"
# Matchday morning (08:00 SAST) so Dec 27 fixtures are inside the 12-hour freeze window.
PRE = datetime(2026, 12, 27, 6, tzinfo=UTC)
POST = datetime(2026, 12, 27, 18, tzinfo=UTC)
PICKS = "PICKS_2026-12-27.txt"


def workflow_document():
    return yaml.load(ACTIVE_WORKFLOW.read_text(), Loader=yaml.BaseLoader)


def execute(tmp_path, action="predict", now=PRE, fixture_dir=FIXTURES, state_name="ledger.json", leagues="all", **kwargs):
    return run(action=action, target=date(2026, 12, 27), days=1, leagues=leagues, mode="fixture", state_path=tmp_path / state_name, output=tmp_path / "reports", fixture_dir=fixture_dir, now=now, **kwargs)


def history():
    from factory321.automation.espn import _fixture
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
    assert report["freeze_before_minutes"] == 60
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


@pytest.mark.parametrize(("now", "minutes", "allowed"), [
    (datetime(2026, 12, 27, 14, 0, tzinfo=UTC), 60, True),
    (datetime(2026, 12, 27, 14, 1, tzinfo=UTC), 60, False),
    (datetime(2026, 12, 27, 13, 0, tzinfo=UTC), 120, True),
    (datetime(2026, 12, 27, 13, 1, tzinfo=UTC), 120, False),
    (datetime(2026, 12, 27, 14, 59, tzinfo=UTC), 0, True),
])
def test_new_picks_close_at_the_configured_kickoff_cutoff(tmp_path, now, minutes, allowed):
    report, ok = execute(tmp_path, now=now, freeze_before_minutes=minutes)
    assert ok and report["freeze_before_minutes"] == minutes
    state = load_state(tmp_path / "ledger.json")
    record = state["fixtures"].get(f"{NORTH}:2001")
    if allowed:
        assert record and record["freeze_before_minutes"] == minutes
        assert record["freeze_deadline_utc"] == (datetime(2026, 12, 27, 15, tzinfo=UTC) - timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")
    else:
        assert record is None
        reason = next(row for row in report["no_predictions"] if row["home"] == "Alpha")
        assert "freeze cutoff passed" in reason["reason"] and reason["freeze_before_minutes"] == minutes


def test_existing_frozen_pick_remains_visible_after_cutoff(tmp_path):
    execute(tmp_path)
    original = load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"]
    report, ok = execute(tmp_path, now=datetime(2026, 12, 27, 14, 30, tzinfo=UTC))
    assert ok
    alpha = next(row for row in report["predictions"] if row["fixture_id"] == "2001")
    assert alpha["already_frozen"] and alpha["issued_at"] == original
    assert not any(row["home"] == "Alpha" and "freeze cutoff" in row["reason"] for row in report["no_predictions"])


def test_rescheduled_pick_follows_current_kickoff_date_and_preserves_original(tmp_path):
    execute(tmp_path)
    row = load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]
    original = row["original_kickoff_utc"]
    selection = row["selection"]
    new_kickoff = datetime(2026, 12, 28, 15, tzinfo=UTC)
    fixture = Fixture(NORTH, "2001", "Alpha", "Beta", new_kickoff.date(), new_kickoff, "scheduled")
    previous = {"freeze_deadline_utc": row["freeze_deadline_utc"], "freeze_deadline_sast": row["freeze_deadline_sast"], "result": row["result"], "hold_reason": row.get("hold_reason")}
    _schedule_update(row, fixture, PRE)
    assert _ticket_day(row) == date(2026, 12, 28)
    assert row["original_kickoff_utc"] == original and row["selection"] == selection
    assert row["freeze_deadline_utc"] == "2026-12-28T14:00:00Z"
    assert row["freeze_deadline_sast"] == "2026-12-28 16:00 SAST"
    assert row["schedule_changes"] == [{"from": original, "to": "2026-12-28T15:00:00Z", "observed_at": "2026-12-27T06:00:00Z", "previous": previous}]


@pytest.mark.parametrize("minutes", [-1, 1441, True, 1.5])
def test_invalid_freeze_cutoff_is_rejected(tmp_path, minutes):
    with pytest.raises(ValueError, match="freeze-before-minutes"):
        execute(tmp_path, freeze_before_minutes=minutes)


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


def test_kickoff_date_file_uses_existing_ledger_and_refreshes_settlement(tmp_path):
    first, ok = execute(tmp_path)
    assert ok and first["tickets"][0]["file"] == PICKS
    assert first["picks_files"] == [PICKS]
    path = tmp_path / "reports" / PICKS
    initial = path.read_text()
    assert "321 SPORTS PICKS" in initial and "=== 2026-12-27 ===" in initial
    assert "File date: 2026-12-27 (SAST kickoff date)" in initial
    assert "Freeze policy: new picks open 12 hours before kickoff and close 60 minutes before kickoff" in initial
    assert "Decision frozen at: 2026-12-27 08:00 SAST" in initial
    assert "ID espn:999:2001" in initial and "Alpha to win + BTTS No" in initial
    assert "Combo markets evaluated" in initial and "Frozen combo picks: 2" in initial
    assert "single book's ESPN-published prices captured at freeze" in initial
    assert "321 SPORTS AUTOMATION REPORT" in (tmp_path / "reports" / "latest.txt").read_text()
    markdown = (tmp_path / "reports" / "latest.md").read_text()
    assert "| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |" in markdown
    assert "**⚪ PENDING**" in markdown
    (tmp_path / "reports" / "auto_tickets_2026-12-27.txt").write_text("old duplicate")
    (tmp_path / "reports" / "picks_2026-12-27.txt").write_text("old duplicate")
    execute(tmp_path, now=datetime(2026, 12, 26, 11, tzinfo=UTC))
    assert path.read_text() == initial
    assert not (tmp_path / "reports" / "auto_tickets_2026-12-27.txt").exists()
    assert not (tmp_path / "reports" / "picks_2026-12-27.txt").exists()
    frozen = load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"]
    execute(tmp_path, action="settle", now=POST)
    settled = path.read_text()
    assert "🟢 WON" in settled and "score 2–0 | espn" in settled and "⚪ PENDING" in settled
    assert "Kickoff (SAST)" in settled and "League" in settled
    pick_lines = [line for line in settled.splitlines() if " vs " in line and "Model " in line]
    assert pick_lines and len({line.index("Model") for line in pick_lines}) == 1
    assert "─┼─" in settled and "321\n───" in settled
    assert "**🟢 WON**" in (tmp_path / "reports" / "latest.md").read_text()
    assert "Decision frozen at: 2026-12-27 08:00 SAST" in settled
    assert load_state(tmp_path / "ledger.json")["fixtures"][f"{NORTH}:2001"]["issued_at"] == frozen
    execute(tmp_path, action="settle", now=datetime(2026, 12, 27, 19, tzinfo=UTC))
    assert path.read_text() == settled
    assert "won 1" in (tmp_path / "reports" / "auto_tickets_performance.txt").read_text()


def test_freeze_window_opens_12_hours_before_kickoff(tmp_path):
    early, ok = execute(tmp_path, now=datetime(2026, 12, 26, 10, tzinfo=UTC))
    assert ok and not early["predictions"]
    assert any("freeze opens 12 hours before kickoff" in row["reason"] for row in early["no_predictions"])
    assert load_state(tmp_path / "ledger.json")["fixtures"] == {}
    provisional = {row.get("fixture_id"): row for row in early["no_predictions"] if row.get("provisional")}
    assert {"2001", "2002"} <= set(provisional) and provisional["2001"]["selection"]
    assert all({"priced", "decimal", "ev", "qualifies"} <= set(row["ticket"]) and row["result"] == "pending" for row in provisional.values())
    ticket = (tmp_path / "reports" / PICKS).read_text()
    assert "NOT FROZEN YET" in ticket and "provisional" in ticket and "Alpha vs Beta" in ticket
    assert "DRAFT" in (tmp_path / "reports" / "PICKS_2026-12-27_TICKET.txt").read_text()
    later, ok = execute(tmp_path, now=datetime(2026, 12, 27, 6, tzinfo=UTC))
    assert ok and later["predictions"]
    assert {row["fixture_id"] for row in later["predictions"]} == {"2001", "2002"}


def test_late_freeze_after_scan_gap_but_not_without_gap(tmp_path):
    # 2001 kicks off 15:00Z: normal freeze cutoff 14:00Z, late cutoff 14:45Z.
    early, ok = execute(tmp_path, now=datetime(2026, 12, 26, 10, tzinfo=UTC), state_name="gap.json")
    assert ok and not early["predictions"]
    assert datetime.fromisoformat(load_state(tmp_path / "gap.json")["last_scan_at"]) == datetime(2026, 12, 26, 10, tzinfo=UTC)
    late, ok = execute(tmp_path, now=datetime(2026, 12, 27, 14, 30, tzinfo=UTC), state_name="gap.json")
    assert ok and late["scan_gap"]["late_freeze_enabled"] is True
    record = load_state(tmp_path / "gap.json")["fixtures"][f"{NORTH}:2001"]
    assert record["late_freeze_after_scan_gap"] is True
    assert "Scan gap detected" in (tmp_path / "reports" / "latest.txt").read_text()
    # Control: a scan 30 minutes earlier means no gap, so the cutoff refuses.
    execute(tmp_path, now=datetime(2026, 12, 26, 10, tzinfo=UTC), state_name="control.json")
    ledger = json.loads((tmp_path / "control.json").read_text())
    ledger["last_scan_at"] = "2026-12-27T14:00:00+00:00"
    (tmp_path / "control.json").write_text(json.dumps(ledger))
    control, ok = execute(tmp_path, now=datetime(2026, 12, 27, 14, 30, tzinfo=UTC), state_name="control.json")
    assert ok and control["scan_gap"]["late_freeze_enabled"] is False
    assert f"{NORTH}:2001" not in load_state(tmp_path / "control.json")["fixtures"]
    assert any("freeze cutoff passed" in row["reason"] for row in control["no_predictions"])


def test_auto_ticket_shows_provisional_picks_alongside_frozen():
    report = {"action": "predict", "sports": ["soccer"], "no_predictions": [{
        "league": "espn:999", "league_name": "Northland First Division", "fixture_id": "2003",
        "home": "Third", "away": "Fourth", "kickoff_utc": "2026-12-27T18:00:00Z", "day": "2026-12-27",
        "reason": "freeze opens 12 hours before kickoff (2026-12-27 08:00 SAST); not frozen yet",
        "freeze_opens_sast": "2026-12-27 08:00 SAST", "provisional": True,
        "market": "1x2", "selection": "1", "probability": 0.6, "baseline": 0.4, "edge": 0.2,
    }]}
    frozen = {"league": "espn:999", "league_name": "Northland First Division", "fixture_id": "2001", "home": "Alpha", "away": "Beta", "kickoff_utc": "2026-12-27T15:00:00Z", "issued_at": "2026-12-27T06:00:00Z", "market": "1x2", "selection": "1", "probability": 0.6, "baseline": 0.4, "edge": 0.2, "result": "pending", "sport": "soccer"}
    text = _auto_ticket([frozen], date(2026, 12, 27), report)
    assert "NOT FROZEN YET" in text and "Third vs Fourth" in text
    assert "Freeze opens" in text and "2026-12-27 08:00 SAST" in text
    empty_text = _auto_ticket([], date(2026, 12, 27), report)
    assert "Third vs Fourth" in empty_text and "freeze opens 12 hours" not in empty_text.split("PROVISIONAL PICKS")[1]


def test_auto_ticket_shows_draft_ticket_headline_before_freeze():
    stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": 2.0, "ev": 0.2, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "suspended": False}
    report = {"action": "predict", "sports": ["soccer"], "no_predictions": [{
        "league": "espn:999", "league_name": "Northland First Division", "fixture_id": "2003",
        "home": "Third", "away": "Fourth", "kickoff_utc": "2026-12-27T18:00:00Z", "day": "2026-12-27",
        "reason": "freeze opens 12 hours before kickoff (2026-12-27 08:00 SAST); not frozen yet",
        "freeze_opens_sast": "2026-12-27 08:00 SAST", "provisional": True,
        "market": "1x2", "selection": "1", "probability": 0.6, "baseline": 0.4, "edge": 0.2,
        "result": "pending", "ticket": stamp,
    }]}
    text = _auto_ticket([], date(2026, 12, 27), report)
    assert "TICKET (DRAFT ticket-standard): 1 leg" in text
    assert "@2.000 (DraftKings)" in text and "EV +20.0%" in text
    assert "provisional legs are not frozen; only frozen stamps settle" in text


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
    from factory321.automation import runner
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


def test_default_layout_places_kickoff_date_picks_at_data_root(tmp_path):
    output = tmp_path / "data" / "automation" / "reports"
    report, ok = run(action="predict", target=date(2026, 12, 27), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "data" / "automation" / "ledger.json", output=output, fixture_dir=FIXTURES, now=PRE)
    assert ok and report["picks_file"] == PICKS
    assert (tmp_path / "data" / PICKS).exists()
    assert not (output / PICKS).exists()
    assert not list(output.glob("auto_tickets_????-??-??.txt"))


def test_dated_picks_keep_each_kickoff_date_separate(tmp_path):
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
    assert report["picks_files"] == ["PICKS_2026-12-27.txt", "PICKS_2026-12-28.txt"]
    assert original.exists() and not undated.exists()
    assert sorted(path.name for path in directory.glob("PICKS*.txt")) == ["PICKS_2026-12-27.txt", "PICKS_2026-12-27_TICKET.txt", "PICKS_2026-12-28.txt", "PICKS_2026-12-28_TICKET.txt"]
    rolled = (directory / "PICKS_2026-12-28.txt").read_text()
    assert "File date: 2026-12-28 (SAST kickoff date)" in rolled
    assert "=== 2026-12-27 ===" not in rolled and "ID espn:999:2001" not in rolled
    assert original.read_text() == initial


def test_picks_files_never_mix_kickoff_dates(tmp_path):
    execute(tmp_path)
    from factory321.automation import runner
    state = load_state(tmp_path / "ledger.json")
    original = state["fixtures"][f"{NORTH}:2001"]
    next_day = {**original, "fixture_id": "2003", "home": "Third", "away": "Fourth", "kickoff_utc": "2026-12-28T15:00:00Z", "original_kickoff_utc": "2026-12-28T15:00:00Z", "kickoff_sast": "2026-12-28 17:00 SAST"}
    state["fixtures"][f"{NORTH}:2003"] = next_day
    runner.atomic_json(tmp_path / "ledger.json", state)
    report, ok = run(action="predict", target=date(2026, 12, 27), days=2, leagues="northland", mode="fixture", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", fixture_dir=FIXTURES, now=PRE)
    assert ok and report["picks_files"] == ["PICKS_2026-12-27.txt", "PICKS_2026-12-28.txt"]
    first = (tmp_path / "reports" / "PICKS_2026-12-27.txt").read_text()
    second = (tmp_path / "reports" / "PICKS_2026-12-28.txt").read_text()
    assert "ID espn:999:2001" in first and "Third vs Fourth" not in first
    assert "Third vs Fourth" in second and "ID espn:999:2001" not in second
    assert first.count("=== ") == second.count("=== ") == 1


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
    from factory321.automation import runner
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


def test_workflow_is_autonomous_global_and_durable():
    document = workflow_document()
    assert "workflow_dispatch" in document["on"]
    # The primary trigger is external (cron-job.org workflow_dispatch);
    # GitHub's own schedule is redundant backup while present and is
    # removed once the external trigger is proven. Accept either state
    # during that transition, but any GitHub schedule that exists must
    # be the redundant hourly+backup pair — never a sole infrequent
    # cron (the old 3-hourly schedule silently dropped runs for 16h;
    # see runner SCAN_GAP_THRESHOLD for the code-side catch-up).
    assert document["on"].get("schedule", []) in ([], [{"cron": "17 * * * *"}, {"cron": "47 */3 * * *"}])
    assert document["on"]["workflow_dispatch"]["inputs"]["leagues"]["default"] == "all"
    # Experimental NBA/NFL models are opt-in via the CLI/runner defaults
    # (soccer); the scheduled job passes no --sports, so it inherits them.
    assert document["on"]["workflow_dispatch"]["inputs"]["days"]["options"] == [str(day) for day in range(1, 15)]
    assert document["on"]["workflow_dispatch"]["inputs"]["settlement_policy"]["type"] == "string"
    assert document["permissions"]["contents"] == "write"
    steps = document["jobs"]["automation"]["steps"]
    run_step = next(step for step in steps if step.get("id") == "run")
    assert run_step["env"]["ACTION"] == "${{ inputs.action || 'auto' }}"
    assert run_step["env"]["MODE"] == "${{ inputs.mode || 'live' }}"
    assert run_step["env"]["DAYS"] == "${{ inputs.days || '3' }}"
    assert run_step["env"]["LEAGUES"] == "${{ inputs.leagues || 'all' }}"
    assert run_step["env"]["POLICY"] == "${{ inputs.settlement_policy || 'crosscheck' }}"
    assert '--output "$RUNNER_TEMP/321-fixture-reports"' in run_step["run"]
    # CI runs the test directories, never an enumerated file list: the
    # old enumeration silently stopped covering new test files (the
    # factor-stamp, segment, ablation, and goalie-probe suites ran
    # only locally), so pin the directory form instead.
    assert any("python -m pytest -q tests/unit tests/contract" in step.get("run", "") for step in steps)
    assert any(step.get("uses") == "actions/upload-artifact@v4" for step in steps)
    persist = next(step for step in steps if "git push origin" in step.get("run", ""))
    assert "inputs.mode || 'live'" in persist["if"]
    # Benchmark runs persist only benchmark.json (durable monitor evidence);
    # every other artifact stays behind the non-benchmark branch.
    assert persist["env"]["ACTION_INPUT"] == "${{ inputs.action || 'auto' }}"
    assert "benchmark.json" in persist["run"] and '"$ACTION_INPUT" = "benchmark"' in persist["run"]
    assert "data/PICKS*.txt" in persist["run"] and "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]
    # The duplicate latest.json report is no longer generated, so the
    # guarded add loop simply skips it.
    assert 'if [ -f "$file" ]' in persist["run"]
    # Push-retry must discard unstaged runner leftovers before rebasing:
    # a mid-run merge makes the first push stale, and git rebase refuses
    # to run on the dirty tree the run leaves behind (benchmark-f8c03a9 loss).
    assert "git restore ." in persist["run"] and persist["run"].index("git restore .") < persist["run"].index('git rebase "origin/')


def test_active_workflow_persists_single_picks_file_and_summary():
    document = workflow_document()
    steps = document["jobs"]["automation"]["steps"]
    persist = next(step for step in steps if "git push origin" in step.get("run", ""))
    assert "data/PICKS*.txt" in persist["run"] and "latest.txt" in persist["run"]
    assert "auto_tickets_*.txt" not in persist["run"] and "picks_*.txt" not in persist["run"]
    summary = next(step for step in steps if step.get("name") == "Publish job summary")
    assert "latest.md" in summary["run"] and "$RUNNER_TEMP/321-fixture-reports" in summary["run"]
    fixture_artifact = next(step for step in steps if step.get("name") == "Upload fixture reports")
    assert fixture_artifact["with"]["path"] == "${{ runner.temp }}/321-fixture-reports/**"

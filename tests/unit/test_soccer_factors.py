"""Freeze-time context stamps and the settled-pick factor census."""

import json
from datetime import UTC, date, datetime

from factory321.automation.analysis import context_stamp, factor_census_text, factor_report
from factory321.automation.model import Forecast, Pick
from factory321.automation.runner import STATE_VERSION, _record, run
from factory321.automation.source import Fixture, League, Snapshot

KICKOFF = datetime(2026, 12, 29, 18, 0, tzinfo=UTC)


def fx(fixture_id, home, away, day, score=None, status="finished", hour=18):
    kickoff = datetime(day.year, day.month, day.day, hour, tzinfo=UTC)
    return Fixture(
        league="espn:999",
        fixture_id=fixture_id,
        home=home,
        away=away,
        day=day,
        kickoff=kickoff,
        status=status,
        score=score,
    )


def target():
    return fx("target", "Alpha", "Beta", date(2026, 12, 29), status="scheduled")


def history_rows():
    return [
        fx("m1", "Alpha", "Beta", date(2026, 12, 18), (2, 0)),
        fx("m2", "Gamma", "Delta", date(2026, 12, 20), (1, 0)),
        fx("m3", "Alpha", "Gamma", date(2026, 12, 22), (1, 1)),
        fx("m4", "Beta", "Delta", date(2026, 12, 24), (3, 0)),
        fx("m5", "Delta", "Beta", date(2026, 12, 26), (0, 1)),
        # Duplicate of m1 under a doctored score must be ignored (first wins).
        fx("m1", "Alpha", "Beta", date(2026, 12, 18), (9, 9)),
        # Anything at/after kickoff must never leak into the stamp.
        fx("future", "Alpha", "Beta", date(2026, 12, 30), (5, 0)),
        fx("postponed", "Alpha", "Gamma", date(2026, 12, 27), None, status="postponed"),
    ]


def test_context_stamp_table_form_rest_and_h2h():
    stamp = context_stamp(history_rows(), target(), "soccer")
    assert stamp["version"] == 1
    assert stamp["history_finished_games"] == 5
    assert stamp["league_teams"] == 4
    assert stamp["max_played"] == 3

    alpha, beta = stamp["home"], stamp["away"]
    # Beta 6pts (2W), Alpha 4pts GD+2, Gamma 4pts GD+1, Delta 0pts.
    assert (alpha["played"], alpha["points"], alpha["position"]) == (2, 4, 2)
    assert (beta["played"], beta["points"], beta["position"]) == (3, 6, 1)
    assert alpha["ppg"] == 2.0 and beta["ppg"] == 2.0
    assert alpha["ppg_position"] == 2
    assert alpha["goal_difference"] == 2 and beta["goal_difference"] == 2
    assert alpha["season_progress"] == 0.667
    assert beta["season_progress"] == 1.0

    assert alpha["last5"] == {"games": 2, "points": 4, "won": 1, "drawn": 1, "lost": 0, "goals_for": 3, "goals_against": 1, "results": "WD"}
    assert beta["last5"]["results"] == "LWW"
    assert beta["last5"]["points"] == 6
    assert alpha["streak"] == {"result": "D", "count": 1}
    assert beta["streak"] == {"result": "W", "count": 2}

    # Venue splits: Alpha at home (m1 win, m3 draw), Beta away (m1 loss, m5 win).
    assert alpha["venue"] == {"played": 2, "points": 4, "goals_for": 3, "goals_against": 1}
    assert beta["venue"] == {"played": 2, "points": 3, "goals_for": 1, "goals_against": 2}

    # Rest since last *played* match: the postponed 27th does not count.
    assert alpha["rest_days"] == 7.0
    assert beta["rest_days"] == 3.0

    h2h = stamp["h2h"]
    assert h2h["meetings"] == 1
    assert (h2h["home_wins"], h2h["draws"], h2h["away_wins"]) == (1, 0, 0)
    assert h2h["last"] == {"day": "2026-12-18", "home": "Alpha", "away": "Beta", "score": [2, 0]}


def test_context_stamp_empty_and_us_sport_points():
    stamp = context_stamp([], target(), "soccer")
    assert stamp["league_teams"] == 0
    assert stamp["home"]["played"] == 0
    assert stamp["home"]["position"] is None
    assert stamp["home"]["rest_days"] is None
    assert stamp["home"]["streak"] is None
    assert stamp["h2h"] == {"meetings": 0, "home_wins": 0, "draws": 0, "away_wins": 0, "last": None}

    rows = [
        fx("n1", "Alpha", "Beta", date(2026, 12, 20), (110, 100)),
        fx("n2", "Beta", "Alpha", date(2026, 12, 26), (105, 90)),
    ]
    us = context_stamp(rows, target(), "nba")
    # US points are wins (1.0); split series, Beta ahead on the return leg.
    assert us["home"]["points"] == 1.0
    assert us["away"]["points"] == 1.0
    assert us["home"]["last5"]["results"] == "WL"
    assert us["away"]["last5"]["results"] == "LW"
    assert us["h2h"]["home_wins"] == 1 and us["h2h"]["away_wins"] == 1


def _record_for_test(context_marker=True):
    fixture = target()
    value = Forecast(
        probabilities={"1x2": {"1": 0.7, "X": 0.2, "2": 0.1}},
        baseline={"1x2": {"1": 0.5, "X": 0.25, "2": 0.25}},
        expected_home=1.6,
        expected_away=0.9,
        rho=0.0,
        league_games=10,
        home_venue_games=3,
        away_venue_games=3,
        home_total_games=5,
        away_total_games=5,
    )
    selection = Pick(market="1x2", selection="1", probability=0.7, baseline=0.5, edge=0.2, reasons=["test"], raw_probability=0.68)
    league = League("espn:999", "Test League", "espn/eng.2")
    now = datetime(2026, 12, 29, 10, 0, tzinfo=UTC)
    snapshot = Snapshot("https://site.api.espn.com/test", now, b"{}", "abc123")
    context = context_stamp(history_rows(), fixture, "soccer") if context_marker else None
    return _record(fixture, league, selection, value, snapshot, now, context=context)


def test_record_always_stamps_context():
    record = _record_for_test()
    assert record["context"]["home"]["position"] == 2
    assert record["context"]["away"]["last5"]["points"] == 6
    assert _record_for_test(context_marker=False)["context"] == {}


def _bucket(report, title, label):
    section = next(s for s in report["sections"] if s["title"] == title)
    return next(b for b in section["buckets"] if b["label"] == label)


def _manual_context(home_pos, away_pos, league_teams, home_rest, away_rest, home_l5, away_l5, progress, h2h):
    def team(pos, rest, l5):
        return {"position": pos, "rest_days": rest, "season_progress": progress, "last5": {"points": l5}}
    return {"league_teams": league_teams, "home": team(home_pos, home_rest, home_l5), "away": team(away_pos, away_rest, away_l5), "h2h": h2h}


def _settled_records():
    stamped = context_stamp(history_rows(), target(), "soccer")  # Alpha pos2/4, Beta pos1/4
    return [
        # 1: backed Alpha (home), opponent Beta top of window, won.
        {"result": "win", "sport": "soccer", "market": "1x2", "selection": "1", "probability": 0.70, "raw_probability": 0.66, "edge": 0.15, "odds": {"decimal": 1.50}, "home": "Alpha", "away": "Beta", "context": stamped},
        # 2: backed Alpha (home), opponent Beta bottom quartile, lost.
        {"result": "loss", "sport": "soccer", "market": "1x2", "selection": "1", "probability": 0.62, "raw_probability": 0.63, "edge": 0.08, "odds": {"decimal": 1.90}, "home": "Alpha", "away": "Beta",
         "context": _manual_context(1, 4, 4, 2, 6, 3, 12, 0.9, {"meetings": 1, "last": {"home": "Beta", "away": "Alpha", "score": [2, 0]}})},
        # 3: backed away (NBA), no context stamp (older record shape), won.
        {"result": "win", "sport": "nba", "market": "winner", "selection": "away", "probability": 0.85, "raw_probability": 0.80, "edge": 0.25, "odds": {"decimal": 1.10}, "home": "Alpha", "away": "Beta"},
        # 4: totals pick, no single backed team, lost.
        {"result": "loss", "sport": "soccer", "market": "over25", "selection": "over", "probability": 0.55, "edge": 0.05, "home": "Alpha", "away": "Beta"},
        # 5: backed away (Beta) from bottom quartile, opponent top, won.
        {"result": "win", "sport": "soccer", "market": "double_chance", "selection": "X2", "probability": 0.75, "raw_probability": 0.75, "edge": 0.12, "odds": {"decimal": 2.00}, "home": "Alpha", "away": "Beta",
         "context": _manual_context(2, 7, 8, 5, 5, 3, 9, 0.9, {"meetings": 0, "last": None})},
        # Pending/held must be excluded from every bucket.
        {"result": "pending", "sport": "soccer", "market": "1x2", "selection": "1", "probability": 0.99},
    ]


def test_factor_report_buckets_and_deltas():
    report = factor_report(_settled_records())
    assert report["settled"] == 5

    sport = _bucket(report, "Sport", "soccer")
    assert sport["picks"] == 4 and sport["wins"] == 2
    assert _bucket(report, "Model probability", "model 80%+")["picks"] == 1
    below = _bucket(report, "Price vs model", "model below price")  # record 3 only
    assert below["picks"] == 1 and below["wins"] == 1
    assert below["delta_pp"] == round((1.0 - 0.85) * 100, 1)
    assert _bucket(report, "Price vs model", "unpriced")["picks"] == 1  # record 4
    assert _bucket(report, "Calibration adjustment", "calibration >+2pp")["picks"] == 2  # records 1, 3
    assert _bucket(report, "Calibration adjustment", "unknown")["picks"] == 1  # record 4 (no raw)
    assert _bucket(report, "Backed side", "no single backed team")["picks"] == 1

    # The theory buckets: opponent bottom-quartile lost (record 2), backed
    # bottom-quartile won (record 5), neither (record 1), unstamped (3),
    # no single backed team (4).
    assert _bucket(report, "Motivation mismatch (window quartile)", "opponent in bottom quartile, backed not")["losses"] == 1
    assert _bucket(report, "Motivation mismatch (window quartile)", "backed in bottom quartile, opponent not")["wins"] == 1
    assert _bucket(report, "Motivation mismatch (window quartile)", "neither in bottom quartile")["picks"] == 1
    assert _bucket(report, "Motivation mismatch (window quartile)", "no context stamp")["picks"] == 1  # record 3
    assert _bucket(report, "Motivation mismatch (window quartile)", "no single backed team")["picks"] == 1  # record 4
    assert _bucket(report, "Opponent table position (window)", "bottom quartile")["picks"] == 1
    assert _bucket(report, "Table-position gap", "opponent 5+ places higher")["picks"] == 1  # record 5
    assert _bucket(report, "Table-position gap", "within 4 places")["picks"] == 2  # records 1, 2 (1st vs 4th is only 3 places)

    assert _bucket(report, "Rest advantage (backed minus opponent)", "over 2")["picks"] == 1  # record 1: 7-3
    assert _bucket(report, "Rest advantage (backed minus opponent)", "under -2")["picks"] == 1  # record 2: 2-6
    assert _bucket(report, "Last-5 points advantage (backed minus opponent)", "over 3")["picks"] == 1  # record 5: 9-3
    assert _bucket(report, "Season progress at freeze (backed)", "late window (0.8+)")["picks"] == 2  # records 2, 5
    assert _bucket(report, "Last head-to-head meeting", "backed won last meeting")["picks"] == 1  # record 1
    assert _bucket(report, "Last head-to-head meeting", "opponent won last meeting")["picks"] == 1  # record 2
    assert _bucket(report, "Last head-to-head meeting", "never met in window")["picks"] == 1  # record 5

    lines = report["lines"]
    assert any("†" in line for line in lines)  # every bucket here is small-n
    text = factor_census_text(_settled_records())
    assert text.startswith("321 FACTOR CENSUS")
    assert "Settled picks analysed: 5" in text
    assert "Motivation mismatch (window quartile):" in text


def test_factor_report_empty_ledger():
    report = factor_report([])
    assert report["settled"] == 0
    assert any("no settled picks yet" in line for line in report["lines"])
    assert "Settled picks analysed: 0" in factor_census_text([])


def test_factors_action_is_read_only(tmp_path):
    record = _record_for_test()
    record["result"] = "win"
    record["score"] = [2, 0]
    state_path = tmp_path / "ledger.json"
    state_path.write_text(json.dumps({"schema_version": STATE_VERSION, "fixtures": {f"{record['league']}:{record['fixture_id']}": record}}))
    before = state_path.read_text()
    output = tmp_path / "reports"
    report, ok = run(
        action="factors",
        target=date(2026, 12, 29),
        days=1,
        mode="fixture",
        state_path=state_path,
        output=output,
        fixture_dir=tmp_path,
        now=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
    )
    assert ok is True
    assert report["factor_report"]["settled"] == 1
    census = (output / "factor_census.txt").read_text()
    assert "Settled picks analysed: 1" in census
    assert "Opponent table position (window):" in census
    assert state_path.read_text() == before  # the ledger is never touched

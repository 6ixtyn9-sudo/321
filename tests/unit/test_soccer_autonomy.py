import copy
import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from factory321.automation import espn, runner, sports_model
from factory321.automation.calibration import Calibration, Observation
from factory321.automation.model import Forecast, Pick
from factory321.automation.runner import (
    _is_current_model,
    _same_event_match,
    _ticket_unique,
    load_state,
    run,
)
from factory321.automation.source import (
    ESPN_API_ROOT,
    ESPN_BASE,
    ESPN_WEB_BASE,
    ESPN_WEB_ROOT,
    SAST,
    Client,
    Fixture,
    League,
    Snapshot,
    SourceError,
    parse_espn,
)
from factory321.automation.sports import requested_sports

FIXTURES = Path("tests/fixtures/automation")
FIXED_NOW = datetime(2026, 12, 27, 6, tzinfo=UTC)


class _FixedDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return FIXED_NOW.astimezone(tz) if tz else FIXED_NOW.replace(tzinfo=None)


class FakeClient:
    def __init__(self, events, now, sport_events=None):
        self.events = events
        self.sport_events = sport_events or {}
        self.now = now
        self.calls = []

    def get(self, url):
        self.calls.append(url)
        assert urlparse(url).hostname in {"site.api.espn.com", "site.web.api.espn.com"}
        path = urlparse(url).path
        sport = next((key for key in ("nba", "nfl", "nhl") if f"/{key}/" in path), "soccer")
        source = self.events if sport == "soccer" else self.sport_events.get(sport, [])
        value = parse_qs(urlparse(url).query).get("dates", [""])[0]
        if len(value) == 8:
            day = datetime.strptime(value, "%Y%m%d").date()
            events = [event for event in source if datetime.fromisoformat(event["date"]).astimezone(SAST).date() == day]
        elif len(value) == 6:
            month = datetime.strptime(value, "%Y%m").date()
            events = [event for event in source if datetime.fromisoformat(event["date"]).astimezone(SAST).date().strftime("%Y%m") == month.strftime("%Y%m")]
        else:
            events = []
        content = json.dumps({"leagues": [{"calendar": []}], "events": events}).encode()
        return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())


def response(status, content=b""):
    result = requests.Response()
    result.status_code = status
    result._content = content
    return result


def generic_events(target):
    original = date(2026, 12, 27)
    shift = target - original
    data = json.loads((FIXTURES / "events.json").read_text())
    events = []
    for event in data["events"]:
        if event["competitions"][0]["altGameNote"] != "Northland First Division":
            continue
        event = copy.deepcopy(event)
        kickoff = datetime.fromisoformat(event["date"]) + shift
        event["date"] = kickoff.isoformat().replace("+00:00", "Z")
        event["competitions"][0]["date"] = event["date"]
        events.append(event)
    return events


def test_client_uses_espn_alternate_host_on_403_and_rejects_other_hosts(monkeypatch):
    calls = []
    def get(url, **kwargs):
        calls.append((url, kwargs["headers"]))
        return response(403) if url.startswith(ESPN_BASE) else response(200, b'{"events":[]}')
    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", get)
    snapshot = client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227")
    assert snapshot.url.startswith(ESPN_WEB_BASE)
    assert calls[0][1]["User-Agent"] == requests.utils.default_user_agent()
    assert len(calls) == 2
    with pytest.raises(SourceError, match="only ESPN"):
        client.get("https://example.test/data")
    assert len(calls) == 2


def test_client_reports_both_espn_failures_and_retries_transient(monkeypatch):
    calls = []
    def get(url, **kwargs):
        calls.append(url)
        return response(403)
    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", get)
    with pytest.raises(SourceError, match="alternate ESPN host: .*HTTP 403"):
        client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227")
    assert len(calls) == 2
    calls.clear()
    def transient(url, **kwargs):
        calls.append(url)
        return response(429) if len(calls) == 1 else response(200, b'{"events":[]}')
    monkeypatch.setattr(client.session, "get", transient)
    assert client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227").transport == "direct"
    assert len(calls) == 2


def test_live_uses_espn_and_freezes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    now = FIXED_NOW
    target = date(2026, 12, 27)
    client = FakeClient(generic_events(target), now)
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 1, "sports": "soccer"}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["discovery"]["source"] == "espn"
    assert report["discovery"]["directory_leagues"] == 1
    assert not any("403" in warning for warning in report["warnings"])
    assert len(report["predictions"]) == 2
    assert all(row["league"] == "espn:999" and row["history"]["league"] == 42 for row in report["predictions"])
    assert set(load_state(tmp_path / "ledger.json")["fixtures"]) == {"espn:999:2001", "espn:999:2002"}
    second, ok = run(**args)
    assert ok and len(second["predictions"]) == 2
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert len(load_state(tmp_path / "ledger.json")["fixtures"]) == 2


def test_duplicate_espn_fixture_is_not_frozen_twice():
    kickoff = datetime(2026, 12, 27, 15, tzinfo=UTC)
    record = {"league": "espn:999", "fixture_id": "9001", "home": "Alpha FC", "away": "Beta", "kickoff_utc": kickoff.isoformat()}
    fixture = Fixture("espn:999", "9002", "Alpha", "Beta", kickoff.date(), kickoff, "scheduled")
    assert _same_event_match(record, fixture)
    # Same league + teams + SAST day is the same match however far kickoff
    # moved; the next SAST day is a different match (F-3 hardening).
    assert _same_event_match(record, Fixture("espn:999", "9002", "Alpha", "Beta", kickoff.date(), kickoff + timedelta(hours=1), "scheduled"))
    assert not _same_event_match(record, Fixture("espn:999", "9002", "Alpha", "Beta", kickoff.date(), kickoff + timedelta(days=1), "scheduled"))
    duplicate = {"league": "espn:999", "fixture_id": "9002", "home": "Alpha", "away": "Beta", "kickoff_utc": kickoff.isoformat()}
    assert _ticket_unique([duplicate, record]) == [record]


def test_espn_monthly_cap_splits_into_daily_history(monkeypatch):
    class CappedClient:
        def __init__(self):
            self.calls = []
        def get(self, url):
            self.calls.append(url)
            value = parse_qs(urlparse(url).query)["dates"][0]
            events = [{}, {}] if len(value) == 6 else []
            content = json.dumps({"events": events}).encode()
            return Snapshot(url, datetime(2026, 12, 27, tzinfo=UTC), content, hashlib.sha256(content).hexdigest())
    monkeypatch.setattr(espn, "ESPN_LIMIT", 2)
    client = CappedClient()
    data = espn.EspnData()
    league = League("espn:999", "Northland", "espn/999", "espn")
    espn.add_history(data, [], client, [league], datetime(2026, 12, 27, tzinfo=UTC), 1)
    assert data.history_available
    assert any(len(parse_qs(urlparse(url).query)["dates"][0]) == 8 for url in client.calls)


def sport_event(sport, event_id, day, home, away, score=None, *, season_type=2, neutral=False):
    kickoff = datetime.combine(day, time(15), UTC)
    config = {"nba": ("40", "46"), "nfl": ("20", "28"), "nhl": ("7", "7")}[sport]
    return {
        "id": str(event_id), "uid": f"s:{config[0]}~l:{config[1]}~e:{event_id}", "date": kickoff.isoformat().replace("+00:00", "Z"),
        "season": {"type": season_type, "slug": "regular-season" if season_type == 2 else "preseason"},
        "competitions": [{"uid": f"s:{config[0]}~l:{config[1]}~e:{event_id}~c:{event_id}", "date": kickoff.isoformat().replace("+00:00", "Z"), "neutralSite": neutral,
            "status": {"type": {"name": "STATUS_FINAL" if score is not None else "STATUS_SCHEDULED", "state": "post" if score is not None else "pre", "completed": score is not None, "description": "Final/OT" if score is not None else "Scheduled"}},
            "competitors": [
                {"homeAway": "away", "team": {"displayName": away}, "score": {"value": float(score[1]), "displayValue": str(score[1])} if score is not None else "0"},
                {"homeAway": "home", "team": {"displayName": home}, "score": {"value": float(score[0]), "displayValue": str(score[0])} if score is not None else "0"},
            ]}],
    }


def sports_history(sport, target):
    events = []
    for index in range(2, 42):
        day = target - timedelta(days=index)
        home, away = ("Strong", "Weak") if index % 2 else ("Weak", "Strong")
        scores = {"nba": (118, 91), "nfl": (30, 10), "nhl": (4, 2)}[sport]
        score = scores if home == "Strong" else scores[::-1]
        events.append(sport_event(sport, f"{sport}-{index}", day, home, away, score))
    events.append(sport_event(sport, f"{sport}-future", target, "Strong", "Weak"))
    return events


def test_sports_aliases_and_validation():
    assert requested_sports() == ("soccer", "nba", "nfl", "nhl")
    assert requested_sports("basketball,american-football") == ("nba", "nfl")
    assert requested_sports("hockey") == ("nhl",)
    assert requested_sports("soccer,nhl") == ("soccer", "nhl")
    assert requested_sports("football") == ("soccer",)
    with pytest.raises(ValueError, match="unknown sport"):
        requested_sports("rugby")


def test_nba_nfl_parser_handles_points_overtime_ties_and_preseason():
    day = date(2026, 12, 27)
    nba = sport_event("nba", "nba-final", day, "Houston Rockets", "Oklahoma City Thunder", (118, 104))
    assert parse_espn({"events": [nba]}, day, "https://example.test", "nba")[0].score == (118, 104)
    assert parse_espn({"events": [nba]}, day, "https://example.test", "nba")[0].league_id == "nba"
    nba_tie = sport_event("nba", "nba-tie", day, "Houston Rockets", "Oklahoma City Thunder", (104, 104))
    assert parse_espn({"events": [nba_tie]}, day, "https://example.test", "nba")[0].status == "unknown"
    nfl = sport_event("nfl", "nfl-tie", day, "Atlanta Falcons", "Tampa Bay Buccaneers", (20, 20), neutral=True)
    final = parse_espn({"events": [nfl]}, day, "https://example.test", "nfl")[0]
    assert (final.status, final.score, final.neutral_site) == ("finished", (20, 20), True)
    preseason = sport_event("nfl", "nfl-preseason", day, "Atlanta Falcons", "Tampa Bay Buccaneers", (20, 10), season_type=1)
    assert not parse_espn({"events": [preseason]}, day, "https://example.test", "nfl")
    nhl = sport_event("nhl", "nhl-final", day, "Boston Bruins", "Toronto Maple Leafs", (3, 2))
    nhl_final = parse_espn({"events": [nhl]}, day, "https://example.test", "nhl")[0]
    assert (nhl_final.score, nhl_final.league_id, nhl_final.status) == ((3, 2), "nhl", "finished")
    nhl_tie = sport_event("nhl", "nhl-tie", day, "Boston Bruins", "Toronto Maple Leafs", (2, 2))
    assert parse_espn({"events": [nhl_tie]}, day, "https://example.test", "nhl")[0].status == "unknown"


@pytest.mark.parametrize("sport", ["nba", "nfl", "nhl"])
def test_sports_model_is_point_in_time_and_benchmarks_winners(sport):
    target = date(2026, 12, 27)
    history = []
    for event in sports_history(sport, target):
        final = parse_espn({"events": [event]}, target, "https://example.test", sport)[0]
        if final.status == "finished":
            history.append(espn._fixture(final))
    fixture = Fixture(f"espn:{sport}", f"{sport}-future", "Strong", "Weak", target, datetime.combine(target, time(15), UTC), "scheduled")
    value = sports_model.forecast(fixture, history, as_of_day=target - timedelta(days=1))
    assert value is not None and value.league_games == 40
    assert abs(sum(value.probabilities["winner"].values()) - 1) < 1e-9
    for combo in ("winner_total",):
        assert combo in value.probabilities and combo in value.baseline
        assert abs(sum(value.probabilities[combo].values()) - 1) < 1e-9
        assert abs(sum(value.baseline[combo].values()) - 1) < 1e-9
    assert sports_model.pick(value, sport=sport).selection == "home"
    assert sports_model.winner_outcome("home", (110, 90))
    assert not sports_model.winner_outcome("away", (110, 90))
    assert sports_model.benchmark(history, as_of_day=target)["winner"]["n"] > 0


def test_live_explicit_all_sports_writes_human_readable_picks(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    now = FIXED_NOW
    target = date(2026, 12, 27)
    histories = {sport: sports_history(sport, target) for sport in ("nba", "nfl", "nhl")}
    for rows in histories.values():
        # Priced scoreboard odds: an unpriced winner pick at T-9h now waits
        # for a price instead of freezing (see test_price_waiting.py).
        future = next(row for row in rows if row["id"].endswith("-future"))
        future["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -200}}, "away": {"close": {"odds": 170}}}}]
    client = FakeClient(generic_events(target), now, histories)
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 2, "sports": "all"}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["sports"] == ["soccer", "nba", "nfl", "nhl"]
    assert report["model_status"] == {"soccer": "not_proven_optimal", "nba": "experimental_unvalidated", "nfl": "experimental_unvalidated", "nhl": "experimental_unvalidated"}
    assert report["discovery"]["directory_leagues"] == 4
    assert {row["sport"] for row in report["predictions"]} == {"soccer", "nba", "nfl", "nhl"}
    assert len(report["predictions"]) == 5
    assert all(row["model_version"] == sports_model.MODEL_VERSION for row in report["predictions"] if row["sport"] != "soccer")
    assert not any("403" in warning for warning in report["warnings"])
    markdown = (tmp_path / "reports" / "latest.md").read_text()
    assert "Basketball · NBA" in markdown and "American football · NFL" in markdown and "Ice hockey · NHL" in markdown
    assert "experimental" in markdown and "not calibrated or validated" in markdown
    picks_name = f"PICKS_{target}.txt"
    assert picks_name in markdown and "Edge" in markdown and "Match winner: Strong" in markdown
    picks = (tmp_path / "reports" / picks_name).read_text()
    assert "321 SPORTS PICKS" in picks and "Model" in picks and "pp" in picks and "EXPERIMENTAL" in picks
    assert "BASKETBALL · NBA" in picks and "AMERICAN FOOTBALL · NFL" in picks and "ICE HOCKEY · NHL" in picks
    assert "Match winner: Strong" in picks and "single book's ESPN-published prices captured at freeze" in picks
    assert picks_name in (tmp_path / "reports" / "latest.txt").read_text()
    assert not list((tmp_path / "reports").glob("auto_tickets_????-??-??.txt"))
    second, ok = run(**args)
    assert ok and len(second["predictions"]) == 5
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert len(load_state(tmp_path / "ledger.json")["fixtures"]) == 5


def test_soccer_parser_rejects_non_soccer_events_on_global_board():
    day = date(2026, 12, 27)
    soccer = generic_events(day)[0]
    nba = sport_event("nba", "nba-board", day, "Houston Rockets", "Oklahoma City Thunder")
    nhl = sport_event("nhl", "nhl-board", day, "Boston Bruins", "Toronto Maple Leafs")
    stats = {}
    finals = parse_espn({"events": [nba, soccer, nhl]}, day, "https://example.test", stats=stats)
    assert stats["sport_marker_rejected"] == 2
    assert [final.event_id for final in finals] == [str(soccer["id"])] and finals[0].league_id == "999"
    # Markerless soccer payloads keep working for backwards compatibility.
    markerless = copy.deepcopy(soccer)
    markerless["uid"] = ""
    markerless["competitions"][0]["uid"] = ""
    assert len(parse_espn({"events": [markerless]}, day, "https://example.test")) == 1


def test_soccer_parser_drops_generic_club_friendly_label():
    day = date(2026, 12, 27)
    friendly = copy.deepcopy(generic_events(day)[0])
    friendly["competitions"][0]["altGameNote"] = "Club Friendly"
    assert parse_espn({"events": [friendly]}, day, "https://example.test") == []
    assert len(parse_espn({"events": [generic_events(day)[0]]}, day, "https://example.test")) == 1


def test_merge_never_discards_captured_odds_from_a_duplicate_board():
    priced = Fixture("espn:eng.1", "ev1", "Alpha", "Beta", date(2026, 12, 27), None, "scheduled", None, odds={"book": "DraftKings", "home": 1.85, "away": 2.05, "draw": 3.4})
    bare = Fixture("espn:eng.1", "ev1", "Alpha", "Beta", date(2026, 12, 27), None, "scheduled", None)
    current: dict = {}
    espn._merge(current, [priced])
    espn._merge(current, [bare])
    assert current["ev1"].odds == priced.odds
    current = {}
    espn._merge(current, [bare])
    espn._merge(current, [priced])
    assert current["ev1"].odds == priced.odds
    # A fresher odds-bearing copy still wins over the carried-forward one.
    fresher = Fixture("espn:eng.1", "ev1", "Alpha", "Beta", date(2026, 12, 27), None, "scheduled", None, odds={"book": "DraftKings", "home": 1.70, "away": 2.20, "draw": 3.60})
    espn._merge(current, [fresher])
    assert current["ev1"].odds == fresher.odds


def test_top_european_league_slug_boards_are_discovered_once(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    now = FIXED_NOW
    target = date(2026, 12, 27)
    client = FakeClient(generic_events(target), now)
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 1, "sports": "soccer"}
    report, ok = run(**args)
    assert ok, report["errors"]
    for slug in ("eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "uefa.champions"):
        assert any(f"/soccer/{slug}/scoreboard" in url for url in client.calls), slug
    assert report["discovery"]["directory_leagues"] == 1
    assert len(report["predictions"]) == 2


def test_winner_combo_outcome_and_copula():
    assert sports_model.combo_outcome("winner_total", "home & Over 226.5", (120, 110))
    assert not sports_model.combo_outcome("winner_total", "home & Under 226.5", (120, 110))
    assert sports_model.combo_outcome("winner_total", "away & Under 5.5", (2, 3))
    assert sports_model.combo_outcome("winner_total", "draw & Over 43.5", (24, 24))
    assert not sports_model.combo_outcome("winner_total", "home & Over 226.5", (110, 110))
    with pytest.raises(ValueError, match="unknown"):
        sports_model.combo_outcome("winner", "home & Over 226.5", (120, 110))
    # Gaussian copula: independence at rho=0; P(X>0,Y>0) = 1/4 + asin(rho)/(2*pi) at rho=0.3.
    assert sports_model._copula_probability(0.0, None, 0.0, 0.0) == pytest.approx(0.25)
    assert sports_model._copula_probability(0.0, None, 0.3, 0.0) == pytest.approx(0.25 + 0.304693 / (2 * 3.141592653589793), abs=2e-3)


def test_winner_total_reference_line_is_derived_from_history():
    # No hard-coded league constants: the reference line is the
    # recency-weighted mean total floored to .5, computed point-in-time
    # from the same history the total model uses. Same-day rows have
    # weight 1.0, so the mean of 230/218/227 is exactly 225.0 -> 225.5.
    from types import SimpleNamespace

    from factory321.automation.calibration import _valid_selection

    day = date(2026, 12, 1)
    rows = [SimpleNamespace(day=day, score=score) for score in ((120, 110), (110, 108), (115, 112))]
    assert sports_model._reference_total_line(rows, day, "nba") == 225.5
    # Derived labels validate by shape; whole-number lines (push risk)
    # and non-NFL draw combos do not.
    assert _valid_selection("nba", "winner_total", "home & Over 225.5")
    assert _valid_selection("nhl", "winner_total", "away & Under 5.5")
    assert _valid_selection("nfl", "winner_total", "draw & Over 43.5")
    assert not _valid_selection("nba", "winner_total", "home & Over 225")
    assert not _valid_selection("nba", "winner_total", "draw & Over 225.5")
    assert not _valid_selection("nba", "winner_total", "home & Over")


def test_pick_can_return_winner_total_combo():
    probabilities = {
        "winner": {"home": 0.66, "away": 0.34},
        "winner_total": {"home & Over 226.5": 0.55, "away & Over 226.5": 0.08, "home & Under 226.5": 0.11, "away & Under 226.5": 0.26},
    }
    baseline = {
        "winner": {"home": 0.5, "away": 0.5},
        "winner_total": {"home & Over 226.5": 0.30, "away & Over 226.5": 0.20, "home & Under 226.5": 0.20, "away & Under 226.5": 0.30},
    }
    value = Forecast(probabilities, baseline, 118.0, 112.0, 0, 50, 5, 5, 10, 10, probabilities)
    choice = sports_model.pick(value, sport="nba")
    assert choice.market == "winner_total" and choice.selection == "home & Over 226.5"
    assert choice.edge == pytest.approx(0.25)
    from factory321.automation.presentation import _pick_label
    row = {"market": choice.market, "selection": choice.selection, "home": "Strong", "away": "Weak"}
    assert _pick_label(row) == "Strong to win + Over 226.5"


def test_winner_combo_gate_relaxes_only_on_active_calibration():
    observations = [
        Observation("nba", "winner_total", "home & Over 226.5", 0.44, index < 90, f"nba-a-{index}", date(2026, 12, 1), "Strong", "Weak", datetime(2026, 12, 1, tzinfo=UTC))
        for index in range(300)
    ] + [
        Observation("nba", "winner_total", "home & Over 226.5", 0.50, index < 120, f"nba-b-{index}", date(2026, 12, 1), "Strong", "Weak", datetime(2026, 12, 1, tzinfo=UTC))
        for index in range(300)
    ]
    calibration = Calibration.fit(observations, sports=("nba",))
    assert calibration.curve("nba", "winner_total") is not None and calibration.curve("nba", "winner_total").active
    assert sports_model._combo_threshold("nba", "winner_total", None) == 0.45
    assert sports_model._combo_threshold("nba", "winner_total", calibration) == 0.40


def test_each_winner_sport_has_its_own_brain_spec():
    from factory321.automation.sports import SPORTS

    assert set(sports_model.SPECS) == set(SPORTS)
    specs = sports_model.SPECS
    assert len({tuple(vars(spec).values()) for spec in specs.values()}) == 3
    assert specs["nfl"].half_life_days < specs["nba"].half_life_days < specs["nhl"].half_life_days
    assert specs["nfl"].margin_scale > specs["nba"].margin_scale > specs["nhl"].margin_scale
    assert specs["nfl"].rest_elo_per_day == 0.0 < specs["nhl"].rest_elo_per_day < specs["nba"].rest_elo_per_day
    assert specs["nfl"].points_prior > specs["nba"].points_prior == specs["nhl"].points_prior
    assert sports_model.MODEL_VERSION == "winner-model"


def test_dynamic_form_blend_moves_probability_toward_recent_results():
    target = date(2026, 12, 27)
    events = []
    for index in range(20):
        day = target - timedelta(days=100 - 3 * index)
        events.append(sport_event("nba", f"old-{index}", day, "Alpha", "Foe", (91, 118)) if index % 2 else sport_event("nba", f"old-{index}", day, "Foe", "Alpha", (118, 91)))
    for index in range(10):
        day = target - timedelta(days=12 - index)
        events.append(sport_event("nba", f"recent-{index}", day, "Alpha", "Foe", (118, 91)) if index % 2 else sport_event("nba", f"recent-{index}", day, "Foe", "Alpha", (91, 118)))
    history = []
    for event in events:
        final = parse_espn({"events": [event]}, target, "https://example.test", "nba")[0]
        if final.status == "finished":
            history.append(espn._fixture(final))
    fixture = Fixture("espn:nba", "alpha-foe", "Alpha", "Foe", target, datetime.combine(target, time(15), UTC), "scheduled")
    value = sports_model.forecast(fixture, history, as_of_day=target)
    assert value is not None and value.form and value.form["blend_weight"] > 0
    ratings, _ = sports_model._ratings(history, target, "nba")
    home, away = sports_model._team(fixture, "home"), sports_model._team(fixture, "away")
    season_probability = 1 / (1 + 10 ** ((ratings.get(away, 1500.0) - ratings.get(home, 1500.0) - 55.0) / 400))
    assert value.probabilities["winner"]["home"] > season_probability + 0.005


def test_rest_elo_rewards_the_rested_team():
    def game(day, home, away):
        return Fixture("espn:nba", f"g-{day}-{home}", home, away, day, datetime.combine(day, time(15), UTC), "finished", (100, 90))

    reference = date(2026, 12, 27)
    rows = [game(reference - timedelta(days=1), "Alpha", "Gamma"), game(reference - timedelta(days=4), "Beta", "Gamma")]
    assert sports_model._rest_elo(rows, reference, "alpha", "beta", sports_model.SPECS["nba"]) == -8.0
    assert sports_model._rest_elo(rows, reference, "alpha", "beta", sports_model.SPECS["nfl"]) == 0.0


def test_nhl_parser_accepts_dict_shaped_season_type():
    day = date(2026, 12, 27)
    event = sport_event("nhl", "nhl-dict-season", day, "Boston Bruins", "Toronto Maple Leafs", (3, 2))
    event["season"] = {"year": 2026, "type": {"id": "2", "type": "Regular Season", "slug": "regular-season"}}
    stats = {}
    finals = parse_espn({"events": [event]}, day, "https://example.test", "nhl", stats=stats)
    assert finals and finals[0].status == "finished" and "season_rejected" not in stats
    event["season"] = {"year": 2026, "type": {"id": "1", "type": "Preseason", "slug": "preseason"}}
    assert parse_espn({"events": [event]}, day, "https://example.test", "nhl", stats=stats) == []
    assert stats["season_rejected"] == 1


def test_parser_captures_moneyline_odds_variants():
    day = date(2026, 12, 27)
    nba = sport_event("nba", "odds-phased", day, "Boston Celtics", "Miami Heat", (118, 100))
    nba["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -150}, "open": {"odds": -130}}, "away": {"close": {"odds": 130}, "open": {"odds": 110}}}}]
    finals = parse_espn({"events": [nba]}, day, "https://example.test", "nba")
    assert finals[0].odds == {"book": "DraftKings", "home": pytest.approx(1 + 100 / 150), "away": 2.3}
    soccer = copy.deepcopy(generic_events(day)[0])
    soccer["competitions"][0]["odds"] = [{"provider": {"name": "Bet 365"}, "homeTeamOdds": {"odds": {"value": "7/8"}}, "awayTeamOdds": {"odds": {"value": 2.4}}, "drawOdds": {"value": 5.75}}]
    finals = parse_espn({"events": [soccer]}, day, "https://example.test")
    assert finals[0].odds == {"book": "Bet365", "home": pytest.approx(1.875), "away": 2.4, "draw": 5.75}
    # Phased soccer shape: draw is a side, leaves are decimal strings.
    # The American-only conversion read every one of these as missing,
    # which is why soccer legs froze unpriced despite ESPN publishing
    # full DraftKings moneylines on the per-league boards.
    phased_soccer = copy.deepcopy(generic_events(day)[0])
    phased_soccer["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": "1.85"}, "open": {"odds": "1.90"}}, "away": {"close": {"odds": "2.05"}, "open": {"odds": "1.95"}}, "draw": {"close": {"odds": "3.40"}, "open": {"odds": "3.30"}}}}]
    finals = parse_espn({"events": [phased_soccer]}, day, "https://example.test")
    assert finals[0].odds == {"book": "DraftKings", "home": pytest.approx(1.85), "away": pytest.approx(2.05), "draw": pytest.approx(3.40)}
    # An incomplete close phase never mixes with open: the complete
    # open phase prices both sides instead.
    partial = copy.deepcopy(generic_events(day)[0])
    partial["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -150}, "open": {"odds": -130}}, "away": {"open": {"odds": 110}}}}]
    finals = parse_espn({"events": [partial]}, day, "https://example.test")
    assert finals[0].odds == {"book": "DraftKings", "home": pytest.approx(1 + 100 / 130), "away": pytest.approx(2.1)}
    # Leaf format, never magnitude, decides the encoding: a decimal
    # 150.0 longshot must stay 150.0 (magnitude-first read it as
    # American +150 -> 2.5, silently inflating EV past the gate),
    # while signed leaves stay American at any size.
    longshot = copy.deepcopy(generic_events(day)[0])
    longshot["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": 150.0}}, "away": {"close": {"odds": "1.05"}}, "draw": {"close": {"odds": "150.00"}}}}]
    finals = parse_espn({"events": [longshot]}, day, "https://example.test")
    assert finals[0].odds == {"book": "DraftKings", "home": pytest.approx(150.0), "away": pytest.approx(1.05), "draw": pytest.approx(150.0)}
    signed = copy.deepcopy(generic_events(day)[0])
    signed["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": "-150"}}, "away": {"close": {"odds": "+130"}}, "draw": {"close": {"odds": "+300"}}}}]
    finals = parse_espn({"events": [signed]}, day, "https://example.test")
    assert finals[0].odds == {"book": "DraftKings", "home": pytest.approx(1 + 100 / 150), "away": pytest.approx(2.3), "draw": pytest.approx(4.0)}
    plain = sport_event("nba", "odds-none", day, "Boston Celtics", "Miami Heat", (118, 100))
    assert parse_espn({"events": [plain]}, day, "https://example.test", "nba")[0].odds is None


def test_frozen_winner_pick_stamps_freeze_time_odds(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    target = date(2026, 12, 27)
    history = sports_history("nba", target)
    event = next(row for row in history if row["id"] == "nba-future")
    event["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -200}}, "away": {"close": {"odds": 170}}}}]
    client = FakeClient(generic_events(target), FIXED_NOW, {"nba": history})
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=FIXED_NOW, client=client, workers=1, sports="nba")
    assert ok and len(report["predictions"]) == 1
    record = next(iter(json.loads((tmp_path / "ledger.json").read_text())["fixtures"].values()))
    assert record["odds"]["book"] == "DraftKings"
    assert record["odds"]["selection"] == "home"
    assert record["odds"]["decimal"] == pytest.approx(1.5)
    assert record["odds"]["captured_at"]
    picks = next((tmp_path / "reports").glob("PICKS_????-??-??.txt")).read_text()
    assert "@1.500 DraftKings" in picks and "Combined odds: 1.500" in picks


def test_metrics_flat_roi_counts_priced_settled_only():
    def row(result, odds=None):
        record = {"league": "espn:nba", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.7, "baseline": 0.5, "result": result, "model_version": sports_model.MODEL_VERSION}
        if odds is not None:
            record["odds"] = {"decimal": odds}
        return record
    overall = runner._metrics({"fixtures": {"a": row("win", 2.0), "b": row("loss", 2.0), "c": row("win")}})["overall"]
    assert overall["priced_settled"] == 2
    assert overall["flat_roi_units"] == pytest.approx(0.0)
    assert overall["flat_roi_staked"] == 2
    assert overall["flat_roi"] == pytest.approx(0.0)


def test_ticket_stamp_gates_ev_ece_market_and_suspension():
    from types import SimpleNamespace

    class _Curve:
        def __init__(self, active, ece):
            self.active = active
            self.expected_calibration_error = ece

    class _Calibration:
        def __init__(self, curve):
            self._curve = curve

        def curve(self, sport, market):
            return self._curve

    fixture = Fixture("espn:nba", "f1", "Strong", "Weak", date(2026, 12, 29), None, "scheduled", None, odds={"book": "DraftKings", "home": 2.0, "away": 1.8})
    selection = SimpleNamespace(market="winner", selection="home", probability=0.7)
    moment = datetime(2026, 12, 29, 6, tzinfo=UTC)
    good = _Calibration(_Curve(True, 0.02))
    stamp = runner._ticket_stamp(fixture, selection, "nba", moment, good, False)
    assert stamp["qualifies"] and stamp["rule"] == "ticket-standard" and stamp["ev"] == pytest.approx(0.4) and stamp["ece_pp"] == pytest.approx(2.0)
    assert stamp["priced"] is True and stamp["max_per_league"] == 2 and stamp["decimal"] == pytest.approx(2.0)
    assert stamp["derived"] is False
    assert stamp["sport_strength"] is None and stamp["sport_settled"] is None
    strengthened = runner._ticket_stamp(fixture, selection, "nba", moment, good, False, sport_strengths={"nba": {"score": 10.6176, "settled": 17}})
    assert strengthened["sport_strength"] == pytest.approx(10.6176) and strengthened["sport_settled"] == 17
    assert runner._ticket_stamp(fixture, selection, "nhl", moment, good, False, sport_strengths={"nba": {"score": 1.0, "settled": 3}})["sport_strength"] is None
    assert not runner._ticket_stamp(fixture, selection, "nba", moment, _Calibration(_Curve(True, 0.07)), False)["eligible"]
    assert not runner._ticket_stamp(fixture, selection, "nba", moment, _Calibration(_Curve(False, 0.02)), False)["qualifies"]
    suspended = runner._ticket_stamp(fixture, selection, "nba", moment, good, True)
    assert not suspended["qualifies"] and suspended["suspended"]
    early = runner._ticket_stamp(fixture, selection, "nba", datetime(2026, 12, 27, 6, tzinfo=UTC), good, False)
    assert early["rule"] is None and not early["qualifies"]
    combo = SimpleNamespace(market="winner_total", selection="home & Over 226.5", probability=0.7)
    combo_stamp = runner._ticket_stamp(fixture, combo, "nba", moment, good, False)
    assert combo_stamp["priced"] is False and combo_stamp["decimal"] is None and combo_stamp["ev"] is None and not combo_stamp["qualifies"]
    # Double-chance (the majority of soccer picks) has no quoted ESPN
    # price; it is implied by devigging the captured 1x2 moneyline.
    # Implied .5/.333/.333 (book 1.167): 1X devigged cover = .833 -> 1.40.
    soccer_fixture = Fixture("espn:eng.1", "s1", "Strong", "Weak", date(2026, 12, 29), None, "scheduled", None, odds={"book": "DraftKings", "home": 2.0, "away": 3.0, "draw": 3.0})
    dc_selection = SimpleNamespace(market="double_chance", selection="1X", probability=0.80)
    dc_stamp = runner._ticket_stamp(soccer_fixture, dc_selection, "soccer", moment, good, False)
    assert dc_stamp["priced"] is True and dc_stamp["derived"] is True and dc_stamp["eligible"] is True
    assert dc_stamp["decimal"] == pytest.approx(1.4) and dc_stamp["ev"] == pytest.approx(0.12) and dc_stamp["qualifies"] is True
    assert dc_stamp["book"] == "implied from captured 1x2 (DraftKings)"
    assert runner._selection_odds(soccer_fixture, SimpleNamespace(market="double_chance", selection="X2"))["decimal"] == pytest.approx(1.75)
    assert runner._selection_odds(soccer_fixture, SimpleNamespace(market="double_chance", selection="XX")) is None
    # No captured draw -> no devig -> unpriced, never guessed.
    no_draw = Fixture("espn:eng.1", "s2", "Strong", "Weak", date(2026, 12, 29), None, "scheduled", None, odds={"book": "DraftKings", "home": 2.0, "away": 3.0})
    assert not runner._ticket_stamp(no_draw, dc_selection, "soccer", moment, good, False)["priced"]
    bare = Fixture("espn:nba", "f2", "Strong", "Weak", date(2026, 12, 29), None, "scheduled", None, odds=None)
    unpriced_stamp = runner._ticket_stamp(bare, selection, "nba", moment, good, False)
    assert unpriced_stamp["priced"] is False and unpriced_stamp["decimal"] is None and unpriced_stamp["ev"] is None and not unpriced_stamp["eligible"] and not unpriced_stamp["qualifies"]


def test_derive_ticket_ranks_by_ev_caps_and_settles(monkeypatch):
    from factory321.automation.presentation import derive_ticket

    def row(fixture_id, ev, decimal, result):
        return {"league": "espn:nba", "fixture_id": fixture_id, "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": result, "ticket": {"rule": "ticket-standard", "ev": ev, "decimal": decimal, "qualifies": True, "eligible": True, "max_legs": 4}}

    rows = [row("a", 0.10, 2.0, "win"), row("b", 0.30, 1.5, "win"), row("c", 0.20, 2.0, "loss"), row("d", 0.05, 3.0, "win"), row("e", 0.40, 1.4, "win")]
    ticket = derive_ticket(rows)
    assert [leg["fixture_id"] for leg in ticket["legs"]] == ["e", "b", "c", "a"]
    assert ticket["status"] == "lost" and ticket["units"] == -1.0
    won_rows = [row("c", 0.20, 2.0, "win") if item["fixture_id"] == "c" else item for item in rows]
    won = derive_ticket(won_rows)
    assert won["status"] == "won" and won["combined_odds"] == pytest.approx(8.4) and won["units"] == pytest.approx(7.4)
    void_rows = [row("e", 0.40, 1.4, "void") if item["fixture_id"] == "e" else item for item in won_rows]
    voided = derive_ticket(void_rows)
    assert voided["status"] == "won" and voided["combined_odds"] == pytest.approx(6.0)
    assert derive_ticket([row("x", 0.5, 2.0, "win") | {"ticket": {"qualifies": False}}]) is None
    monkeypatch.setattr(runner, "TICKET_RULES", ({"version": "ticket-future", "effective_from": "2026-12-30", "min_ev": 0.99, "max_legs": 1, "max_ece_pp": 0.1, "markets": ()},))
    assert derive_ticket(rows) == ticket


def test_metrics_tickets_suspension_and_eligibility_counts():
    def row(index):
        return {"league": "espn:nba", "fixture_id": f"f{index}", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": "loss", "model_version": sports_model.MODEL_VERSION, "kickoff_utc": f"2026-12-{index + 1:02d}T15:00:00+00:00", "ticket": {"rule": "ticket-standard", "ev": 0.2, "decimal": 2.0, "qualifies": True, "eligible": True, "max_legs": 4}}
    metrics = runner._metrics({"fixtures": {f"f{index}": row(index) for index in range(20)}})
    assert metrics["tickets"]["settled"] == 20
    assert metrics["tickets"]["flat_roi_units"] == pytest.approx(-20.0)
    assert metrics["tickets"]["suspended"] is True
    assert metrics["tickets"]["verdict"] == "insufficient_sample"
    assert metrics["ticket_eligibility"]["nba:winner"] == {"priced": 20, "unpriced": 0, "eligible": 20, "qualified": 20}


def test_derive_ticket_applies_stamped_per_league_cap():
    from factory321.automation.presentation import derive_ticket

    def row(fixture_id, league, ev):
        return {"league": league, "fixture_id": fixture_id, "market": "1x2", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": "win", "ticket": {"rule": "ticket-standard", "ev": ev, "decimal": 2.0, "qualifies": True, "eligible": True, "max_legs": 4, "max_per_league": 2}}

    rows = [row("a", "soccer:eng.2", 0.40), row("b", "soccer:eng.2", 0.30), row("c", "soccer:eng.2", 0.20), row("d", "espn:nba", 0.10)]
    ticket = derive_ticket(rows)
    assert [leg["fixture_id"] for leg in ticket["legs"]] == ["a", "b", "d"]
    assert ticket["league_counts"] == {"soccer:eng.2": 2, "espn:nba": 1}


def test_ticket_suspension_uses_per_ticket_average():
    def row(index, result):
        return {"league": "espn:nba", "fixture_id": f"f{index}", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": result, "model_version": sports_model.MODEL_VERSION, "kickoff_utc": f"2026-12-{index + 1:02d}T15:00:00+00:00", "ticket": {"rule": "ticket-standard", "ev": 0.2, "decimal": 2.0, "qualifies": True, "eligible": True, "max_legs": 4}}

    bad_run = {f"f{index}": row(index, "loss") for index in range(19)} | {"fw": row(19, "win")}
    metrics = runner._metrics({"fixtures": bad_run})
    assert metrics["tickets"]["flat_roi_units"] == pytest.approx(-18.0)
    assert metrics["tickets"]["units_per_settled"] == pytest.approx(-0.9)
    assert metrics["tickets"]["suspended"] is True
    mixed = {f"f{index}": row(index, "loss") for index in range(12)} | {f"w{index}": row(20 + index, "win") for index in range(8)}
    assert runner._metrics({"fixtures": mixed})["tickets"]["suspended"] is False
    short_run = {f"f{index}": row(index, "loss") for index in range(19)}
    assert runner._metrics({"fixtures": short_run})["tickets"]["suspended"] is False


def test_select_final_prefers_exact_event_id_over_duplicate_team_matches():
    from types import SimpleNamespace

    from factory321.automation.runner import _select_final

    def final(event_id, status="finished", score=(1, 2), kickoff=None):
        return SimpleNamespace(event_id=event_id, status=status, score=score, kickoff=kickoff)

    record = {"fixture_id": "401892112", "espn_event_id": None}
    exact = final("401892112")
    duplicate = final("999999999", score=(0, 0))
    # Exact event-ID match wins even when a duplicate team match disagrees.
    assert _select_final(record, [duplicate, exact]) is exact
    # Duplicates agreeing on status/score collapse to one.
    assert _select_final(record, [final("1"), final("2")]) is not None
    # Genuinely disagreeing duplicates with no exact match stay ambiguous.
    assert _select_final(record, [final("1", score=(1, 0)), final("2", score=(0, 1))]) is None
    assert _select_final(record, [exact]) is exact
    assert _select_final(record, []) is None
    # Agreeing duplicates collapse only when they also agree on kickoff —
    # the same match returned twice carries one kickoff (F-10).
    t1 = datetime(2026, 12, 29, 18, 0, tzinfo=UTC)
    t2 = datetime(2026, 12, 29, 21, 0, tzinfo=UTC)
    assert _select_final(record, [final("1", kickoff=t1), final("2", kickoff=t2)]) is None
    assert _select_final(record, [final("1", kickoff=t1), final("2", kickoff=t1)]) is not None


def _factor_fx(fixture_id, home, away, day, score=None, status="finished"):
    return Fixture(league="espn:999", fixture_id=fixture_id, home=home, away=away, day=day,
                   kickoff=datetime(day.year, day.month, day.day, 18, tzinfo=UTC), status=status, score=score)


def _factor_history():
    return [
        _factor_fx("m1", "Alpha", "Beta", date(2026, 12, 18), (2, 0)),
        _factor_fx("m2", "Gamma", "Delta", date(2026, 12, 20), (1, 0)),
        _factor_fx("m3", "Alpha", "Gamma", date(2026, 12, 22), (1, 1)),
        _factor_fx("m4", "Beta", "Delta", date(2026, 12, 24), (3, 0)),
        _factor_fx("m5", "Delta", "Beta", date(2026, 12, 26), (0, 1)),
        _factor_fx("m1", "Alpha", "Beta", date(2026, 12, 18), (9, 9)),  # duplicate id: first wins
        _factor_fx("future", "Alpha", "Beta", date(2026, 12, 30), (5, 0)),  # after kickoff: excluded
        _factor_fx("postponed", "Alpha", "Gamma", date(2026, 12, 27), None, status="postponed"),
    ]


def test_context_stamp_table_form_rest_and_h2h():
    target = _factor_fx("target", "Alpha", "Beta", date(2026, 12, 29), None, status="scheduled")
    stamp = runner._context_stamp(_factor_history(), target, "soccer")
    assert stamp["version"] == 1
    assert stamp["history_finished_games"] == 5 and stamp["league_teams"] == 4 and stamp["max_played"] == 3
    alpha, beta = stamp["home"], stamp["away"]
    # Beta 6pts, Alpha 4pts GD+2, Gamma 4pts GD+1, Delta 0pts.
    assert (alpha["played"], alpha["points"], alpha["position"]) == (2, 4, 2)
    assert (beta["played"], beta["points"], beta["position"]) == (3, 6, 1)
    assert alpha["ppg"] == 2.0 and alpha["ppg_position"] == 2
    assert alpha["season_progress"] == 0.667 and beta["season_progress"] == 1.0
    assert alpha["last5"] == {"games": 2, "points": 4, "won": 1, "drawn": 1, "lost": 0, "goals_for": 3, "goals_against": 1, "results": "WD"}
    assert beta["last5"]["results"] == "LWW" and beta["last5"]["points"] == 6
    assert alpha["streak"] == {"result": "D", "count": 1} and beta["streak"] == {"result": "W", "count": 2}
    assert alpha["venue"] == {"played": 2, "points": 4, "goals_for": 3, "goals_against": 1}
    assert beta["venue"] == {"played": 2, "points": 3, "goals_for": 1, "goals_against": 2}
    # Rest since last played match: the postponed 27th does not shorten it.
    assert alpha["rest_days"] == 7.0 and beta["rest_days"] == 3.0
    assert stamp["h2h"]["meetings"] == 1
    assert stamp["h2h"]["last"] == {"day": "2026-12-18", "home": "Alpha", "away": "Beta", "score": [2, 0]}

    empty = runner._context_stamp([], target, "soccer")
    assert empty["league_teams"] == 0 and empty["home"]["position"] is None and empty["home"]["rest_days"] is None
    assert empty["h2h"]["last"] is None
    us_rows = [_factor_fx("n1", "Alpha", "Beta", date(2026, 12, 20), (110, 100)), _factor_fx("n2", "Beta", "Alpha", date(2026, 12, 26), (105, 90))]
    us = runner._context_stamp(us_rows, target, "nba")
    assert us["home"]["points"] == 1.0 and us["home"]["last5"]["results"] == "WL"

    # Red-team hardening: duplicate identities, naive kickoffs, and rows
    # that cannot be proven pre-kickoff must never corrupt or crash the stamp.
    dup_rows = [_factor_fx("m1", "Alpha", "Beta", date(2026, 12, 18), (2, 0)), _factor_fx("m1-alt", "Alpha", "Beta", date(2026, 12, 18), (2, 0)), _factor_fx("", "Alpha", "Beta", date(2026, 12, 18), (2, 0))]
    dup_stamp = runner._context_stamp(dup_rows, target, "soccer")
    assert dup_stamp["home"]["played"] == 1 and dup_stamp["history_finished_games"] == 1
    naive_row = Fixture(league="espn:999", fixture_id="nv", home="Gamma", away="Delta", day=date(2026, 12, 20),
                        kickoff=datetime(2026, 12, 20, 18, 0), status="finished", score=(1, 0))
    naive_stamp = runner._context_stamp(dup_rows + [naive_row], target, "soccer")
    assert naive_stamp["league_teams"] == 4  # Gamma/Delta counted, no naive/aware crash
    leak_row = Fixture(league="espn:999", fixture_id="leak", home="Gamma", away="Delta", day=date(2026, 12, 29),
                       kickoff=None, status="finished", score=(3, 0))
    leak_stamp = runner._context_stamp(dup_rows + [leak_row], target, "soccer")
    assert leak_stamp["league_teams"] == 2 and leak_stamp["history_finished_games"] == 1
    # Shared ranks: Gamma ties Alpha on PPG (2.0) and points (4) in the window.
    gamma_stamp = runner._context_stamp(_factor_history(), _factor_fx("target2", "Gamma", "Delta", date(2026, 12, 29), None, status="scheduled"), "soccer")
    assert gamma_stamp["home"]["ppg_position"] == 2 and gamma_stamp["home"]["position"] == 3


def test_record_stamps_context_and_metrics_factor_buckets():
    fixture = _factor_fx("target", "Alpha", "Beta", date(2026, 12, 29), None, status="scheduled")
    value = Forecast(probabilities={"1x2": {"1": 0.7, "X": 0.2, "2": 0.1}}, baseline={"1x2": {"1": 0.5, "X": 0.25, "2": 0.25}},
                     expected_home=1.6, expected_away=0.9, rho=0.0, league_games=10, home_venue_games=3, away_venue_games=3, home_total_games=5, away_total_games=5)
    selection = Pick(market="1x2", selection="1", probability=0.7, baseline=0.5, edge=0.2, reasons=["test"], raw_probability=0.68)
    league = League("espn:999", "Test League", "espn/eng.2")
    now = datetime(2026, 12, 29, 10, 0, tzinfo=UTC)
    snapshot = Snapshot("https://site.api.espn.com/test", now, b"{}", "abc123")
    stamped = runner._context_stamp(_factor_history(), fixture, "soccer")
    record = runner._record(fixture, league, selection, value, snapshot, now, context=stamped)
    assert record["context"]["home"]["position"] == 2
    assert runner._record(fixture, league, selection, value, snapshot, now)["context"] == {}

    def manual(home_pos, away_pos, teams, home_rest, away_rest, home_l5, away_l5, progress, h2h):
        def team(pos, rest, l5):
            return {"position": pos, "rest_days": rest, "season_progress": progress, "last5": {"points": l5}}
        return {"league_teams": teams, "home": team(home_pos, home_rest, home_l5), "away": team(away_pos, away_rest, away_l5), "h2h": h2h}

    def settled(result, **overrides):
        row = {"result": result, "league": "espn:999", "sport": "soccer", "market": "1x2", "selection": "1",
               "probability": 0.7, "raw_probability": 0.7, "baseline": 0.5, "edge": 0.15, "home": "Alpha", "away": "Beta",
               "kickoff_utc": "2026-12-29T18:00:00+00:00"}
        row.update(overrides)
        return row

    records = [
        settled("win", odds={"decimal": 1.50}, raw_probability=0.66, context=stamped),
        settled("loss", probability=0.62, raw_probability=0.63, edge=0.08, odds={"decimal": 1.90},
                context=manual(1, 4, 4, 2, 6, 3, 12, 0.9, {"meetings": 1, "last": {"home": "Beta", "away": "Alpha", "score": [2, 0]}})),
        settled("win", sport="nba", market="winner", selection="away", probability=0.85, raw_probability=0.80, edge=0.25, odds={"decimal": 1.10}),
        settled("loss", market="over25", selection="over", probability=0.55, raw_probability=None, edge=0.05),
        settled("win", market="double_chance", selection="X2", probability=0.75, raw_probability=0.75, edge=0.12, odds={"decimal": 2.00},
                context=manual(2, 7, 8, 5, 5, 3, 9, 0.9, {"meetings": 0, "last": None})),
        settled("pending", probability=0.99),
    ]
    metrics = runner._metrics({"fixtures": {f"espn:999:r{i}": row for i, row in enumerate(records)}})
    factors = metrics["factors"]
    assert factors["settled"] == 5

    def bucket(title, label):
        section = next(s for s in factors["sections"] if s["title"] == title)
        return next(b for b in section["buckets"] if b["label"] == label)

    assert bucket("Sport", "soccer")["picks"] == 4 and bucket("Sport", "soccer")["wins"] == 2
    below = bucket("Price vs model", "model below price")
    assert below["picks"] == 1 and below["delta_pp"] == round((1.0 - 0.85) * 100, 1)
    assert bucket("Price vs model", "unpriced")["picks"] == 1
    assert bucket("Calibration adjustment", "calibration >+2pp")["picks"] == 2
    assert bucket("Calibration adjustment", "unknown")["picks"] == 1
    assert bucket("Backed side", "no single backed team")["picks"] == 1
    # The bottom-of-table theory buckets, both directions plus accumulation:
    assert bucket("Motivation mismatch (window quartile)", "opponent in bottom quartile, backed not")["losses"] == 1
    assert bucket("Motivation mismatch (window quartile)", "backed in bottom quartile, opponent not")["wins"] == 1
    assert bucket("Motivation mismatch (window quartile)", "neither in bottom quartile")["picks"] == 1
    assert bucket("Motivation mismatch (window quartile)", "no context stamp")["picks"] == 1
    assert bucket("Motivation mismatch (window quartile)", "no single backed team")["picks"] == 1
    assert bucket("Opponent table position (window)", "bottom quartile")["picks"] == 1
    assert bucket("Table-position gap", "opponent 5+ places higher")["picks"] == 1
    assert bucket("Table-position gap", "within 4 places")["picks"] == 2
    assert bucket("Rest advantage (backed minus opponent)", "over 2")["picks"] == 1
    assert bucket("Rest advantage (backed minus opponent)", "under -2")["picks"] == 1
    assert bucket("Last-5 points advantage (backed minus opponent)", "over 3")["picks"] == 1
    assert bucket("Season progress at freeze (backed)", "late window (0.8+)")["picks"] == 2
    assert bucket("Last head-to-head meeting", "backed won last meeting")["picks"] == 1
    assert bucket("Last head-to-head meeting", "opponent won last meeting")["picks"] == 1
    assert bucket("Last head-to-head meeting", "never met in window")["picks"] == 1
    assert runner._metrics({"fixtures": {}})["factors"]["settled"] == 0
    # A head-to-head record missing team names cannot be oriented safely.
    partial = settled("win", context={"league_teams": 4, "home": {"position": 1}, "away": {"position": 4},
                                      "h2h": {"meetings": 1, "last": {"score": [2, 0]}}})
    partial_factors = runner._factor_buckets([partial])
    h2h_section = next(x for x in partial_factors["sections"] if x["title"] == "Last head-to-head meeting")
    assert [b["label"] for b in h2h_section["buckets"]] == ["no context stamp"]


def test_global_soccer_board_zero_parse_warns_loudly_and_counts_as_coverage_failure():
    target = date(2026, 12, 27)
    intruder = sport_event("nba", "global-intruder", target, "Houston Rockets", "Oklahoma City Thunder")

    class GlobalSaboteur(FakeClient):
        def get(self, url):
            if "/all/scoreboard" in urlparse(url).path:
                content = json.dumps({"events": [intruder]}).encode()
                return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())
            return super().get(url)

    data, _ = espn.discover(GlobalSaboteur(generic_events(target), FIXED_NOW), target, 1, FIXED_NOW, 1, ("soccer",))
    assert any("global soccer scoreboard returned" in warning and "no fixtures parsed" in warning for warning in data.warnings)
    # Loud at the report layer too: a degraded scan must render UNAVAILABLE,
    # never persist a decisive-looking no-pick scan (F-1/F-2).
    assert runner._ticket_coverage({"errors": [], "warnings": data.warnings})

    class EspBoom(FakeClient):
        def get(self, url):
            if "/esp.1/" in urlparse(url).path:
                raise SourceError("esp boom")
            return super().get(url)

    data2, _ = espn.discover(EspBoom(generic_events(target), FIXED_NOW), target, 1, FIXED_NOW, 1, ("soccer",))
    assert data2.warnings.count("esp boom") == 1


def test_same_day_identity_survives_big_shift_and_reschedule_preserves_stamps():
    record = {"league": "espn:999", "home": "Alpha", "away": "Beta", "kickoff_utc": "2026-12-29T15:00:00+00:00",
              "result": "hold", "hold_reason": "duplicate matching fixtures", "freeze_before_minutes": 60,
              "freeze_deadline_utc": "2026-12-29T14:00:00Z", "freeze_deadline_sast": "2026-12-29 16:00 SAST"}
    moved = _factor_fx("9999", "Alpha", "Beta", date(2026, 12, 29), None, status="scheduled")  # 18:00Z, new ID
    assert runner._same_event_match(record, moved)
    runner._schedule_update(record, moved, datetime(2026, 12, 29, 10, 0, tzinfo=UTC))
    assert record["result"] == "pending" and "hold_reason" not in record
    previous = record["schedule_changes"][0]["previous"]
    assert previous["freeze_deadline_utc"] == "2026-12-29T14:00:00Z"
    assert previous["result"] == "hold" and previous["hold_reason"] == "duplicate matching fixtures"


def test_auto_ticket_combined_odds_without_tickets_is_labelled_not_a_ticket():
    from factory321.automation.presentation import _auto_ticket

    def row(fixture_id, decimal):
        return {"league": "espn:999", "league_name": "Test", "fixture_id": fixture_id, "sport": "soccer", "market": "1x2", "selection": "1",
                "home": f"{fixture_id} Home", "away": f"{fixture_id} Away", "probability": 0.6, "baseline": 0.5, "edge": 0.1,
                "result": "pending", "kickoff_utc": "2026-12-29T18:00:00+00:00", "issued_at": "2026-12-29T08:00:00+00:00",
                "odds": {"decimal": decimal, "book": "DraftKings"},
                "ticket": {"rule": "ticket-standard", "priced": True, "decimal": decimal, "ev": -0.1, "eligible": False, "qualifies": False, "suspended": False, "max_legs": 4, "max_per_league": 2, "max_tickets": 4}}

    report = {"action": "auto", "sports": ["soccer"], "league_filter": "all", "as_of": "2026-12-29T08:00:00+00:00", "no_predictions": [], "warnings": [], "errors": []}
    text = _auto_ticket([row("a", 2.0), row("b", 3.0)], date(2026, 12, 29), report)
    assert "Combined odds: 6.000" in text and "not a ticket" in text


def test_predecessor_model_labels_retained_as_prior_evidence(tmp_path):
    def record(league, fixture_id, market, selection, model_version, issuance=None, **extra):
        row = {"league": league, "fixture_id": fixture_id, "home": "Alpha", "away": "Beta",
               "kickoff_utc": "2026-12-27T15:00:00+00:00", "market": market, "selection": selection,
               "probability": 0.6, "baseline": 0.5, "result": "win", "model_version": model_version}
        if issuance is not None:
            row["model_version_at_issuance"] = issuance
        row.update(extra)
        return row

    fixtures = {
        # Issued under predecessor labels: retained as published evidence,
        # issuance stamped with the predecessor label, never re-attributed
        # to the current model. (Soccer predecessors also need their form
        # and selection evidence to survive the prior-model gate.)
        "espn:999:s1": record("espn:999", "s1", "1x2", "1", "soccer-dynamic", form={}, selection_evidence={}),
        "espn:nba:w1": record("espn:nba", "w1", "winner", "home", "espn-winner"),
        # Current labels with predecessor issuance: stay non-current.
        "espn:999:s2": record("espn:999", "s2", "1x2", "1", "soccer-model", issuance="soccer-dynamic"),
        "espn:nba:w2": record("espn:nba", "w2", "winner", "home", "winner-model", issuance="espn-winner"),
    }
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"schema_version": runner.STATE_VERSION, "fixtures": fixtures}))
    loaded = load_state(path)["fixtures"]
    assert loaded["espn:999:s1"]["model_version"] == "soccer-model"
    assert loaded["espn:999:s1"]["model_version_at_issuance"] == "soccer-dynamic"
    assert loaded["espn:nba:w1"]["model_version"] == "winner-model"
    assert loaded["espn:nba:w1"]["model_version_at_issuance"] == "espn-winner"
    assert not _is_current_model(loaded["espn:999:s1"]) and not _is_current_model(loaded["espn:nba:w1"])
    assert not _is_current_model(loaded["espn:999:s2"]) and not _is_current_model(loaded["espn:nba:w2"])


def test_ticket_eligibility_counts_unpriced_attempts():
    def row(index):
        return {"league": "espn:nba", "fixture_id": f"f{index}", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": "pending", "model_version": sports_model.MODEL_VERSION, "kickoff_utc": f"2026-12-{index + 1:02d}T15:00:00+00:00", "ticket": {"rule": "ticket-standard", "priced": False, "decimal": None, "ev": None, "eligible": False, "qualifies": False, "max_legs": 4}}

    metrics = runner._metrics({"fixtures": {f"f{index}": row(index) for index in range(3)}})
    assert metrics["ticket_eligibility"]["nba:winner"] == {"priced": 0, "unpriced": 3, "eligible": 0, "qualified": 0}


def test_ticket_stamp_on_air_and_none_today_line(tmp_path, monkeypatch):
    class _Dec29DateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            moment = datetime(2026, 12, 29, 6, tzinfo=UTC)
            return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)

    monkeypatch.setattr(runner, "datetime", _Dec29DateTime)
    target = date(2026, 12, 29)
    now29 = datetime(2026, 12, 29, 6, tzinfo=UTC)
    history = sports_history("nba", target)
    event = next(item for item in history if item["id"] == "nba-future")
    event["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -200}}, "away": {"close": {"odds": 170}}}}]
    client = FakeClient(generic_events(target), now29, {"nba": history})
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=now29, client=client, workers=1, sports="nba")
    assert ok and len(report["predictions"]) == 1
    record = next(iter(json.loads((tmp_path / "ledger.json").read_text())["fixtures"].values()))
    stamp = record["ticket"]
    assert stamp["rule"] == "ticket-standard" and stamp["effective_from"] == "2026-12-29" and stamp["max_tickets"] == 4
    assert stamp["ev"] > 0.05 and stamp["decimal"] == pytest.approx(1.5)
    picks = next((tmp_path / "reports").glob("PICKS_????-??-??.txt")).read_text()
    if stamp["qualifies"]:
        assert "TICKET (ticket-standard): 1 leg" in picks
    else:
        assert "TICKET: none today" in picks
    assert (tmp_path / "reports" / "PICKS_2026-12-29_TICKET.txt").exists()


def test_ticket_none_line_counts_qualified_pool_cover_unreachable():
    # Regression (structural audit F-07): when qualified legs exist but the
    # pool cannot reach the cover floor within caps, the none line must say
    # so — it previously hardcoded "0 qualified; no leg cleared the gate",
    # contradicting the gate census computed from the same stamps.
    from factory321.automation.presentation import _draft_none_line, _ticket_headlines

    def row(fixture_id, league, decimal):
        return {"league": league, "fixture_id": fixture_id, "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": 0.8, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-hitrate", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.1, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "min_probability": 0.65, "cover_multiple": 2.5, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    rows = [row("a", "espn:3914", 1.21), row("b", "espn:3915", 1.25), row("c", "espn:3916", 1.16)]
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []  # best 3-leg product 1.754x < 2.5 floor
    assert "3 qualified" in headlines[0] and "0 qualified" not in headlines[0]
    assert "cannot reach the 2.5× cover floor" in headlines[0]
    assert "max achievable 1.754×" in headlines[0]
    draft = _draft_none_line(rows)
    assert draft is not None and "3 qualified" in draft and "cannot reach" in draft


def test_cover_diagnostic_pools_qualified_legs_only():
    # Regression: _cover_diagnostic must pool the same legs derivation
    # sees (qualifies + stamped EV), not the wider eligible pool. With
    # an eligible-but-unqualified long-priced leg present, the old
    # eligible pooling reported "max achievable 2.880×" (and claimed
    # the pool could not reach a floor it appeared to clear) while the
    # qualified pool reaches only 1.500×.
    from factory321.automation.presentation import _cover_diagnostic, _ticket_headlines

    def row(fixture_id, league, decimal, qualifies):
        return {"league": league, "fixture_id": fixture_id, "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": 0.8 if qualifies else 0.6, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-hitrate", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.1, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": qualifies, "min_probability": 0.65, "cover_multiple": 2.5, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    rows = [row("a", "espn:3914", 1.20, True), row("b", "espn:3915", 1.25, True), row("c", "espn:3916", 2.40, False)]
    best, cover, anchors, fillers, min_anchors = _cover_diagnostic(rows)
    assert cover == 2.5 and best == pytest.approx(1.50)
    # Legacy hit-rate qualifiers count as anchors (no anchor field stamped);
    # no min_anchors stamps on the day, so the figure is unconstrained.
    assert (anchors, fillers, min_anchors) == (2, 0, 0)
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []
    assert "2 qualified" in headlines[0]
    assert "cannot reach the 2.5× cover floor" in headlines[0]
    assert "max achievable 1.500×" in headlines[0]


def test_hitrate_builder_finds_best_ev_subset_when_greedy_would_strand():
    # Money-first derivation: the old probability-first greedy stranded
    # this pool (top-4 by probability are the 1.21 legs:
    # 1.21^4 ≈ 2.14× < floor). The best-EV subset search must instead
    # build the cover-reaching ticket with the best EV multiple.
    from factory321.automation.presentation import _ticket_headlines

    def row(index, decimal):
        return {"league": f"espn:{3914 + index}", "fixture_id": f"f{index}", "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": 0.99 - index * 0.01, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-hitrate", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.1, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "min_probability": 0.65, "cover_multiple": 2.5, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    rows = [row(0, 1.21), row(1, 1.21), row(2, 1.21), row(3, 1.21), row(4, 2.00), row(5, 2.00)]
    headlines, tickets = _ticket_headlines(rows)
    assert len(tickets) == 1
    assert {leg["fixture_id"] for leg in tickets[0]["legs"]} == {"f0", "f1", "f4", "f5"}
    assert tickets[0]["combined_odds"] == pytest.approx(1.21 * 1.21 * 2.00 * 2.00)
    assert tickets[0]["ev"] == pytest.approx(0.99 * 0.98 * 0.95 * 0.94 * (1.21 * 1.21 * 2.00 * 2.00) - 1)
    # The diagnostic's reachable-but-unbuilt branch remains for pools no
    # ticket may be taken from (stamped max_tickets=0): it must not claim
    # the pool cannot reach the floor.
    capped = [{**item, "ticket": {**item["ticket"], "max_tickets": 0}} for item in rows]
    headlines, tickets = _ticket_headlines(capped)
    assert tickets == []
    assert "cannot reach" not in headlines[0]
    assert "no ticket was built" in headlines[0]


def _cover_row(fixture_id, league, decimal, probability, *, anchor):
    return {"league": league, "fixture_id": fixture_id, "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": probability, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-hitrate-cover", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.1, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "min_probability": 0.65, "filler_min_probability": 0.55, "min_anchors": 3, "anchor": anchor, "cover_multiple": 2.5, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}


def test_cover_ticket_issues_with_three_anchors_and_a_filler():
    # The observed failure mode: three 65%+ legs at ~1.25 only multiply to
    # ~1.95x; one filler leg at the 55% tier tops the ticket over the floor.
    from factory321.automation.presentation import _ticket_headlines

    rows = [
        _cover_row("a1", "espn:1", 1.25, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.25, 0.78, anchor=True),
        _cover_row("a3", "espn:3", 1.25, 0.75, anchor=True),
        _cover_row("f1", "espn:4", 1.60, 0.60, anchor=False),
    ]
    _headlines, tickets = _ticket_headlines(rows)
    assert len(tickets) == 1
    assert {leg["fixture_id"] for leg in tickets[0]["legs"]} == {"a1", "a2", "a3", "f1"}
    assert tickets[0]["combined_odds"] == pytest.approx(1.25 ** 3 * 1.60)
    assert tickets[0]["rule"] == "ticket-hitrate-cover"


def test_cover_ticket_refused_below_three_anchors():
    # A pool reaching the floor on two anchors plus fillers must not issue:
    # the anchor count is a hard spine, not a scoring preference.
    from factory321.automation.presentation import _ticket_headlines

    rows = [
        _cover_row("a1", "espn:1", 1.30, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.30, 0.78, anchor=True),
        _cover_row("f1", "espn:3", 1.50, 0.60, anchor=False),
        _cover_row("f2", "espn:4", 1.50, 0.58, anchor=False),
    ]
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []  # unconstrained product 3.80x, but only 2 anchors
    assert "(2 anchor, 2 filler)" in headlines[0]
    assert "only 2 anchor leg(s)" in headlines[0] and "cover tickets need at least 3" in headlines[0]


def test_cover_floor_line_reports_tiers_and_constrained_maximum():
    from factory321.automation.presentation import _cover_diagnostic, _ticket_headlines

    rows = [
        _cover_row("a1", "espn:1", 1.21, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.21, 0.78, anchor=True),
        _cover_row("a3", "espn:3", 1.21, 0.75, anchor=True),
        _cover_row("f1", "espn:4", 1.21, 0.60, anchor=False),
    ]
    best, cover, anchors, fillers, min_anchors = _cover_diagnostic(rows)
    assert (anchors, fillers, min_anchors) == (3, 1, 3)
    assert cover == 2.5 and best == pytest.approx(1.21 ** 4)
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []
    assert "(3 anchor, 1 filler)" in headlines[0]
    assert "cannot reach the 2.5× cover floor within caps with at least 3 anchor legs" in headlines[0]
    assert "max achievable 2.144×" in headlines[0]


def test_cover_constraint_binds_before_the_ev_objective():
    # Unconstrained, the best-EV cover subset is {a1, a2, b1, b2} (two
    # anchors); with the anchor spine enforced the builder must take the
    # third anchor instead of the second filler.
    from factory321.automation.presentation import _ticket_headlines

    rows = [
        _cover_row("a1", "espn:1", 1.30, 0.90, anchor=True),
        _cover_row("a2", "espn:2", 1.30, 0.90, anchor=True),
        _cover_row("a3", "espn:3", 1.15, 0.66, anchor=True),
        _cover_row("b1", "espn:4", 1.90, 0.64, anchor=False),
        _cover_row("b2", "espn:5", 1.90, 0.64, anchor=False),
    ]
    _headlines, tickets = _ticket_headlines(rows)
    assert len(tickets) == 1
    assert {leg["fixture_id"] for leg in tickets[0]["legs"]} == {"a1", "a2", "a3", "b1"}
    assert tickets[0]["combined_odds"] == pytest.approx(1.30 * 1.30 * 1.15 * 1.90, abs=1e-3)


def test_cover_mixed_legacy_hitrate_legs_count_as_anchors():
    # Stamps frozen under plain ticket-hitrate carry no anchor field;
    # their qualifies already meant >= 65%, so they satisfy min_anchors
    # on a mixed day and the ticket takes the cover rule's label.
    from factory321.automation.presentation import _ticket_headlines

    def legacy_hitrate(fixture_id, league, decimal, probability):
        return {"league": league, "fixture_id": fixture_id, "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": probability, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-hitrate", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.1, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "min_probability": 0.65, "cover_multiple": 2.5, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    rows = [
        legacy_hitrate("l1", "espn:1", 1.25, 0.80),
        legacy_hitrate("l2", "espn:2", 1.25, 0.78),
        _cover_row("a3", "espn:3", 1.25, 0.75, anchor=True),
        _cover_row("f1", "espn:4", 1.30, 0.60, anchor=False),
    ]
    _headlines, tickets = _ticket_headlines(rows)
    assert len(tickets) == 1
    assert {leg["fixture_id"] for leg in tickets[0]["legs"]} == {"l1", "l2", "a3", "f1"}
    assert tickets[0]["rule"] == "ticket-hitrate-cover"


def test_cover_standard_era_legs_never_count_as_anchors():
    # EV-rule stamps qualified on EV at unknown probability; they may sit
    # in the pool but can never anchor a cover ticket.
    from factory321.automation.presentation import _ticket_headlines

    def standard(fixture_id, league, decimal):
        return {"league": league, "fixture_id": fixture_id, "sport": "soccer", "market": "double_chance", "selection": "1X", "home": "Alpha", "away": "Beta", "probability": 0.80, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-31T20:00:00+00:00", "ticket": {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": 0.3, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "min_ev": 0.05, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    rows = [
        _cover_row("a1", "espn:1", 1.30, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.30, 0.78, anchor=True),
        standard("s1", "espn:3", 1.60),
        standard("s2", "espn:4", 1.60),
    ]
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []  # product 4.33x, but the standard legs are not anchors
    assert "only 2 anchor leg(s)" in headlines[0]


def test_cover_no_legal_subset_when_caps_block_the_anchor_minimum():
    # Three anchors in one league capped at two per ticket: no legal
    # subset exists, so the none line must not invent a 1.000x maximum.
    from factory321.automation.presentation import _cover_diagnostic, _ticket_headlines

    rows = [
        _cover_row("n1", "espn:nba", 1.25, 0.80, anchor=True),
        _cover_row("n2", "espn:nba", 1.25, 0.78, anchor=True),
        _cover_row("n3", "espn:nba", 1.25, 0.75, anchor=True),
        _cover_row("f1", "espn:23", 1.90, 0.60, anchor=False),
    ]
    best, _cover, anchors, fillers, min_anchors = _cover_diagnostic(rows)
    assert best is None and (anchors, fillers, min_anchors) == (3, 1, 3)
    headlines, tickets = _ticket_headlines(rows)
    assert tickets == []
    assert "no subset within the caps carries at least 3 anchor legs" in headlines[0]
    assert "max achievable 1.000" not in headlines[0]


def test_cover_gate_text_and_census_name_the_tiers():
    from factory321.automation.presentation import _stamped_gate_text, ticket_document

    rows = [
        _cover_row("a1", "espn:1", 1.25, 0.80, anchor=True),
        _cover_row("a2", "espn:2", 1.25, 0.78, anchor=True),
        _cover_row("f1", "espn:3", 1.60, 0.60, anchor=False),
    ]
    gate_text = _stamped_gate_text(rows)
    assert "at least 3 legs model probability >= 65%" in gate_text
    assert "other legs >= 55%" in gate_text and "ticket combined odds >= 2.5x" in gate_text
    document = ticket_document(rows, date(2026, 12, 31))
    assert "1 filler-eligible" in document
    # Legacy hit-rate days keep the pre-cover census and gate wording.
    legacy = [{**row, "ticket": {key: value for key, value in row["ticket"].items() if key not in ("anchor", "filler_min_probability", "min_anchors")}} for row in rows]
    for row in legacy:
        row["ticket"]["rule"] = "ticket-hitrate"
    legacy_document = ticket_document(legacy, date(2026, 12, 31))
    assert "filler-eligible" not in legacy_document
    assert "model probability >= 65%" in _stamped_gate_text(legacy)


def test_ticket_document_renders_legs_result_and_gate_variants():
    from factory321.automation.presentation import ticket_document

    def row(fixture_id, home, away, ev, decimal, result, kickoff):
        return {"league": "espn:nba", "league_name": "NBA", "fixture_id": fixture_id, "sport": "nba", "market": "winner", "selection": "home", "home": home, "away": away, "probability": 0.6, "baseline": 0.5, "result": result, "kickoff_utc": kickoff, "issued_at": "2026-12-29T06:00:00+00:00", "ticket": {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "suspended": False}}

    day = date(2026, 12, 29)
    rows = [row("a", "Alpha", "Beta", 0.30, 2.0, "win", "2026-12-29T20:00:00+00:00"), row("b", "Gamma", "Delta", 0.10, 1.5, "pending", "2026-12-29T22:00:00+00:00")]
    document = ticket_document(rows, day)
    assert "321 AUTO TICKET" in document and "TICKET (ticket-standard): 2 legs" in document
    assert "@2.000 (DraftKings)" in document and "Alpha vs Beta" in document
    assert "Result: OPEN" in document
    assert "2 priced · 0 unpriced · 2 eligible · 2 qualified" in document
    assert "leg gate: priced moneyline (winner/1x2 or derived double-chance)" in document
    won_rows = [row("b", "Gamma", "Delta", 0.10, 1.5, "win", "2026-12-29T22:00:00+00:00") if item["fixture_id"] == "b" else item for item in rows]
    assert "Result: WON · +2.000u" in ticket_document(won_rows, day)
    unpriced = [dict(item, ticket={**item["ticket"], "priced": False, "decimal": None, "ev": None, "eligible": False, "qualifies": False}) for item in rows]
    assert "no price captured" in ticket_document(unpriced, day)
    unstamped = [{key: value for key, value in item.items() if key != "ticket"} for item in rows]
    assert "no ticket stamps" in ticket_document(unstamped, day)
    non_moneyline = [dict(item, market="double_chance", ticket={**item["ticket"], "priced": False, "decimal": None, "ev": None, "eligible": False, "qualifies": False}) for item in rows]
    document = ticket_document(non_moneyline, day)
    assert "unpriced (double_chance with no captured moneyline to price or derive from)" in document
    assert "odds feed returned no moneyline" not in document


def test_ticket_document_shows_draft_ticket_before_freeze():
    from factory321.automation.presentation import ticket_document

    def stamp(ev, decimal, qualifies):
        return {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": qualifies, "max_legs": 4, "max_per_league": 2, "suspended": False}

    def provisional(fixture_id, home, away, kickoff, ev=0.30, decimal=2.0, qualifies=True):
        return {"league": "espn:nba", "league_name": "NBA", "fixture_id": fixture_id, "sport": "nba", "market": "winner", "selection": "home", "home": home, "away": away, "probability": 0.6, "baseline": 0.5, "result": "pending", "kickoff_utc": kickoff, "day": "2026-12-29", "provisional": True, "ticket": stamp(ev, decimal, qualifies)}

    day = date(2026, 12, 29)
    report = {"as_of": "2026-12-29T05:00:00+00:00", "no_predictions": [provisional("a", "Alpha", "Beta", "2026-12-29T20:00:00+00:00")]}
    document = ticket_document([], day, {"status": "no_picks"}, report)
    assert "DRAFT TICKET (ticket-standard)" in document
    assert "TICKET (DRAFT ticket-standard): 1 leg" in document
    assert "PROVISIONAL (not frozen)" in document and "@2.000 (DraftKings)" in document
    assert "Only frozen stamps settle; a draft never settles" in document
    assert "no frozen picks for this date (no qualifying" not in document
    assert "unavailable — no frozen picks recorded" not in document
    frozen = {**provisional("b", "Gamma", "Delta", "2026-12-29T18:00:00+00:00"), "issued_at": "2026-12-29T04:00:00+00:00"}
    del frozen["provisional"]
    mixed = ticket_document([frozen], day, None, report)
    assert "TICKET (ticket-standard): 1 leg" in mixed and "TICKET (DRAFT ticket-standard): 2 legs" in mixed
    draft_lines = [line for line in mixed.splitlines() if line.startswith("TICKET (DRAFT ticket-standard): 2 legs")]
    assert draft_lines and "EV not shown (draft)" in draft_lines[0] and "EV +" not in draft_lines[0]
    none_report = {"as_of": "2026-12-29T05:00:00+00:00", "no_predictions": [provisional("c", "Epsilon", "Zeta", "2026-12-29T22:00:00+00:00", ev=0.01, decimal=1.5, qualifies=False)]}
    document = ticket_document([], day, {"status": "no_picks"}, none_report)
    assert "TICKET (DRAFT): none yet" in document and "LEGS (draft" not in document


def test_derive_tickets_partitions_overflow_only():
    from factory321.automation.presentation import derive_ticket, derive_tickets

    def row(index, league, ev, max_tickets=4):
        stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": 2.0, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "suspended": False}
        if max_tickets is not None:
            stamp["max_tickets"] = max_tickets
        return {"league": league, "fixture_id": f"f{index}", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": "pending", "kickoff_utc": "2026-12-29T20:00:00+00:00", "ticket": stamp}

    leagues = ["espn:nba"] * 3 + ["espn:nhl"] * 2 + ["espn:nfl"] * 2 + ["espn:eng.2"] * 2
    rows = [row(index, league, 0.9 - index * 0.05) for index, league in enumerate(leagues)]
    tickets = derive_tickets(rows)
    # Per-ticket cap 2/league: ticket 1 takes NBAx2+NHLx2, ticket 2 the
    # overflowed NBA leg + NFLx2 + one Championship leg, ticket 3 the rest.
    assert [len(ticket["legs"]) for ticket in tickets] == [4, 4, 1]
    assert [ticket["index"] for ticket in tickets] == [1, 2, 3]
    assert derive_ticket(rows) == tickets[0]
    assert sum(len(ticket["legs"]) for ticket in tickets) == 9
    # Legacy stamps without max_tickets derive exactly one ticket, as before.
    legacy = [row(index, league, 0.9 - index * 0.05, max_tickets=None) for index, league in enumerate(leagues)]
    assert len(derive_tickets(legacy)) == 1 and len(derive_tickets(legacy)[0]["legs"]) == 4
    # The day cap binds at four overflow tickets regardless of pool size.
    many = [row(index, f"espn:league{index}", 0.5) for index in range(20)]
    capped = derive_tickets(many)
    assert len(capped) == 4 and sum(len(ticket["legs"]) for ticket in capped) == 16
    # Mixed-rule day: caps are the most restrictive stamped values across
    # ALL legs, never the top-EV leg's alone (F-4).
    mixed = [row(0, "espn:nba", 0.9), row(1, "espn:nhl", 0.8), row(2, "espn:nfl", 0.7)]
    for item in mixed[1:]:
        item["ticket"].update({"rule": "ticket-strict", "max_legs": 2, "max_per_league": 1, "max_tickets": 1})
    mixed_tickets = derive_tickets(mixed)
    assert len(mixed_tickets) == 1 and len(mixed_tickets[0]["legs"]) == 2


def test_sport_strengths_shrink_small_samples_and_skip_unsettled():
    def row(sport, result, probability):
        return {"sport": sport, "result": result, "probability": probability}

    fixtures = {}
    for index in range(17):
        fixtures[f"nba{index}"] = row("nba", "win" if index < 14 else "loss", 0.655)
    for index in range(45):
        fixtures[f"soccer{index}"] = row("soccer", "win" if index < 33 else "loss", 0.721)
    fixtures["nhl0"] = row("nhl", "win", 0.621)
    fixtures["nhl1"] = row("nhl", "loss", 0.621)
    fixtures["nfl0"] = row("nfl", "win", 0.681)
    fixtures["pending"] = row("nba", "pending", 0.9)
    fixtures["noprob"] = {"sport": "nba", "result": "win"}
    strengths = runner._sport_strengths({"fixtures": fixtures})
    # Raw deltas: NFL +31.9pp (n=1) > NBA +16.9pp (n=17) > soccer +1.2pp
    # (n=45) > NHL -12.1pp (n=2). Shrinkage keeps the one-pick sport from
    # outranking the established one.
    assert strengths["nba"]["settled"] == 17 and strengths["nba"]["score"] == pytest.approx(10.6, abs=0.1)
    assert strengths["nba"]["score"] > strengths["nfl"]["score"] > strengths["soccer"]["score"] > strengths["nhl"]["score"]
    assert strengths["nhl"]["score"] < 0 and strengths["nfl"]["settled"] == 1
    assert runner._sport_strengths({"fixtures": {}}) == {}
    assert runner._sport_strengths({}) == {}


def test_first_ticket_is_strongest_sport_only_and_legacy_stamps_stay_mixed():
    from factory321.automation.presentation import derive_tickets

    def row(fixture_id, sport, league, ev, strength=None):
        stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": 2.0, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}
        if strength is not None:
            stamp["sport_strength"] = strength
        return {"league": league, "sport": sport, "fixture_id": fixture_id, "market": "winner", "selection": "home", "probability": 0.62, "result": "win", "ticket": stamp}

    def legs(tickets):
        return [[leg["fixture_id"] for leg in ticket["legs"]] for ticket in tickets]

    # The first ticket's shape: two NBA legs (strongest settled sport)
    # diluted by an NHL leg (deeply negative sport) on raw EV alone.
    stamped = [row("lakers", "nba", "espn:nba", 0.396, 10.6176), row("ducks", "nhl", "espn:nhl", 0.154, -2.0078), row("mavs", "nba", "espn:nba", 0.262, 10.6176)]
    tickets = derive_tickets(stamped)
    assert legs(tickets) == [["lakers", "mavs"], ["ducks"]]
    assert [ticket["strategy"] for ticket in tickets] == ["anchor", "builder"]
    assert tickets[0]["status"] == "won"
    # Stamped sport strength outranks raw EV across sports.
    upset = [row("wild", "nhl", "espn:nhl", 0.90, -2.0), row("steady", "soccer", "espn:eng.2", 0.06, 1.0311)]
    assert legs(derive_tickets(upset)) == [["steady"], ["wild"]]
    # An unstamped leg on a stamped day ranks below every stamped sport.
    transitional = [row("old", "nhl", "espn:nhl", 0.90), row("new", "nba", "espn:nba", 0.06, 1.0)]
    assert legs(derive_tickets(transitional)) == [["new"], ["old"]]
    # Legacy stamps (no sport_strength) reproduce the mixed EV ticket
    # exactly as frozen — historical derivation never changes.
    legacy = [row("lakers", "nba", "espn:nba", 0.396), row("ducks", "nhl", "espn:nhl", 0.154), row("mavs", "nba", "espn:nba", 0.262)]
    legacy_tickets = derive_tickets(legacy)
    assert len(legacy_tickets) == 1 and legs(legacy_tickets) == [["lakers", "mavs", "ducks"]]
    assert legacy_tickets[0]["strategy"] == "legacy"


def test_ticket_slots_use_distinct_strategies_on_stamped_days():
    from factory321.automation.presentation import derive_tickets

    def row(fixture_id, sport, league, ev, strength=None, decimal=2.0):
        stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}
        if strength is not None:
            stamp["sport_strength"] = strength
        return {"league": league, "sport": sport, "fixture_id": fixture_id, "market": "winner", "selection": "home", "probability": 0.62, "result": "pending", "ticket": stamp}

    def legs(tickets):
        return [[leg["fixture_id"] for leg in ticket["legs"]] for ticket in tickets]

    def strategies(tickets):
        return [ticket["strategy"] for ticket in tickets]

    # Slot 1 (anchor) keeps the strongest sport's core chunk; slot 2
    # (builder) compounds the best remaining EVs across sports into a
    # fuller ticket; slot 3 (price) takes the longest-priced legs left.
    # Same gate, same stamped caps — strategies partition qualifiers.
    soccer = [row(f"s{index}", "soccer", f"eng.{index // 2}", 0.30 - index * 0.01, 1.0311) for index in range(6)]
    nhl = [row(f"h{index}", "nhl", "espn:nhl", 0.09 - index * 0.01, -2.0078) for index in range(2)]
    tickets = derive_tickets(soccer + nhl)
    assert legs(tickets) == [["s0", "s1"], ["s2", "s3", "s4", "s5"], ["h0", "h1"]]
    assert strategies(tickets) == ["anchor", "builder", "price"]
    # Winner sports are single-league: the anchor chunk is the per-league
    # cap itself, so NBA anchors at 2 legs and the builder fills the rest.
    nba = [row(f"n{index}", "nba", "espn:nba", 0.30 - index * 0.01, 10.6176) for index in range(4)]
    nba_tickets = derive_tickets(nba)
    assert legs(nba_tickets) == [["n0", "n1"], ["n2", "n3"]]
    assert strategies(nba_tickets) == ["anchor", "builder"]
    # The stamped max_tickets cap still binds the slot count, but the
    # builder/price slots absorb pool overflow instead of truncating:
    # eight soccer qualifiers plus NHL fit three strategy tickets.
    many_soccer = [row(f"s{index}", "soccer", f"eng.{index // 2}", 0.30 - index * 0.01, 1.0311) for index in range(8)]
    capped = derive_tickets(many_soccer + nhl)
    assert len(capped) == 3 and legs(capped) == [["s0", "s1"], ["s2", "s3", "s4", "s5"], ["s6", "s7", "h0", "h1"]]
    assert strategies(capped) == ["anchor", "builder", "price"]
    # Unstamped legs never take strategies: the same soccer pool fills
    # max_legs under the legacy derivation, exactly as frozen.
    legacy = [row(f"s{index}", "soccer", f"eng.{index // 2}", 0.30 - index * 0.01) for index in range(6)]
    legacy_tickets = derive_tickets(legacy)
    assert legs(legacy_tickets) == [["s0", "s1", "s2", "s3"], ["s4", "s5"]]
    assert strategies(legacy_tickets) == ["legacy", "legacy"]


def test_price_slot_takes_longest_prices_and_builder_highest_evs():
    from factory321.automation.presentation import derive_tickets

    def row(fixture_id, sport, league, ev, decimal, strength):
        stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False, "sport_strength": strength}
        return {"league": league, "sport": sport, "fixture_id": fixture_id, "market": "winner", "selection": "home", "probability": 0.62, "result": "pending", "ticket": stamp}

    rows = [
        row("a1", "soccer", "eng.1", 0.30, 1.5, 5.0),
        row("a2", "soccer", "eng.1", 0.28, 1.6, 5.0),
        row("b1", "nba", "espn:nba", 0.40, 2.0, 1.0),
        row("b2", "nhl", "espn:nhl", 0.35, 3.0, 0.5),
        row("b4", "soccer", "eng.2", 0.25, 1.3, 5.0),
        row("b5", "soccer", "eng.2", 0.20, 2.5, 5.0),
        row("b3", "nba", "espn:nba", 0.10, 1.4, 1.0),
        row("b6", "nhl", "espn:nhl", 0.08, 4.0, 0.5),
        row("b7", "nfl", "espn:nfl", 0.06, 5.0, 0.1),
    ]
    tickets = derive_tickets(rows)
    assert [ticket["strategy"] for ticket in tickets] == ["anchor", "builder", "price"]
    assert [[leg["fixture_id"] for leg in ticket["legs"]] for ticket in tickets] == [["a1", "a2"], ["b1", "b2", "b4", "b5"], ["b7", "b6", "b3"]]
    # The builder compounds to far higher odds than the anchor core.
    assert tickets[0]["combined_odds"] == pytest.approx(2.4)
    assert tickets[1]["combined_odds"] == pytest.approx(19.5)
    assert tickets[2]["combined_odds"] == pytest.approx(28.0)
    # No leg is ever reused across strategy slots.
    placed = [leg["fixture_id"] for ticket in tickets for leg in ticket["legs"]]
    assert sorted(placed) == sorted(row["fixture_id"] for row in rows)
    # A stamped max_tickets of 1 derives only the anchor slot.
    single = [dict(row, ticket={**row["ticket"], "max_tickets": 1}) for row in rows]
    assert [ticket["strategy"] for ticket in derive_tickets(single)] == ["anchor"]


def test_ticket_aggregate_counts_overflow_tickets():
    def row(index, league, result, max_tickets=4):
        stamp = {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": 2.0, "ev": 0.3, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "suspended": False}
        if max_tickets is not None:
            stamp["max_tickets"] = max_tickets
        return {"league": league, "fixture_id": f"f{index}", "sport": "nba", "market": "winner", "selection": "home", "probability": 0.6, "baseline": 0.5, "result": result, "kickoff_utc": "2026-12-29T20:00:00+00:00", "ticket": stamp}

    rows = [row(0, "espn:nba", "loss"), row(1, "espn:nba", "pending"), row(2, "espn:nhl", "pending"), row(3, "espn:nhl", "pending"), row(4, "espn:nfl", "win")]
    metrics = runner._metrics({"fixtures": {f"f{index}": item for index, item in enumerate(rows)}})
    # Ticket 1 (4 legs incl. the loss) settles -1u; ticket 2 (single win @2.0) +1u.
    assert metrics["tickets"]["issued"] == 2 and metrics["tickets"]["settled"] == 2
    assert metrics["tickets"]["won"] == 1 and metrics["tickets"]["lost"] == 1
    assert metrics["tickets"]["flat_roi_units"] == 0.0 and metrics["tickets"]["suspended"] is False
    legacy_rows = [row(index, item["league"], item["result"], max_tickets=None) for index, item in enumerate(rows)]
    legacy = runner._metrics({"fixtures": {f"f{index}": item for index, item in enumerate(legacy_rows)}})
    assert legacy["tickets"]["issued"] == 1 and legacy["tickets"]["flat_roi_units"] == -1.0


def test_ticket_document_renders_overflow_tickets_and_draft():
    from factory321.automation.presentation import ticket_document

    def row(fixture_id, league, league_name, ev, decimal, kickoff):
        return {"league": league, "league_name": league_name, "fixture_id": fixture_id, "sport": "nba", "market": "winner", "selection": "home", "home": f"{fixture_id} Home", "away": f"{fixture_id} Away", "probability": 0.6, "baseline": 0.5, "result": "pending", "kickoff_utc": kickoff, "issued_at": "2026-12-29T06:00:00+00:00", "ticket": {"rule": "ticket-standard", "priced": True, "book": "DraftKings", "decimal": decimal, "ev": ev, "ece_pp": 2.0, "calibration_active": True, "eligible": True, "qualifies": True, "max_legs": 4, "max_per_league": 2, "max_tickets": 4, "suspended": False}}

    day = date(2026, 12, 29)
    rows = [
        row("a", "espn:nba", "NBA", 0.50, 2.0, "2026-12-29T15:00:00+00:00"),
        row("b", "espn:nba", "NBA", 0.40, 1.9, "2026-12-29T16:00:00+00:00"),
        row("c", "espn:nhl", "NHL", 0.30, 1.8, "2026-12-29T17:00:00+00:00"),
        row("d", "espn:nhl", "NHL", 0.20, 1.7, "2026-12-29T18:00:00+00:00"),
        row("e", "espn:nfl", "NFL", 0.10, 1.6, "2026-12-29T19:00:00+00:00"),
    ]
    document = ticket_document(rows, day)
    assert "TICKET (ticket-standard): 4 legs" in document and "TICKET 2 (ticket-standard): 1 leg" in document
    assert document.count("Result: OPEN") == 2
    assert "5 qualified" in document
    provisional = [{**item, "day": "2026-12-29", "provisional": True} for item in rows]
    for item in provisional:
        del item["issued_at"]
    draft = ticket_document([], day, {"status": "no_picks"}, {"as_of": "2026-12-29T05:00:00+00:00", "no_predictions": provisional})
    assert "TICKET (DRAFT ticket-standard): 4 legs" in draft and "TICKET 2 (DRAFT ticket-standard): 1 leg" in draft


def test_ticket_none_line_when_no_price_captured(tmp_path, monkeypatch):
    # 13:30Z is inside the final two hours before the 15:00Z kickoff, where
    # price waiting ends and an unpriced pick freezes rather than being lost.
    class _Dec29DateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            moment = datetime(2026, 12, 29, 13, 30, tzinfo=UTC)
            return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)

    monkeypatch.setattr(runner, "datetime", _Dec29DateTime)
    target = date(2026, 12, 29)
    now29 = datetime(2026, 12, 29, 13, 30, tzinfo=UTC)
    history = sports_history("nba", target)
    client = FakeClient(generic_events(target), now29, {"nba": history})
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=now29, client=client, workers=1, sports="nba")
    assert ok and len(report["predictions"]) == 1
    record = next(iter(json.loads((tmp_path / "ledger.json").read_text())["fixtures"].values()))
    assert record["ticket"]["priced"] is False and record["ticket"]["decimal"] is None and record["ticket"]["ev"] is None
    picks = next((tmp_path / "reports").glob("PICKS_????-??-??.txt")).read_text()
    assert "no price captured" in picks
    ticket_file = tmp_path / "reports" / "PICKS_2026-12-29_TICKET.txt"
    assert ticket_file.exists() and "no price captured" in ticket_file.read_text()


def test_slug_board_accounting_printed_in_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    target = date(2026, 12, 27)
    intruder = sport_event("nba", "esp1-intruder", target, "Houston Rockets", "Oklahoma City Thunder")

    class SlugSaboteur(FakeClient):
        def get(self, url):
            if "/esp.1/" in urlparse(url).path:
                content = json.dumps({"events": [intruder]}).encode()
                return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())
            return super().get(url)

    report, _ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=FIXED_NOW, client=SlugSaboteur(generic_events(target), FIXED_NOW), workers=1, sports="soccer")
    assert report["discovery"]["slug_boards"]["esp.1"]["parsed"] == 0
    assert "Slug boards:" in (tmp_path / "reports" / "latest.txt").read_text()


def test_winner_sport_parser_rejects_only_other_registered_sport_markers():
    day = date(2026, 12, 27)
    nhl = sport_event("nhl", "nhl-unknown-marker", day, "Boston Bruins", "Toronto Maple Leafs", (3, 2))
    nhl["uid"] = nhl["uid"].replace("s:7~", "s:99~", 1)
    nhl["competitions"][0]["uid"] = nhl["competitions"][0]["uid"].replace("s:7~", "s:99~", 1)
    stats = {}
    finals = parse_espn({"events": [nhl]}, day, "https://example.test", "nhl", stats=stats)
    assert finals and finals[0].status == "finished" and "sport_marker_rejected" not in stats
    nhl["uid"] = nhl["uid"].replace("s:99~", "s:40~", 1)
    nhl["competitions"][0]["uid"] = nhl["competitions"][0]["uid"].replace("s:99~", "s:40~", 1)
    assert parse_espn({"events": [nhl]}, day, "https://example.test", "nhl", stats=stats) == []
    assert stats["sport_marker_rejected"] == 1


def test_soccer_slug_board_with_unparseable_events_warns_loudly():
    target = date(2026, 12, 27)
    intruder = sport_event("nba", "esp1-intruder", target, "Houston Rockets", "Oklahoma City Thunder")

    class SlugSaboteur(FakeClient):
        def get(self, url):
            if "/esp.1/" in urlparse(url).path:
                content = json.dumps({"events": [intruder]}).encode()
                return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())
            return super().get(url)

    data, _ = espn.discover(SlugSaboteur(generic_events(target), FIXED_NOW), target, 1, FIXED_NOW, 1, ("soccer",))
    assert any("esp.1 scoreboard returned" in warning and "sport-marker-rejected" in warning and "parsed 0" in warning for warning in data.warnings)
    assert data.slug_boards["esp.1"]["raw_events"] >= 1 and data.slug_boards["esp.1"]["parsed"] == 0
    assert "ita.1" in data.slug_boards


def test_winner_no_pick_reason_reports_best_combo_candidate(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    monkeypatch.setattr(sports_model, "pick", lambda *args, **kwargs: None)
    target = date(2026, 12, 27)
    client = FakeClient(generic_events(target), FIXED_NOW, {"nba": sports_history("nba", target)})
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=FIXED_NOW, client=client, workers=1, sports="nba")
    assert ok and report["predictions"] == []
    row = next(row for row in report["no_predictions"] if "best winner_total" in row["reason"])
    assert row["combo_candidate"]["selection"] in row["reason"]
    assert row["combo_candidate"]["threshold"] == sports_model.COMBO_MIN_PROBABILITY


def test_sport_discovery_warns_when_scoreboard_parses_to_zero_fixtures():
    target = date(2026, 12, 27)
    event = sport_event("nhl", "nhl-preseason-only", target, "Boston Bruins", "Toronto Maple Leafs")
    event["season"] = {"year": 2026, "type": {"id": "1", "type": "Preseason", "slug": "preseason"}}
    client = FakeClient([], FIXED_NOW, {"nhl": [event]})
    data, _ = espn.discover(client, target, 1, FIXED_NOW, 1, ("nhl",))
    assert [league.key for league in data.directory] == ["espn:nhl"]
    assert any("no fixtures parsed" in warning and "season-rejected 1" in warning for warning in data.warnings)


def test_legacy_winner_record_keeps_issuance_version_after_model_bump(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    now = FIXED_NOW
    target = date(2026, 12, 27)
    history = sports_history("nba", target)
    future = next(row for row in history if row["id"] == "nba-future")
    future["competitions"][0]["odds"] = [{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -200}}, "away": {"close": {"odds": 170}}}}]
    client = FakeClient(generic_events(target), now, {"nba": history})
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 1, "sports": "nba"}
    report, ok = run(**args)
    assert ok and len(report["predictions"]) == 1
    path = tmp_path / "ledger.json"
    data = json.loads(path.read_text())
    key, record = next(iter(data["fixtures"].items()))
    record["model_version"] = "espn-winner"
    record.pop("model_version_at_issuance", None)
    path.write_text(json.dumps(data))
    migrated = load_state(path)["fixtures"][key]
    assert migrated["model_version"] == sports_model.MODEL_VERSION
    assert migrated["model_version_at_issuance"] == "espn-winner"
    assert not _is_current_model(migrated)


def test_unsupported_settlement_policy_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="crosscheck"):
        run(action="auto", target=date(2026, 12, 27), days=1, leagues="all", mode="fixture", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", fixture_dir=FIXTURES, now=datetime(2026, 12, 26, 10, tzinfo=UTC), sports="soccer", settlement_policy="other")


def test_espn_evidence_excludes_bookmaker_odds():
    event = sport_event("nba", "nba-odds", date(2026, 12, 27), "Strong", "Weak")
    event["competitions"][0]["odds"] = [{"provider": {"name": "Example"}, "details": "-110"}]
    event["provider"] = {"name": "Example"}
    cleaned = espn._clean_event(event)
    assert "provider" not in cleaned and "odds" not in cleaned["competitions"][0]
    assert cleaned["competitions"][0]["competitors"][0]["team"]["displayName"] == "Weak"


def test_espn_alternate_host_also_handles_nba_403(monkeypatch):
    calls = []
    client = Client(sleep=lambda _: None)
    def get(url, **kwargs):
        calls.append(url)
        return response(403) if url.startswith(ESPN_API_ROOT) else response(200, b'{"events":[]}')
    monkeypatch.setattr(client.session, "get", get)
    snapshot = client.get(f"{ESPN_API_ROOT}/basketball/nba/scoreboard?dates=20261227")
    assert snapshot.url.startswith(ESPN_WEB_ROOT + "/basketball/nba")
    assert len(calls) == 2

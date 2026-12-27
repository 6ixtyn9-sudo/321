import copy
import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from soccer_factory.automation import espn, runner, sports_model
from soccer_factory.automation.runner import _same_event_match, _ticket_unique, load_state, run
from soccer_factory.automation.source import (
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
from soccer_factory.automation.sports import requested_sports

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
        sport = next((key for key in ("nba", "nfl") if f"/{key}/" in path), "soccer")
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
    assert not _same_event_match(record, Fixture("espn:999", "9002", "Alpha", "Beta", kickoff.date(), kickoff + timedelta(hours=1), "scheduled"))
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
    config = {"nba": ("40", "46"), "nfl": ("20", "28")}[sport]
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
        score = (118, 91) if sport == "nba" else (30, 10)
        if home == "Weak":
            score = (91, 118) if sport == "nba" else (10, 30)
        events.append(sport_event(sport, f"{sport}-{index}", day, home, away, score))
    events.append(sport_event(sport, f"{sport}-future", target, "Strong", "Weak"))
    return events


def test_sports_aliases_and_validation():
    assert requested_sports() == ("soccer", "nba", "nfl")
    assert requested_sports("basketball,american-football") == ("nba", "nfl")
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


@pytest.mark.parametrize("sport", ["nba", "nfl"])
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
    assert sports_model.pick(value).selection == "home"
    assert sports_model.winner_outcome("home", (110, 90))
    assert not sports_model.winner_outcome("away", (110, 90))
    assert sports_model.benchmark(history, as_of_day=target)["winner"]["n"] > 0


def test_live_explicit_all_sports_writes_human_readable_picks(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "datetime", _FixedDateTime)
    now = FIXED_NOW
    target = date(2026, 12, 27)
    client = FakeClient(generic_events(target), now, {sport: sports_history(sport, target) for sport in ("nba", "nfl")})
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 2, "sports": "all"}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["sports"] == ["soccer", "nba", "nfl"]
    assert report["model_status"] == {"soccer": "not_proven_optimal", "nba": "experimental_unvalidated", "nfl": "experimental_unvalidated"}
    assert report["discovery"]["directory_leagues"] == 3
    assert {row["sport"] for row in report["predictions"]} == {"soccer", "nba", "nfl"}
    assert len(report["predictions"]) == 4
    assert all(row["model_version"] == sports_model.MODEL_VERSION for row in report["predictions"] if row["sport"] != "soccer")
    assert not any("403" in warning for warning in report["warnings"])
    markdown = (tmp_path / "reports" / "latest.md").read_text()
    assert "Basketball · NBA" in markdown and "American football · NFL" in markdown
    assert "experimental" in markdown and "not calibrated or validated" in markdown
    picks_name = f"PICKS_{target}.txt"
    assert picks_name in markdown and "Edge" in markdown and "Match winner: Strong" in markdown
    picks = (tmp_path / "reports" / picks_name).read_text()
    assert "321 SPORTS PICKS" in picks and "Model" in picks and "pp" in picks and "EXPERIMENTAL" in picks
    assert "BASKETBALL · NBA" in picks and "AMERICAN FOOTBALL · NFL" in picks
    assert "Match winner: Strong" in picks and "No bookmaker odds, staking or ROI" in picks
    assert picks_name in (tmp_path / "reports" / "latest.txt").read_text()
    assert not list((tmp_path / "reports").glob("auto_tickets_????-??-??.txt"))
    second, ok = run(**args)
    assert ok and len(second["predictions"]) == 4
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert len(load_state(tmp_path / "ledger.json")["fixtures"]) == 4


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

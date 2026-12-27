import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

from soccer_factory.automation import espn
from soccer_factory.automation.runner import _cross_source_match, load_state, run
from soccer_factory.automation.source import (
    BASE,
    DIRECTORY_URL,
    ESPN_BASE,
    ESPN_WEB_BASE,
    SAST,
    SITEMAP_URL,
    USER_AGENT,
    Client,
    Fixture,
    League,
    Snapshot,
    SourceError,
    parse_sitemap,
)


class FakeClient:
    def __init__(self, events, now):
        self.events = events
        self.now = now
        self.calls = []

    def get(self, url):
        self.calls.append(url)
        if urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"}:
            raise SourceError(f"{url}: HTTP 403")
        value = parse_qs(urlparse(url).query).get("dates", [""])[0]
        if len(value) == 8:
            day = datetime.strptime(value, "%Y%m%d").date()
            events = [event for event in self.events if datetime.fromisoformat(event["date"]).astimezone(SAST).date() == day]
        elif len(value) == 6:
            month = datetime.strptime(value, "%Y%m").date()
            events = [event for event in self.events if datetime.fromisoformat(event["date"]).astimezone(SAST).date().strftime("%Y%m") == month.strftime("%Y%m")]
        else:
            events = []
        content = json.dumps({"leagues": [{"calendar": []}], "events": events}).encode()
        return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())


def event(row, target):
    shift = target - date(2026, 12, 27)
    day = row.day + shift
    kickoff = row.kickoff + shift if row.kickoff else datetime.combine(day, time(15), UTC)
    status = row.status
    state = "post" if status == "finished" else "pre" if status == "scheduled" else "in"
    name = "STATUS_FULL_TIME" if status == "finished" else "STATUS_SCHEDULED" if status == "scheduled" else "STATUS_IN_PROGRESS"
    return {
        "id": row.fixture_id,
        "uid": f"s:600~l:999~e:{row.fixture_id}",
        "date": kickoff.isoformat().replace("+00:00", "Z"),
        "competitions": [{
            "uid": f"s:600~l:999~e:{row.fixture_id}~c:{row.fixture_id}",
            "date": kickoff.isoformat().replace("+00:00", "Z"),
            "altGameNote": "Northland First Division",
            "status": {"type": {"name": name, "state": state, "completed": status == "finished", "description": "Full Time" if status == "finished" else "Scheduled"}},
            "competitors": [
                {"homeAway": "away", "team": {"displayName": row.away}, "score": str(row.score[1]) if row.score else "0"},
                {"homeAway": "home", "team": {"displayName": row.home}, "score": str(row.score[0]) if row.score else "0"},
            ],
        }],
    }


def generic_events(target):
    from soccer_factory.automation.source import parse_matchlist
    league = League("northland/first-division/northland", "Northland - First Division", "/en-gb/leagues/northland/first-division/northland")
    rows = parse_matchlist(Path("tests/fixtures/automation/history.html").read_bytes(), league, date(2026, 12, 26))
    return [event(row, target) for row in rows]


def test_sitemap_discovers_leagues_without_a_registry():
    xml = b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.soccerstats.com/en-gb/leagues/northland/first-division/northland</loc></url><url><loc>https://www.soccerstats.com/en-gb/leagues/northland/first-division/northland/matchlist</loc></url><url><loc>https://www.soccerstats.com/en-gb/leagues/southland/premier/southland/matchlist</loc></url><url><loc>https://www.soccerstats.com/en-gb/info/members</loc></url></urlset>'''
    leagues = parse_sitemap(xml)
    assert [league.key for league in leagues] == ["northland/first-division/northland", "southland/premier/southland"]
    assert leagues[0].name == "Northland - First Division"


def test_client_uses_browser_headers_for_soccerstats_and_alternate_espn_host(monkeypatch):
    class Response:
        def __init__(self, status, content=b"ok"):
            self.status_code = status
            self.content = content
            self.headers = {}

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(str(self.status_code))

    calls = []

    def get(url, **kwargs):
        calls.append((url, kwargs["headers"]))
        return Response(403) if url.startswith(ESPN_BASE) else Response(200)

    client = Client(sleep=lambda _: None)
    monkeypatch.setattr(client.session, "get", get)
    assert client.get(f"{ESPN_BASE}/all/scoreboard?dates=20261227").url.startswith(ESPN_WEB_BASE)
    assert client.get(DIRECTORY_URL).url == DIRECTORY_URL
    assert calls[0][1]["User-Agent"] == requests.utils.default_user_agent()
    assert calls[2][1]["User-Agent"] == USER_AGENT
    assert calls[2][1]["Referer"] == f"{BASE}/en-gb/"


def test_live_403_falls_back_to_global_espn_and_freezes_once(tmp_path):
    now = datetime.now(UTC)
    target = now.astimezone(SAST).date() + timedelta(days=1)
    client = FakeClient(generic_events(target), now)
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 1}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["discovery"]["source"] == "espn"
    assert report["discovery"]["directory_leagues"] == 1
    assert any("HTTP 403" in warning for warning in report["warnings"])
    assert any(url == SITEMAP_URL for url in client.calls)
    assert len(report["predictions"]) == 2
    assert all(row["league"] == "espn:999" for row in report["predictions"])
    assert all(row["history"]["league"] == 42 for row in report["predictions"])
    assert set(load_state(tmp_path / "ledger.json")["fixtures"]) == {"espn:999:2001", "espn:999:2002"}
    second, ok = run(**args)
    assert ok and len(second["predictions"]) == 2
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert len(load_state(tmp_path / "ledger.json")["fixtures"]) == 2


def test_cross_source_fixture_is_not_frozen_twice():
    kickoff = datetime(2026, 12, 27, 15, tzinfo=UTC)
    record = {"league": "northland/first-division/northland", "home": "Alpha FC", "away": "Beta", "kickoff_utc": kickoff.isoformat()}
    fixture = Fixture("espn:999", "9001", "Alpha", "Beta", kickoff.date(), kickoff, "scheduled")
    assert _cross_source_match(record, fixture)
    assert not _cross_source_match(record, Fixture("espn:999", "9001", "Alpha", "Beta", kickoff.date(), kickoff + timedelta(hours=1), "scheduled"))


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

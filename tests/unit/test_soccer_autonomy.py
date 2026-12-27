import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests
from bs4 import BeautifulSoup

from soccer_factory.automation import espn
from soccer_factory.automation.runner import _cross_source_match, load_state, run
from soccer_factory.automation.source import (
    BASE,
    DIRECTORY_URL,
    ESPN_BASE,
    ESPN_WEB_BASE,
    JINA_BASE,
    JINA_HEADERS,
    JINA_MARKER,
    SAST,
    SITEMAP_URL,
    USER_AGENT,
    Client,
    Fixture,
    JinaError,
    League,
    Snapshot,
    SourceError,
    parse_directory,
    parse_matchlist,
    parse_sitemap,
    unwrap_reader,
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


def response(status, content=b""):
    result = requests.Response()
    result.status_code = status
    result._content = content
    return result


def reader(url, body):
    return f"Title: SoccerStats\nURL Source: {url}\n{JINA_MARKER}{body}\n".encode()


NORTH = League("northland/first-division/northland", "Northland - First Division", "/en-gb/leagues/northland/first-division/northland")
SOUTH = League("southland/premier/southland", "Southland - Premier", "/en-gb/leagues/southland/premier/southland")
DIRECTORY_MARKDOWN = f"""# Leagues
| Leagues | GP |
| --- | --- |
| ![flag](https://flagcdn.com/flag.png)[Northland\\- First Division]({BASE}{NORTH.path})<br>[![flag](https://flagcdn.com/flag.png)NTH-\\<br>First Division]({BASE}{NORTH.path}) | 42 |
| [Southland - Premier]({BASE}{SOUTH.path}) | 2 |
"""


def matchlist_markdown():
    soup = BeautifulSoup(Path("tests/fixtures/automation/history.html").read_bytes(), "lxml")
    lines = ["2026/2027 ▼", "## Match List", "|  |  |  | Res. | HT |", "| --- | --- | --- | --- | --- |"]
    for row in soup.select("tbody tr"):
        cells = []
        for cell in row.find_all("td", recursive=False):
            anchor = cell.find("a", href=True)
            if anchor:
                cells.append(f"[{anchor.get_text(strip=True)}]({BASE}{anchor['href']})")
            else:
                cells.append(cell.get_text(strip=True))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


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


def test_jina_markdown_parses_real_table_and_directory_shapes():
    leagues = parse_directory(reader(DIRECTORY_URL, DIRECTORY_MARKDOWN))
    assert [(league.key, league.name) for league in leagues] == [(NORTH.key, NORTH.name), (SOUTH.key, SOUTH.name)]
    rows = parse_matchlist(reader(NORTH.url, matchlist_markdown()), NORTH, date(2026, 12, 26))
    assert len(rows) == 44
    assert sum(row.status == "finished" for row in rows) == 42
    first = next(row for row in rows if row.fixture_id == "1001")
    assert (first.home, first.away, first.day, first.score, first.half_time) == ("Alpha", "Delta", date(2026, 11, 1), (3, 0), (1, 0))
    target = next(row for row in rows if row.fixture_id == "2001")
    assert (target.home, target.away, target.status, target.kickoff, target.score) == ("Alpha", "Beta", "scheduled", datetime(2026, 12, 27, 15, tzinfo=UTC), None)


def test_jina_markdown_sitemap_accepts_xml_fences_and_compact_links():
    xml = f'<urlset><url><loc>{BASE}{NORTH.path}/matchlist</loc></url><url><loc>{BASE}{SOUTH.path}</loc></url></urlset>'
    assert [league.key for league in parse_sitemap(reader(SITEMAP_URL, f"```xml\n{xml}\n```"))] == [NORTH.key, SOUTH.key]
    compact = f"{BASE}{NORTH.path}0.8{BASE}{SOUTH.path}/matchlist0.4{BASE}/en-gb/1.0"
    assert [league.key for league in parse_sitemap(reader(SITEMAP_URL, compact))] == [NORTH.key, SOUTH.key]
    assert [league.key for league in parse_sitemap(reader(SITEMAP_URL, f"[Northland]({BASE}{NORTH.path})"))] == [NORTH.key]


@pytest.mark.parametrize(("body", "message"), [
    (b"not a reader envelope", "marker count"),
    (f"URL Source: {DIRECTORY_URL}\n{JINA_MARKER}data\n{JINA_MARKER}again".encode(), "marker count"),
    (f"URL Source: https://example.test/wrong\n{JINA_MARKER}data".encode(), "source URL mismatch"),
    (reader(DIRECTORY_URL, "Just a moment... Checking your browser"), "access challenge"),
    (f"URL Source: {DIRECTORY_URL}\nWarning: Target URL returned error 403: Forbidden\n{JINA_MARKER}content".encode(), "upstream error \\(HTTP 403\\)"),
    (reader(DIRECTORY_URL, ""), "empty body"),
])
def test_jina_markdown_rejects_invalid_provenance_and_challenges(body, message):
    with pytest.raises(JinaError, match=message):
        unwrap_reader(body, DIRECTORY_URL)


def test_direct_challenge_falls_back_to_jina_default_markdown_headers(monkeypatch):
    client = Client(sleep=lambda _: None)
    calls = []
    wrapped = reader(DIRECTORY_URL, DIRECTORY_MARKDOWN)

    def get(url, **kwargs):
        calls.append((url, kwargs))
        if url == DIRECTORY_URL:
            return response(200, b"<html><title>Just a moment...</title></html>")
        return response(200, wrapped)

    monkeypatch.setattr(client.session, "get", get)
    snapshot = client.get(DIRECTORY_URL)
    assert (snapshot.url, snapshot.transport, snapshot.content) == (DIRECTORY_URL, "jina_markdown", wrapped)
    assert snapshot.sha256 == hashlib.sha256(wrapped).hexdigest()
    assert [url for url, _ in calls] == [DIRECTORY_URL, JINA_BASE + DIRECTORY_URL]
    assert calls[1][1]["headers"] == JINA_HEADERS
    assert "X-Return-Format" not in calls[1][1]["headers"]
    assert calls[1][1]["timeout"] >= 45
    assert parse_directory(snapshot.content)[0].key == NORTH.key


def test_jina_retries_transient_errors_but_not_permanent_errors(monkeypatch):
    client = Client(sleep=lambda _: None)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        if url == DIRECTORY_URL:
            return response(403)
        if calls.count(url) == 1:
            return response(429)
        return response(200, reader(DIRECTORY_URL, DIRECTORY_MARKDOWN))

    monkeypatch.setattr(client.session, "get", get)
    assert client.get(DIRECTORY_URL).transport == "jina_markdown"
    assert calls.count(JINA_BASE + DIRECTORY_URL) == 2
    calls.clear()

    def permanent(url, **kwargs):
        calls.append(url)
        return response(403, b"403 Forbidden")

    monkeypatch.setattr(client.session, "get", permanent)
    with pytest.raises(SourceError, match="SoccerStats direct: .*HTTP 403; Jina Markdown: .*HTTP 403"):
        client.get(SITEMAP_URL)
    assert calls == [SITEMAP_URL, JINA_BASE + SITEMAP_URL]


def test_jina_stops_after_two_failed_matchlists_but_direct_still_runs(monkeypatch):
    client = Client(sleep=lambda _: None)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return response(403)

    monkeypatch.setattr(client.session, "get", get)
    for index in range(3):
        target = f"{BASE}/en-gb/leagues/country/league-{index}/country/matchlist"
        with pytest.raises(SourceError, match="Jina Markdown"):
            client.get(target)
    targets = [f"{BASE}/en-gb/leagues/country/league-{index}/country/matchlist" for index in range(3)]
    assert calls == [targets[0], JINA_BASE + targets[0], targets[1], JINA_BASE + targets[1], targets[2]]


def test_live_jina_success_records_transport_and_raw_envelope(tmp_path, monkeypatch):
    client = Client(sleep=lambda _: None)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        if url.startswith(JINA_BASE):
            target = url.removeprefix(JINA_BASE)
            body = DIRECTORY_MARKDOWN if target == DIRECTORY_URL else matchlist_markdown()
            return response(200, reader(target, body))
        return response(403)

    monkeypatch.setattr(client.session, "get", get)
    report, ok = run(action="benchmark", target=date(2026, 12, 27), days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=datetime(2026, 12, 26, 10, tzinfo=UTC), client=client, workers=1)
    assert ok, report["errors"]
    assert report["discovery"]["directory_transport"] == "jina_markdown"
    assert report["discovery"]["source"] == "soccerstats"
    assert report["benchmark"][NORTH.key]["1x2"]["n"] == 6
    assert all(row["transport"] == "jina_markdown" for row in report["coverage"])
    assert not any(url.startswith(ESPN_BASE) for url in calls)
    raw = tmp_path / "reports" / "raw" / "directory.md"
    assert raw.read_bytes() == reader(DIRECTORY_URL, DIRECTORY_MARKDOWN)
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report["discovery"]["directory_sha256"]
    league_raw = tmp_path / "reports" / "raw" / f"{hashlib.sha256(NORTH.key.encode()).hexdigest()[:16]}.md"
    assert league_raw.read_bytes() == reader(NORTH.url, matchlist_markdown())
    assert "Jina Markdown" in (tmp_path / "reports" / "latest.md").read_text()


def test_live_jina_failure_keeps_global_espn_fallback(tmp_path, monkeypatch):
    now = datetime.now(UTC)
    target = now.astimezone(SAST).date() + timedelta(days=1)
    fake = FakeClient(generic_events(target), now)
    client = Client(sleep=lambda _: None)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        if url.startswith(JINA_BASE):
            return response(403, b"403 Forbidden")
        if urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"}:
            return response(403)
        return response(200, fake.get(url).content)

    monkeypatch.setattr(client.session, "get", get)
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=now, client=client, workers=1)
    assert ok, report["errors"]
    assert report["discovery"]["source"] == "espn"
    assert any("Jina Markdown" in warning and "HTTP 403" in warning for warning in report["warnings"])
    assert len(report["predictions"]) == 2
    assert all(row["league"] == "espn:999" for row in report["predictions"])
    assert JINA_BASE + DIRECTORY_URL in calls and JINA_BASE + SITEMAP_URL in calls

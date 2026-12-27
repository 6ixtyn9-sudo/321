import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import requests
from bs4 import BeautifulSoup

from soccer_factory.automation import espn, sports_model
from soccer_factory.automation.runner import _cross_source_match, _ticket_unique, load_state, run
from soccer_factory.automation.source import (
    BASE,
    DIRECTORY_URL,
    ESPN_API_ROOT,
    ESPN_BASE,
    ESPN_WEB_BASE,
    ESPN_WEB_ROOT,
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
    parse_espn,
    parse_matchlist,
    parse_sitemap,
    unwrap_reader,
)
from soccer_factory.automation.sports import requested_sports


class FakeClient:
    def __init__(self, events, now, sport_events=None):
        self.events = events
        self.sport_events = sport_events or {}
        self.now = now
        self.calls = []

    def get(self, url):
        self.calls.append(url)
        if urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com", "r.jina.ai"}:
            raise AssertionError(f"live automation contacted a blocked legacy provider: {url}")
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


def test_live_uses_espn_without_soccerstats_or_jina_and_freezes_once(tmp_path):
    now = datetime.now(UTC)
    target = now.astimezone(SAST).date() + timedelta(days=1)
    client = FakeClient(generic_events(target), now)
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 1, "sports": "soccer"}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["discovery"]["source"] == "espn"
    assert report["discovery"]["directory_leagues"] == 1
    assert not any("403" in warning for warning in report["warnings"])
    assert not any(urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com", "r.jina.ai"} for url in client.calls)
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
    record = {"league": "northland/first-division/northland", "fixture_id": "legacy-1", "home": "Alpha FC", "away": "Beta", "kickoff_utc": kickoff.isoformat()}
    fixture = Fixture("espn:999", "9001", "Alpha", "Beta", kickoff.date(), kickoff, "scheduled")
    assert _cross_source_match(record, fixture)
    assert not _cross_source_match(record, Fixture("espn:999", "9001", "Alpha", "Beta", kickoff.date(), kickoff + timedelta(hours=1), "scheduled"))
    duplicate = {"league": "espn:999", "fixture_id": "9001", "home": "Alpha", "away": "Beta", "kickoff_utc": kickoff.isoformat()}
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


def test_fixture_jina_success_records_transport_and_raw_envelope(tmp_path):
    fixture_dir = tmp_path / "reader-fixtures"
    fixture_dir.mkdir()
    (fixture_dir / "directory.html").write_bytes(reader(DIRECTORY_URL, DIRECTORY_MARKDOWN))
    (fixture_dir / "history.html").write_bytes(reader(NORTH.url, matchlist_markdown()))
    report, ok = run(action="benchmark", target=date(2026, 12, 27), days=1, leagues="northland", mode="fixture", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", fixture_dir=fixture_dir, now=datetime(2026, 12, 26, 10, tzinfo=UTC), workers=1, sports="soccer")
    assert ok, report["errors"]
    assert report["discovery"]["directory_transport"] == "jina_markdown"
    assert report["discovery"]["source"] == "soccerstats"
    assert report["benchmark"][NORTH.key]["1x2"]["n"] == 6
    assert all(row["transport"] == "jina_markdown" for row in report["coverage"])
    raw = tmp_path / "reports" / "raw" / "directory.md"
    assert raw.read_bytes() == reader(DIRECTORY_URL, DIRECTORY_MARKDOWN)
    assert hashlib.sha256(raw.read_bytes()).hexdigest() == report["discovery"]["directory_sha256"]
    league_raw = tmp_path / "reports" / "raw" / f"{hashlib.sha256(NORTH.key.encode()).hexdigest()[:16]}.md"
    assert league_raw.read_bytes() == reader(NORTH.url, matchlist_markdown())
    assert "Jina Markdown" in (tmp_path / "reports" / "latest.md").read_text()


def test_live_never_probes_jina_or_soccerstats_even_when_they_would_403(tmp_path, monkeypatch):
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
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=now, client=client, workers=1, sports="soccer")
    assert ok, report["errors"]
    assert report["discovery"]["source"] == "espn"
    assert not any("403" in warning for warning in report["warnings"])
    assert len(report["predictions"]) == 2
    assert all(row["league"] == "espn:999" for row in report["predictions"])
    assert not any(url.startswith(JINA_BASE) or urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com"} for url in calls)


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


def test_live_defaults_to_all_sports_and_writes_human_readable_picks(tmp_path):
    now = datetime.now(UTC)
    target = now.astimezone(SAST).date() + timedelta(days=1)
    client = FakeClient(generic_events(target), now, {sport: sports_history(sport, target) for sport in ("nba", "nfl")})
    args = {"action": "auto", "target": target, "days": 1, "leagues": "all", "mode": "live", "state_path": tmp_path / "ledger.json", "output": tmp_path / "reports", "now": now, "client": client, "workers": 2}
    report, ok = run(**args)
    assert ok, report["errors"]
    assert report["sports"] == ["soccer", "nba", "nfl"]
    assert report["model_status"] == {"soccer": "not_proven_optimal", "nba": "experimental_unvalidated", "nfl": "experimental_unvalidated"}
    assert report["discovery"]["directory_leagues"] == 3
    assert {row["sport"] for row in report["predictions"]} == {"soccer", "nba", "nfl"}
    assert len(report["predictions"]) == 4
    assert all(row["model_version"] == sports_model.MODEL_VERSION for row in report["predictions"] if row["sport"] != "soccer")
    assert not any("403" in warning for warning in report["warnings"])
    assert not any(urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com", "r.jina.ai"} for url in client.calls)
    markdown = (tmp_path / "reports" / "latest.md").read_text()
    assert "Basketball · NBA" in markdown and "American football · NFL" in markdown
    assert "experimental" in markdown and "not calibrated or validated" in markdown
    assert "PICKS.txt" in markdown and "Edge" in markdown and "Match winner: Strong" not in markdown
    picks = (tmp_path / "reports" / "PICKS.txt").read_text()
    assert "321 SPORTS PICKS" in picks and "Model" in picks and "pp" in picks and "EXPERIMENTAL" in picks
    assert "BASKETBALL · NBA" in picks and "AMERICAN FOOTBALL · NFL" in picks
    assert "Match winner: Strong" in picks and "No bookmaker odds, staking or ROI" in picks
    assert "PICKS.txt" in (tmp_path / "reports" / "latest.txt").read_text()
    assert not list((tmp_path / "reports").glob("auto_tickets_????-??-??.txt"))
    assert not list((tmp_path / "reports").glob("picks_????-??-??.txt"))
    second, ok = run(**args)
    assert ok and len(second["predictions"]) == 4
    assert all(row.get("already_frozen") for row in second["predictions"])
    assert len(load_state(tmp_path / "ledger.json")["fixtures"]) == 4


def test_live_legacy_settlement_policy_never_contacts_soccerstats(tmp_path):
    now = datetime.now(UTC)
    target = now.astimezone(SAST).date() + timedelta(days=1)
    client = FakeClient(generic_events(target), now)
    report, ok = run(action="auto", target=target, days=1, leagues="all", mode="live", state_path=tmp_path / "ledger.json", output=tmp_path / "reports", now=now, client=client, workers=1, sports="soccer", settlement_policy="soccerstats")
    assert ok and report["settlement_policy"] == "crosscheck"
    assert any("ESPN-only" in warning for warning in report["warnings"])
    assert not any(urlparse(url).hostname in {"soccerstats.com", "www.soccerstats.com", "r.jina.ai"} for url in client.calls)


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

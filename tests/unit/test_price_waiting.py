"""Price waiting, summary-pickcenter fallback and pre-deadline price capture.

Red-team coverage for the Bullion-ported machinery:

- a pricable pick (winner/1x2/double-chance) must not freeze unpriced on
  first sight in the freeze window while a later scan can still price it;
- waiting must never lose a pick: the final two hours and a deadline
  inside one observed scan interval freeze unpriced instead;
- markets that can never carry a moneyline price freeze immediately;
- summary prices are trusted only for the exact event/teams/kickoff and
  only while the summary is still pre-match;
- a price captured after freeze joins the stamp only before the freeze
  deadline, against the frozen probability and freeze-time gates, and
  never rewrites selection, probability or issue time.
"""

import copy
import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

from factory321.automation import runner
from factory321.automation.runner import load_state, run
from factory321.automation.source import Fixture, Snapshot, parse_summary_odds

TARGET = date(2026, 12, 29)
KICKOFF = datetime(2026, 12, 29, 15, tzinfo=UTC)
DRAFTKINGS_OFFER = {
    "provider": {"displayName": "DraftKings"},
    "moneyline": {"home": {"close": {"odds": -200}}, "away": {"close": {"odds": 170}}},
}


def fixed_clock(moment):
    class _FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)

    return _FixedDateTime


def sport_event(event_id, day, home, away, score=None):
    kickoff = datetime.combine(day, time(15), UTC)
    return {
        "id": str(event_id),
        "uid": f"s:40~l:46~e:{event_id}",
        "date": kickoff.isoformat().replace("+00:00", "Z"),
        "season": {"type": 2, "slug": "regular-season"},
        "competitions": [{
            "uid": f"s:40~l:46~e:{event_id}~c:{event_id}",
            "date": kickoff.isoformat().replace("+00:00", "Z"),
            "status": {"type": {"name": "STATUS_FINAL" if score is not None else "STATUS_SCHEDULED", "state": "post" if score is not None else "pre", "completed": score is not None, "description": "Final/OT" if score is not None else "Scheduled"}},
            "competitors": [
                {"homeAway": "away", "team": {"displayName": away}, "score": {"value": float(score[1]), "displayValue": str(score[1])} if score is not None else "0"},
                {"homeAway": "home", "team": {"displayName": home}, "score": {"value": float(score[0]), "displayValue": str(score[0])} if score is not None else "0"},
            ],
        }],
    }


def nba_history(day=TARGET):
    events = []
    for index in range(2, 42):
        hist_day = day - timedelta(days=index)
        home, away = ("Strong", "Weak") if index % 2 else ("Weak", "Strong")
        score = (118, 91) if home == "Strong" else (91, 118)
        events.append(sport_event(f"nba-{index}", hist_day, home, away, score))
    events.append(sport_event("nba-future", day, "Strong", "Weak"))
    return events


def summary_payload(event_id="nba-future", home="Strong", away="Weak", state="pre", kickoff="2026-12-29T15:00:00Z", container="pickcenter", offers=None):
    payload = {
        "header": {"competitions": [{
            "id": event_id,
            "date": kickoff,
            "status": {"type": {"state": state}},
            "competitors": [
                {"homeAway": "home", "team": {"displayName": home}},
                {"homeAway": "away", "team": {"displayName": away}},
            ],
        }]},
    }
    payload[container] = offers if offers is not None else [copy.deepcopy(DRAFTKINGS_OFFER)]
    return payload


class PriceFakeClient:
    """Scoreboard events plus per-event summary payloads; records every URL."""

    def __init__(self, nba_events, now, summaries=None):
        self.nba_events = nba_events
        self.now = now
        self.summaries = summaries or {}
        self.calls = []

    def get(self, url):
        self.calls.append(url)
        assert urlparse(url).hostname in {"site.api.espn.com", "site.web.api.espn.com"}
        query = parse_qs(urlparse(url).query)
        if "/summary" in urlparse(url).path:
            event_id = query.get("event", [""])[0]
            payload = self.summaries.get(event_id, {})
            if isinstance(payload, Exception):
                raise payload
            content = json.dumps(payload).encode()
            return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())
        value = query.get("dates", [""])[0]
        events = self.nba_events
        if len(value) == 8:
            day = datetime.strptime(value, "%Y%m%d").date()
            events = [e for e in events if datetime.fromisoformat(e["date"]).date() == day]
        elif len(value) == 6:
            events = [e for e in events if e["date"].startswith(value[:4] + "-" + value[4:6])]
        content = json.dumps({"leagues": [{"calendar": []}], "events": events}).encode()
        return Snapshot(url, self.now, content, hashlib.sha256(content).hexdigest())


def execute(tmp_path, client, moment, monkeypatch, state_name="ledger.json"):
    monkeypatch.setattr(runner, "datetime", fixed_clock(moment))
    client.now = moment
    return run(action="auto", target=TARGET, days=1, leagues="all", mode="live",
               state_path=tmp_path / state_name, output=tmp_path / "reports",
               now=moment, client=client, workers=1, sports="nba")


def future_event(events):
    return next(row for row in events if row["id"] == "nba-future")


# ---------------------------------------------------------------------------
# Integration: defer, then freeze priced; final-window freeze; backfill
# ---------------------------------------------------------------------------

def test_unpriced_pick_waits_then_freezes_priced(tmp_path, monkeypatch):
    events = nba_history()
    client = PriceFakeClient(events, datetime(2026, 12, 29, 6, tzinfo=UTC))
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 6, tzinfo=UTC), monkeypatch)
    assert ok and report["predictions"] == []
    assert report["price_waits"] == 1
    assert load_state(tmp_path / "ledger.json")["fixtures"] == {}
    waiting = next(row for row in report["no_predictions"] if row.get("awaiting_price"))
    assert waiting["provisional"] and waiting["ticket"]["priced"] is False
    assert "awaiting price" in waiting["reason"]
    picks = (tmp_path / "reports" / "PICKS_2026-12-29.txt").read_text()
    assert "awaiting price" in picks and "NOT FROZEN YET" in picks

    # The book posts a moneyline before the next scan: freeze priced.
    future_event(events)["competitions"][0]["odds"] = [copy.deepcopy(DRAFTKINGS_OFFER)]
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 7, tzinfo=UTC), monkeypatch)
    assert ok and len(report["predictions"]) == 1 and report["price_waits"] == 0
    record = next(iter(load_state(tmp_path / "ledger.json")["fixtures"].values()))
    assert record["odds"]["decimal"] == pytest.approx(1.5)
    assert record["ticket"]["priced"] is True and "price_captured_at" not in record["ticket"]
    issued = record["issued_at"]

    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 8, tzinfo=UTC), monkeypatch)
    assert ok and len(report["predictions"]) == 1
    assert load_state(tmp_path / "ledger.json")["fixtures"][record["league"] + ":" + record["fixture_id"]]["issued_at"] == issued


def test_final_window_freezes_unpriced_then_backfills_until_deadline(tmp_path, monkeypatch):
    events = nba_history()
    client = PriceFakeClient(events, datetime(2026, 12, 29, 13, 30, tzinfo=UTC))
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 13, 30, tzinfo=UTC), monkeypatch)
    assert ok and len(report["predictions"]) == 1 and report["price_waits"] == 0
    record = next(iter(load_state(tmp_path / "ledger.json")["fixtures"].values()))
    assert record["ticket"]["priced"] is False and "odds" not in record
    frozen = {key: record[key] for key in ("selection", "probability", "issued_at")}
    frozen_odds = record.get("odds")
    eligible_before = bool(record["ticket"]["calibration_active"] and record["ticket"]["ece_pp"] is not None and record["ticket"]["ece_pp"] <= 5.0)
    assert record["ticket"]["eligible"] is False

    future_event(events)["competitions"][0]["odds"] = [copy.deepcopy(DRAFTKINGS_OFFER)]
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 13, 45, tzinfo=UTC), monkeypatch)
    assert ok
    record = next(iter(load_state(tmp_path / "ledger.json")["fixtures"].values()))
    stamp = record["ticket"]
    assert stamp["priced"] is True and stamp["priced_at_freeze"] is False
    assert stamp["price_captured_at"] == "2026-12-29T13:45:00Z"
    assert stamp["decimal"] == pytest.approx(1.5)
    assert stamp["ev"] == pytest.approx(record["probability"] * 1.5 - 1, abs=1e-6)
    assert stamp["eligible"] is eligible_before
    assert stamp["qualifies"] is (stamp["eligible"] and stamp["ev"] >= 0.05)
    # Frozen decision evidence is untouched by the capture.
    assert {key: record[key] for key in ("selection", "probability", "issued_at")} == {k: frozen[k] for k in ("selection", "probability", "issued_at")}
    assert record["odds"]["decimal"] == pytest.approx(1.5) and record["odds"]["captured_at"] == "2026-12-29T13:45:00Z"
    assert frozen_odds is None

    # A different price after the 14:00Z freeze deadline must not overwrite.
    offer = copy.deepcopy(DRAFTKINGS_OFFER)
    offer["moneyline"]["home"]["close"]["odds"] = 100
    future_event(events)["competitions"][0]["odds"] = [offer]
    execute(tmp_path, client, datetime(2026, 12, 29, 14, 30, tzinfo=UTC), monkeypatch)
    record = next(iter(load_state(tmp_path / "ledger.json")["fixtures"].values()))
    assert record["ticket"]["decimal"] == pytest.approx(1.5)
    assert record["ticket"]["price_captured_at"] == "2026-12-29T13:45:00Z"


def test_summary_pickcenter_prices_a_scoreboardless_pick(tmp_path, monkeypatch):
    events = nba_history()
    client = PriceFakeClient(events, datetime(2026, 12, 29, 6, tzinfo=UTC), summaries={"nba-future": summary_payload()})
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 6, tzinfo=UTC), monkeypatch)
    assert ok and len(report["predictions"]) == 1
    record = next(iter(load_state(tmp_path / "ledger.json")["fixtures"].values()))
    assert record["odds"]["book"] == "DraftKings" and record["odds"]["decimal"] == pytest.approx(1.5)
    assert record["odds"]["source"] == "summary_pickcenter"
    assert sum("/summary" in url for url in client.calls) == 1


@pytest.mark.parametrize("payload", [
    summary_payload(event_id="some-other-event"),
    summary_payload(state="post"),
    summary_payload(state="in"),
    summary_payload(home="Weak", away="Strong"),
    summary_payload(kickoff="2026-12-29T18:00:00Z"),
    summary_payload(offers=[{"provider": {"displayName": "DraftKings"}, "moneyline": {"home": {"close": {"odds": -200}}}}]),
])
def test_summary_identity_failures_never_price_the_wrong_event(tmp_path, monkeypatch, payload):
    events = nba_history()
    client = PriceFakeClient(events, datetime(2026, 12, 29, 6, tzinfo=UTC), summaries={"nba-future": payload})
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 6, tzinfo=UTC), monkeypatch)
    assert ok and report["predictions"] == [] and report["price_waits"] == 1
    assert load_state(tmp_path / "ledger.json")["fixtures"] == {}


def test_summary_fetch_failure_degrades_to_awaiting_not_a_crash(tmp_path, monkeypatch):
    from factory321.automation.source import SourceError
    events = nba_history()
    client = PriceFakeClient(events, datetime(2026, 12, 29, 6, tzinfo=UTC), summaries={"nba-future": SourceError("ESPN summary HTTP 404")})
    report, ok = execute(tmp_path, client, datetime(2026, 12, 29, 6, tzinfo=UTC), monkeypatch)
    assert ok and report["price_waits"] == 1
    assert sum("/summary" in url for url in client.calls) == 1


# ---------------------------------------------------------------------------
# Unit: awaiting-price boundaries (the pick must never be lost)
# ---------------------------------------------------------------------------

def _fixture(odds=None, kickoff=KICKOFF, league="espn:nba"):
    return Fixture(league, "f1", "Strong", "Weak", kickoff.date(), kickoff, "scheduled", None, odds=odds)


def _selection(market="winner", selection="home"):
    return SimpleNamespace(market=market, selection=selection, probability=0.7)


def test_awaiting_price_boundaries_never_lose_a_pick():
    now = datetime(2026, 12, 29, 6, tzinfo=UTC)
    bare = _fixture()
    assert runner._awaiting_price(bare, _selection(), now, 60, None) is True
    # Priced picks freeze immediately.
    priced = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 1.8})
    assert runner._awaiting_price(priced, _selection(), now, 60, None) is False
    # Final two hours: freeze unpriced rather than lose the pick.
    assert runner._awaiting_price(bare, _selection(), datetime(2026, 12, 29, 13, 30, tzinfo=UTC), 60, None) is False
    # Deadline inside one observed scan interval: this may be the last scan.
    assert runner._awaiting_price(bare, _selection(), datetime(2026, 12, 29, 12, 30, tzinfo=UTC), 60, datetime(2026, 12, 29, 6, tzinfo=UTC)) is False
    # A future last-scan stamp (clock skew) falls back to the 3h prior, still bounded.
    assert runner._awaiting_price(bare, _selection(), now, 60, now + timedelta(hours=1)) is True
    # Late freeze after a scan gap is already the rescue path: freeze now.
    assert runner._awaiting_price(bare, _selection(), now, 60, None, late_freeze=True) is False
    # Markets that can never carry a moneyline price are never deferred.
    for market in ("btts", "over25", "winner_total", "1x2_btts"):
        assert runner._awaiting_price(bare, _selection(market, "Yes"), now, 60, None) is False
    # Double chance needs the draw side too; without it the pick waits.
    soccer = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 3.0}, league="espn:23")
    assert runner._awaiting_price(soccer, _selection("double_chance", "1X"), now, 60, None) is True
    soccer_3way = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 3.0, "draw": 3.0}, league="espn:23")
    assert runner._awaiting_price(soccer_3way, _selection("double_chance", "1X"), now, 60, None) is False


# ---------------------------------------------------------------------------
# Unit: pre-deadline price capture gates
# ---------------------------------------------------------------------------

def _record(stamp_overrides=None, **overrides):
    stamp = {
        "rule": "ticket-standard", "min_ev": 0.05, "max_legs": 4, "max_per_league": 2,
        "max_tickets": 4, "priced": False, "book": None, "decimal": None, "derived": False,
        "ev": None, "ece_pp": 2.0, "calibration_active": True, "eligible": False,
        "qualifies": False, "suspended": False,
    }
    stamp.update(stamp_overrides or {})
    record = {
        "league": "espn:nba", "fixture_id": "f1", "sport": "nba", "market": "winner",
        "selection": "home", "probability": 0.7, "result": "pending",
        "kickoff_utc": "2026-12-29T15:00:00Z", "freeze_deadline_utc": "2026-12-29T14:00:00Z",
        "issued_at": "2026-12-29T06:00:00Z", "ticket": stamp,
    }
    record.update(overrides)
    return record


def test_capture_missing_price_gates():
    priced_fixture = _fixture(odds={"book": "DraftKings", "home": 2.0, "away": 1.8})
    now = datetime(2026, 12, 29, 13, 0, tzinfo=UTC)

    record = _record()
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is True
    assert record["ticket"]["qualifies"] is True and record["ticket"]["ev"] == pytest.approx(0.4)
    assert record["probability"] == 0.7 and record["issued_at"] == "2026-12-29T06:00:00Z"

    # Freeze-time ECE gate is honoured from the stamp, not live curves.
    record = _record({"ece_pp": 7.0})
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is True
    assert record["ticket"]["priced"] is True and record["ticket"]["eligible"] is False and record["ticket"]["qualifies"] is False

    # Suspension at freeze stays suspended.
    record = _record({"suspended": True})
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is True
    assert record["ticket"]["qualifies"] is False

    # Settled, non-pricable, post-deadline and already-priced records never change.
    record = _record(result="win")
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is False
    record = _record(market="btts", selection="Yes")
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is False
    record = _record()
    assert runner._capture_missing_price(record, priced_fixture, datetime(2026, 12, 29, 14, 30, tzinfo=UTC), None, "fixture", {}) is False
    record = _record({"priced": True, "decimal": 1.9})
    assert runner._capture_missing_price(record, priced_fixture, now, None, "fixture", {}) is False


# ---------------------------------------------------------------------------
# Unit: summary parser containers
# ---------------------------------------------------------------------------

def test_parse_summary_odds_containers():
    fixture = Fixture("espn:nba", "nba-future", "Strong", "Weak", TARGET, KICKOFF, "scheduled")
    assert parse_summary_odds(summary_payload(), fixture) == {"book": "DraftKings", "home": pytest.approx(1.5), "away": pytest.approx(2.7)}
    odds_container = summary_payload(container="odds")
    assert parse_summary_odds(odds_container, fixture)["home"] == pytest.approx(1.5)
    bet365 = [{"provider": {"name": "Bet 365"}, "homeTeamOdds": {"odds": {"value": "7/8"}}, "awayTeamOdds": {"odds": {"value": 2.4}}}]
    assert parse_summary_odds(summary_payload(offers=bet365), fixture) == {"book": "Bet365", "home": pytest.approx(1.875), "away": pytest.approx(2.4)}
    assert parse_summary_odds({}, fixture) is None
    assert parse_summary_odds(["not", "a", "dict"], fixture) is None
    assert parse_summary_odds(summary_payload(container="pickcenter", offers=[]), fixture) is None
    # Absent header id: teams + kickoff identity carries it (Bullion's
    # unproven-header-id case); absent id AND date is rejected outright.
    no_id = summary_payload()
    del no_id["header"]["competitions"][0]["id"]
    assert parse_summary_odds(no_id, fixture)["home"] == pytest.approx(1.5)
    no_id_no_date = copy.deepcopy(no_id)
    del no_id_no_date["header"]["competitions"][0]["date"]
    assert parse_summary_odds(no_id_no_date, fixture) is None

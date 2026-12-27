import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from soccer_factory.automation.source import SAST, Client, SourceError, espn_url, parse_espn

FIXTURES = Path("tests/fixtures/automation")


def test_espn_scoreboard_contract():
    day = date(2026, 12, 27)
    payload = json.loads((FIXTURES / "scoreboard-20261227.json").read_text())
    final = parse_espn(payload, day, espn_url(day))[0]
    assert (final.home, final.away, final.score, final.status) == ("Alpha", "Beta", (2, 0), "finished")
    assert final.event_id == "9001" and final.league_id == "999"
    assert final.kickoff == datetime(2026, 12, 27, 15, tzinfo=UTC)
    assert final.kickoff.astimezone(SAST).hour == 17


def test_espn_scoreboard_rejects_invalid_payload_and_non_espn_transport():
    with pytest.raises(SourceError, match="invalid payload"):
        parse_espn({"events": None}, date(2026, 12, 27), espn_url(date(2026, 12, 27)))
    with pytest.raises(SourceError, match="only ESPN"):
        Client().get("https://example.test/fixture")

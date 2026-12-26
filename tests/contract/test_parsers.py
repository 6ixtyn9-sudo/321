from datetime import datetime, timezone
import os

from src.soccer_factory.sources.soccerstats.parser import SoccerStatsParser

def load_fixture(name: str) -> bytes:
    path = os.path.join("tests", "fixtures", name)
    with open(path, "rb") as f:
        return f.read()

def test_soccerstats_matches_prematch():
    parser = SoccerStatsParser()
    content = load_fixture("soccerstats_matches_prematch.html")
    dt = datetime(2026, 7, 21, 10, 0, tzinfo=timezone.utc)
    matches = parser.parse_matches(content, dt)
    
    assert len(matches) == 5
    m1 = matches[0]
    assert m1.home_team == "Manchester United"
    assert m1.away_team == "Arsenal"
    assert m1.status == "pre-match"
    assert m1.scheduled_kickoff == datetime(2026, 7, 21, 15, 0, tzinfo=timezone.utc)
    assert m1.source_urls["soccerstats"] == "pmatch.asp?league=england&matchid=123"

def test_soccerstats_matches_live():
    parser = SoccerStatsParser()
    content = load_fixture("soccerstats_matches_live.html")
    dt = datetime(2026, 7, 21, 10, 0, tzinfo=timezone.utc)
    matches = parser.parse_matches(content, dt)
    assert len(matches) == 1
    assert matches[0].status == "live"

def test_soccerstats_matches_postponed():
    parser = SoccerStatsParser()
    content = load_fixture("soccerstats_matches_postponed.html")
    dt = datetime(2026, 7, 21, 10, 0, tzinfo=timezone.utc)
    matches = parser.parse_matches(content, dt)
    assert len(matches) == 1
    assert matches[0].status == "postponed"
    
def test_soccerstats_pmatch_complete():
    parser = SoccerStatsParser()
    content = load_fixture("soccerstats_pmatch_complete.html")
    dt = datetime(2026, 7, 21, 10, 0, tzinfo=timezone.utc)
    features = parser.parse_features(content, "match123", dt)
    assert len(features) == 1
    f = features[0]
    assert f.home_goals_scored_avg == 1.9
    assert f.home_goals_conceded_avg == 0.9
    assert f.btts_rate_home == 0.5
    assert f.over_25_rate_away == 0.5

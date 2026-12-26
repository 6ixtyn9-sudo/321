import pytest
from src.soccer_factory.discovery.crawler import BoundedCrawler
from src.soccer_factory.discovery.models import DiscoveryConfig

@pytest.fixture
def ss_config():
    return DiscoveryConfig(
        max_depth=2,
        fixture_map_soccerstats={
            "https://www.soccerstats.com/matches.asp": "soccerstats/matches_today.html",
            "https://www.soccerstats.com/matches.asp?matchday=0&daym=yesterday&matchdayn=1": "soccerstats/matches_yesterday.html",
            "https://www.soccerstats.com/matches.asp?matchday=1&matchdayn=1": "soccerstats/matches_today.html",
            "https://www.soccerstats.com/matches.asp?matchday=2&daym=tomorrow&matchdayn=1": "soccerstats/matches_tomorrow.html",
            "https://www.soccerstats.com/leagues.asp": "soccerstats/leagues.html",
            "https://www.soccerstats.com/stats.asp": "soccerstats/stats_page1.html",
            "https://www.soccerstats.com/faq.asp": "soccerstats/faq.html",
            "https://www.soccerstats.com/round_details.asp?league=ecuador&mrevid=m160&st1=13&st2=16": "soccerstats/round_details_example.html",
            "https://www.soccerstats.com/round_details.asp": "soccerstats/round_details_rich.html",
            "https://www.soccerstats.com/leagueview_team.asp": "soccerstats/leagueview_team.html",
            "https://www.soccerstats.com/stats.asp?page=10": "soccerstats/stats_page10.html",
            "https://www.soccerstats.com/homeaway.asp": "soccerstats/homeaway.html",
            "https://www.soccerstats.com/formtable.asp": "soccerstats/formtable.html",
            "https://www.soccerstats.com/table.asp?type=projected": "soccerstats/table_projection.html",
            "https://www.soccerstats.com/trends.asp": "soccerstats/trends.html",
            "https://www.soccerstats.com/teamstats.asp": "soccerstats/teamstats.html",
            "https://www.soccerstats.com/latest.asp": "soccerstats/latest.html",
            "https://www.soccerstats.com/pmatch.asp": "soccerstats/pmatch.html",
            "https://www.soccerstats.com/leagueview.asp": "soccerstats/leagueview.html"
        }
    )

def test_soccerstats_fixture_mode(ss_config):
    crawler = BoundedCrawler(config=ss_config)
    seeds = [
        "https://www.soccerstats.com/matches.asp",
        "https://www.soccerstats.com/round_details.asp?league=ecuador&mrevid=m160&st1=13&st2=16",
        "https://www.soccerstats.com/round_details.asp",
        "https://www.soccerstats.com/leagueview_team.asp",
        "https://www.soccerstats.com/stats.asp?page=10",
        "https://www.soccerstats.com/homeaway.asp",
        "https://www.soccerstats.com/formtable.asp",
        "https://www.soccerstats.com/table.asp?type=projected",
        "https://www.soccerstats.com/trends.asp",
        "https://www.soccerstats.com/teamstats.asp",
        "https://www.soccerstats.com/latest.asp",
        "https://www.soccerstats.com/pmatch.asp",
        "https://www.soccerstats.com/leagueview.asp"
    ]
    
    entries, manifest = crawler.crawl("soccerstats", seeds, mode="fixture")
    assert manifest.pages_failed == 0
    
    found_families = set(e.page_family for e in entries if e.page_family != "unknown")
    
    # Check that we parsed all expected families from the seeds and links inside them
    assert "round_details" in found_families
    assert "leagueview_team" in found_families
    assert "home_away" in found_families
    assert "form_table" in found_families
    assert "projected_points" in found_families
    assert "trends" in found_families
    assert "team_stats" in found_families
    assert "league_latest" in found_families
    assert "match_preview" in found_families
    assert "league_view" in found_families

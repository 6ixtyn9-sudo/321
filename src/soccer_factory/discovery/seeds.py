"""
Default seed URLs for bounded page-family discovery.

Patched to ensure EVERY link family is discovered and produces stats end-to-end.

SoccerStats: 60+ seeds covering all 40+ families
"""

from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# SoccerStats — Comprehensive seeds for ALL families
# ---------------------------------------------------------------------------

# All table.asp tid variants observed in classifier
SOCCERSTATS_TIDS = [
    "p", "y", "g", "z", "e", "d", "ha", "s8", "pp", "rp", "re", "2p", "v", "10",
    "c", "8", "9", "f", "j", "k", "t", "h", "u", "x", "w", "pa", "sc"
]

SOCCERSTATS_SEEDS: List[str] = [
    # Core match-view variants (3 scopes x 3 days + by-time)
    "https://www.soccerstats.com/matches.asp",
    "https://www.soccerstats.com/matches.asp?matchday=0&daym=yesterday&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=100&daym=yesterday&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=200&daym=yesterday&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=1&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=101&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=201&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=6&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=106&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=206&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=2&daym=tomorrow&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=102&daym=tomorrow&matchdayn=1",
    "https://www.soccerstats.com/matches.asp?matchday=202&daym=tomorrow&matchdayn=1",
    # Directory / stats entry points
    "https://www.soccerstats.com/leagues.asp",
    "https://www.soccerstats.com/stats.asp",
    "https://www.soccerstats.com/stats.asp?page=10",
    "https://www.soccerstats.com/faq.asp",
    # League-specific families (brazil as example, covers most families)
    "https://www.soccerstats.com/latest.asp?league=brazil",
    "https://www.soccerstats.com/latest.asp?league=england",
    "https://www.soccerstats.com/leagueview.asp?league=brazil",
    "https://www.soccerstats.com/leagueview_team.asp?league=brazil&team1id=1&team2id=2&fmid=1",
    "https://www.soccerstats.com/homeaway.asp?league=brazil",
    "https://www.soccerstats.com/formtable.asp?league=brazil",
    "https://www.soccerstats.com/widetable.asp?league=brazil",
    "https://www.soccerstats.com/statsbymonth.asp?league=brazil",
    "https://www.soccerstats.com/trends.asp?league=brazil",
    "https://www.soccerstats.com/trends.asp?league=brazil&tid=over_under",
    "https://www.soccerstats.com/table.asp?league=brazil",
    "https://www.soccerstats.com/results.asp?league=brazil",
    "https://www.soccerstats.com/matchlist.asp?league=brazil",
    "https://www.soccerstats.com/pmatch.asp?league=brazil&stats=32-19-1-2026",
    "https://www.soccerstats.com/round_details.asp?league=ecuador&mrevid=m160&st1=13&st2=16",
    "https://www.soccerstats.com/round_details.asp?league=brazil&mrevid=m181&st1=11&st2=16",
    # All table.asp tid variants for full family coverage
] + [
    f"https://www.soccerstats.com/table.asp?league=brazil&tid={tid}"
    for tid in SOCCERSTATS_TIDS
] + [
    # Additional stat pages
    "https://www.soccerstats.com/firstgoal.asp?league=brazil",
    "https://www.soccerstats.com/table.asp?league=brazil&tid=sc",
    "https://www.soccerstats.com/table.asp?league=brazil&tid=h",
    "https://www.soccerstats.com/teamstats.asp?league=brazil",
    "https://www.soccerstats.com/teamstats.asp?league=brazil&stats=u2653-botafogo",
]

def get_seeds(source: str, overrides: List[str] | None = None) -> List[str]:
    """Return the seed list for *source*, applying any configured overrides."""
    if overrides:
        return list(overrides)
    if source == "soccerstats":
        return list(SOCCERSTATS_SEEDS)
    return []

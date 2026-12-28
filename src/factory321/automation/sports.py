"""Supported ESPN sports and their stable automation identities."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sport:
    key: str
    label: str
    path: str
    espn_id: str
    league_id: str
    min_team_games: int
    home_advantage: float
    # Fixed reference total for winner x over/under combos, rounded to .5 so
    # totals can never push. Approximate current league-average totals; the
    # model mean/sd and baselines are re-estimated from live history each
    # run, so the line is a reference point, not a forecast.
    total_line: float | None = None
    total_sd_floor: float = 0.0


# espn_id is the uid sport marker where verified (nba "40", nfl "20";
# soccer "600" lives in source.py). The nhl value is NOT a verified marker:
# live hockey boards carry a different numeric marker on every event
# (observed 2026-12-28). parse_espn's winner-sport check only uses these
# ids to detect cross-sport leakage, never as an exact-match allowlist,
# so the unverified nhl value is harmless.
SPORTS = {
    "nba": Sport("nba", "NBA", "basketball/nba", "40", "46", 5, 55.0, total_line=226.5, total_sd_floor=12.0),
    "nfl": Sport("nfl", "NFL", "football/nfl", "20", "28", 3, 45.0, total_line=43.5, total_sd_floor=7.0),
    "nhl": Sport("nhl", "NHL", "hockey/nhl", "7", "7", 5, 45.0, total_line=5.5, total_sd_floor=1.0),
}
# Presentation branding only (report/picks headings say 321). The identity
# keys themselves ("soccer" in SUPPORTED_SPORTS/SPORT_ALIASES/league_sport,
# espn:<id> league keys, soccer:* calibration scopes) are load-bearing for
# frozen-pick provenance and must never be renamed.
SPORT_LABELS = {"soccer": "321", "nba": "Basketball · NBA", "nfl": "American football · NFL", "nhl": "Ice hockey · NHL"}
SPORT_ALIASES = {
    "soccer": "soccer", "football": "soccer", "basketball": "nba", "nba": "nba",
    "american-football": "nfl", "american football": "nfl", "nfl": "nfl",
    "hockey": "nhl", "ice-hockey": "nhl", "ice hockey": "nhl", "nhl": "nhl",
}
SUPPORTED_SPORTS = ("soccer", "nba", "nfl", "nhl")


def requested_sports(value: str | list[str] | tuple[str, ...] = "all") -> tuple[str, ...]:
    """Resolve a sports filter.

    The default is all sports (soccer, NBA, NFL and NHL). The NBA/NFL/NHL
    winner models remain experimental and unvalidated on live outcomes, so their
    picks are labelled as such; pass an explicit sports list (for example
    ``"soccer"``) to narrow a run.
    """
    if isinstance(value, str):
        tokens = [item.strip().lower() for item in value.split(",") if item.strip()]
    else:
        tokens = [str(item).strip().lower() for item in value if str(item).strip()]
    if not tokens or tokens == ["all"]:
        return SUPPORTED_SPORTS
    if "all" in tokens:
        raise ValueError("sports filter 'all' cannot be combined with other sports")
    unknown = [token for token in tokens if token not in SPORT_ALIASES]
    if unknown:
        raise ValueError(f"unknown sport(s): {', '.join(unknown)}; choose {', '.join(SUPPORTED_SPORTS)}")
    selected = {SPORT_ALIASES[token] for token in tokens}
    return tuple(sport for sport in SUPPORTED_SPORTS if sport in selected)


def league_sport(key: str) -> str:
    for sport in SPORTS:
        if key in {sport, f"espn:{sport}"}:
            return sport
    return "soccer"


def sport_label(sport: str) -> str:
    return SPORT_LABELS.get(sport, sport)

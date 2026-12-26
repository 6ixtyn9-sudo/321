# Test Fixtures Documentation

This document describes all sanitized, source-faithful test HTML fixtures used for contract and integration testing.

## Fixture Inventory

| Fixture Name | Source URL Pattern | Page Type | State | Expected Parser Output | Intentionally Simplified Fields | Unavailable Fields |
|--------------|--------------------|-----------|-------|------------------------|---------------------------------|-------------------|
| `soccerstats_matches_prematch.html` | `https://www.soccerstats.com/matches.asp?matchday=1` | Daily Fixture List | pre-match | 5 `Match` objects (3 PL, 1 La Liga, 1 Unmatched). Scheduled times parsed. | Ad containers, navigation headers removed; exact `table#btable` structure preserved. | Detailed H2H stats (on pmatch page). |
| `soccerstats_matches_live.html` | `https://www.soccerstats.com/matches.asp?matchday=1` | Daily Fixture List | live | 1 `Match` object, status="live" (detected via `55'` minute tag). | Single row snippet with red font minute indicator. | Event timeline. |
| `soccerstats_matches_postponed.html` | `https://www.soccerstats.com/matches.asp?matchday=1` | Daily Fixture List | postponed | 1 `Match` object, status="postponed" (detected via `P-P`). | Preserves `P-P` indicator in time cell. | Rescheduled date. |
| `soccerstats_matches_malformed.html` | `https://www.soccerstats.com/matches.asp?matchday=1` | Daily Fixture List | malformed | 0 `Match` objects (fails closed gracefully on missing columns). | Single truncated row. | Team names, stats link. |
| `soccerstats_pmatch_complete.html` | `https://www.soccerstats.com/pmatch.asp?league=england&matchid=123` | Match Detail Stats | pre-match / complete | 1 `Features` object (GF, GA, BTS%, 2.5+%, PPG, GP sample size). | Preserves `table.sortable` for home and away stats. | Player-level stats. |
| `soccerstats_pmatch_missing_stats.html` | `https://www.soccerstats.com/pmatch.asp?league=england&matchid=999` | Match Detail Stats | malformed / missing | 0 `Features` objects (fails closed on missing stat tables). | Empty container divs. | All team stat tables. |

## DOM Fidelity Confirmation

All fixtures retain realistic HTML selectors, class names, table nesting, and attribute structures observed on production SoccerStats sites:
- **SoccerStats**: `table#btable`, `tr.trow3` (competition header), `tr.trow8` (match row), `a[href*="pmatch.asp"]` (link), `table.sortable` (stat tables).

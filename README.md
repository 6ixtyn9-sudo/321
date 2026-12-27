# 321 Sports Analytics Platform

A robust, production-oriented analytics platform focusing exclusively on analytical modeling. The autonomous workflow uses ESPN for global soccer, NBA basketball and NFL American football; the separate legacy SoccerStats collection pipeline remains available. **[Open the single plain-text picks file](data/PICKS.txt)** directly from the data root for all frozen picks and SAST kickoffs.

> **⚠️ NON-GOALS**: This is NOT a betting system.
> - No odds are collected or calculated.
> - No Polymarket data is used.
> - No ROI, CLV, staking, or profit metrics are used.
> - No prediction is guaranteed. The system may return "no prediction".
> - Live and finished data are strictly separated from pre-match data.

---

## Quick Start

```bash
git clone https://github.com/6ixtyn9-sudo/321.git
cd 321
pip install -e .[dev]
cp .env.example .env
```

### Fixture Mode (default, no network calls)

```bash
python -m soccer_factory.cli run-daily --date 2026-07-23 --mode fixture
```

### Live Collection (requires confirmation)

```bash
export CONTACT_EMAIL=you@example.com
python -m soccer_factory.cli collect --date 2026-07-23 --mode live --confirm-live --max-previews 24
python -m soccer_factory.cli validate --date 2026-07-23 --mode live --confirm-live
python -m soccer_factory.cli build-features --date 2026-07-23
python -m soccer_factory.cli predict --date 2026-07-23
python -m soccer_factory.cli freeze --date 2026-07-23
```

### Autonomous GitHub Actions automation (global)

[`.github/workflows/soccer-automation.yml`](.github/workflows/soccer-automation.yml) runs automatically on the default branch every three hours at `17 */3 * * *` UTC (approximately 02:17, 05:17, 08:17, 11:17, 14:17, 17:17, 20:17 and 23:17 SAST; GitHub may delay scheduled jobs). The schedule and optional manual dispatch both default to `auto`, `live`, all supported sports (soccer, NBA and NFL), `all` discovered leagues and three SAST dates starting today. The workflow and CLI support any window from 1 to 14 days; no user action is required for scheduled runs.

- Live automation uses ESPN as its only provider: global soccer competitions are discovered dynamically; NBA basketball and NFL American football use their league scoreboards. It does not contact SoccerStats or Jina, so their known HTTP 403s are not generated. ESPN's alternate public host is tried if its primary host returns 403; if both fail, the actual provider error is still reported rather than hidden.
- `--sports all` (the default) enables soccer, NBA and NFL; use `--sports soccer`, `--sports nba,nfl` or `--sports basketball,american-football` to narrow the run. Soccer league filters remain generic country/league/path substrings, for example `england` or `scotland/premiership`; `--leagues nba` or `--leagues nfl` also works.
- Soccer retains its 1X2, double chance, over/under 2.5 and both-teams-to-score markets. NBA/NFL use a separate 120-day weighted Elo winner model (including overtime); NBA requires five prior games per team, NFL three, and both require 30 league results. NBA ties are not treated as finals; NFL ties are a possible outcome and a home/away selection does not win on a tie. The NBA/NFL model is explicitly experimental and unvalidated on live outcomes; no sport is claimed optimal. No odds, staking or ROI are used.
- Predictions are frozen once per source fixture ID and never reissued retroactively; matching fixtures across legacy SoccerStats and ESPN are not frozen twice. The durable ledger, `data/automation/ledger.json`, is the existing decision receipt: it stores the fixture identity, selection, model/baseline/edge and issue timestamp. The single human-readable picks file is `data/PICKS.txt`, directly in the data root; it groups all frozen picks by SAST date and refreshes grades without rotating decisions. `latest.txt` and `latest.md` are diagnostic reports, and `auto_tickets_performance.txt` is the plain performance view; they do not repeat selections. The active workflow stages `data/PICKS.txt`.
- `auto` predicts and settles; `predict` only freezes; `settle` only grades existing frozen records; `benchmark` runs walk-forward diagnostics without writing the canonical ledger or picks file. Missing finals stay pending, source disagreement is held, and explicit cancellation/abandonment is void. Soccer regulation is 90 minutes plus stoppage; extra time/penalties are not silently treated as regulation. A successful empty scan records `NO PICKS` in the existing ledger; provider failure is explicitly `UNAVAILABLE`, not a no-pick decision. Picks freeze individually on their first qualifying pre-match scan, so future dates can accumulate distinct fixtures without changing earlier selections; 321 does not impose a betting-system cutoff.
- Fixture mode is an offline synthetic smoke test and cannot write the canonical ledger. It uses a single generic soccer directory/history fixture, not league-specific files. Manual dispatch remains available for overrides and troubleshooting, not for normal operation.

```bash
# Offline demonstration; writes only to /tmp
python -m soccer_factory.cli automation --action auto --mode fixture --date 2026-12-27 --as-of 2026-12-26T10:00:00Z --state /tmp/soccer-ledger.json --output /tmp/soccer-reports

# Live (explicit confirmation); soccer, NBA and NFL, today + 2 SAST dates
python -m soccer_factory.cli automation --action auto --mode live --confirm-live

# Live NBA and NFL only
python -m soccer_factory.cli automation --action auto --mode live --confirm-live --sports nba,nfl

# Live walk-forward benchmark; does not write the canonical ledger
python -m soccer_factory.cli automation --action benchmark --mode live --confirm-live --sports nba,nfl --output /tmp/321-sports-benchmark
```

The model reports Brier scores against a smoothed league baseline and marks fewer than 30 comparable observations as `insufficient_sample`. It does not claim to outperform Edge Factory, Bullion or Ma Golide without comparable frozen predictions and outcomes.

### Automatic probability feedback

- The existing runner learns from two sources: settled frozen picks in the durable ledger and point-in-time replays of available historical finals. Replays use only earlier SAST dates; a same-day replay result is never used. `auto` settles known results before issuing new picks, so an explicitly settled same-day result can inform later pre-match picks, but never a retroactive pick. Future or retroactive issue timestamps are excluded; results without a settlement timestamp require a six-hour gap after a known kickoff. Duplicate event/market/selection observations are counted once, conflicting duplicate outcomes are excluded, and frozen scores must agree with their recorded outcome. Frozen decisions and published probabilities are never rewritten.
- Reliability covers the full 0%–100% probability band in 11 ten-point anchors (0%, 10%, …, 100%) for soccer 1X2, double chance, over/under 2.5 and BTTS, and for NBA/NFL winners. It activates only after 20 distinct fixtures for a sport/market and at least 10 selection-outcome observations in a band; bands without evidence in the effective scope retain the raw probability. Adjacent supported anchors interpolate, with a continuous fade to raw at an unsupported boundary. A 10-observation prior at each band midpoint shrinks corrections. Soccer can fall back to pooled market evidence when an individual market is below the fixture minimum; the contributing markets are reported and a direct active market takes precedence. Linked soccer markets and binary outcomes retain coherent probabilities; binary markets combine evidence from both supported outcomes, and an unsupported selection can change as a complement. Its raw probability and the linked adjustment are still recorded.
- Every band reports its sample, observed win rate, mean raw probability, observed error, adjusted anchor and observed/adjusted ranks. Adjacent-band comparisons and all observed rank inversions are reported across the full band; `latest.json` also includes every pairwise comparison. 50% versus 60% is only one example, not the scope. The adjusted probability is used for selection gates and edge versus the unchanged league baseline. New ledger records keep both raw and adjusted probabilities plus calibration evidence; legacy records and frozen decisions remain unchanged. The ledger stores the latest calibration summary, so an active scope survives a temporary history outage when current evidence is insufficient; fresh active evidence overrides it. `latest.txt`, `latest.json` and `auto_tickets_performance.txt` expose the feedback, and `benchmark` compares raw and calibrated Brier scores using only prior dates for each historical prediction. The full-band ECE is descriptive, not independent validation; this is an analytical correction, not proof of accuracy or a guarantee.

---

## CLI Commands

| Command | Description |
|---------|-------------|
| `collect` | Fetch fixture HTML (fixture copy or live HTTP) |
| `validate` | Parse collected HTML → matches, features |
| `extract-results` | Losslessly extract result-detail pages from a collection run |
| `extract-details` | Losslessly extract match detail pages from a collection run |
| `build-features` | Feature building + identity reconciliation |
| `predict` | Generate baseline predictions (1X2, Double Chance, O/U 2.5, BTTS) |
| `freeze` | Freeze predictions into a dated, immutable report |
| `grade` | Walk-forward evaluation (stub until ≥500 matches/league) |
| `report` | Print pipeline stage manifests |
| `health-check` | System status summary |
| `smoke-test` | Live HTTP smoke test (requires `--confirm-live`) |
| `discover` | Bounded page-family discovery on a source |
| `catalog` | Print catalog summary for a source |
| `run-daily` | Full pipeline: collect → validate → build-features → predict → freeze → grade → report |
| `automation` | ESPN-only global soccer, NBA and NFL discovery, prediction/settlement, durable ledger and walk-forward benchmark |

### Common Flags

| Flag | Description |
|------|-------------|
| `--date YYYY-MM-DD` | Target date |
| `--as-of ISO8601` | Deterministic as-of timestamp |
| `--mode fixture\|live` | Run mode (default: fixture) |
| `--confirm-live` | Acknowledge live HTTP execution |
| `--max-previews N` | Max SoccerStats preview pages (default: 20) |
| `--run-id UUID` | Scope to a specific collection run |
| `--browser-fallback` | Compare HTTP vs Playwright; keep fuller page |

---

## Lifecycle Tracking

Live collection runs produce a `fixture_links.jsonl` that records per-fixture:

```json
{
  "match_id": "...",
  "home_team": "Manchester Utd",
  "away_team": "Arsenal",
  "status": "pre-match",
  "observed_at_utc": "2026-07-23T10:00:00+00:00",
  "kickoff_utc": "2026-07-23T14:00:00+00:00",
  "kickoff_confidence": "explicit_pmatch_utc",
  "lifecycle_state": "scheduled",
  "pre_match_eligible": true,
  "scope": "home_away",
  "detail_url": "https://www.soccerstats.com/pmatch.asp?...",
  "preview_snapshot_path": "data/raw/soccerstats/{run_id}/pmatch_preview_001.html"
}
```

The lifecycle state machine (`sources/soccerstats/lifecycle.py`) classifies each observation using:
- Source status (`pre-match`, `live`, `finished`, `postponed`)
- Observation timestamp vs. kickoff UTC
- Final-result evidence flag

A fixture is only `pre_match_eligible` when `lifecycle_state == "scheduled"` AND `observed_at < kickoff_utc`.

---

## Data Flow

```
SoccerStats (HTML) ──→ collect ──→ validate ──→ build-features ──→ predict ──→ freeze
```

Data directories:
- `data/raw/` — Immutable HTML snapshots (SHA-256 deduped)
- `data/interim/` — Parsed matches, features
- `data/processed/` — Joined records, reconciliation log, predictions
- `data/reports/` — Frozen dated reports
- `data/catalog/` — Bounded discovery outputs (fixture mode)
- `data/catalog_live_audit_v2/` — Bounded discovery outputs (live mode)

---

## Evaluation and data contracts

The automation ledger records fixture identity, kickoff, market, selection, raw and adjusted probabilities, baseline, edge, model version and issue timestamp. Settlement records preserve the verified score, result and settlement timestamp when available. Pydantic contracts live in `src/soccer_factory/schemas/`; the automation runner and its tests are under `src/soccer_factory/automation/` and `tests/unit/`. Historical evaluation is chronological walk-forward, not a random split. The legacy bounded-discovery catalog remains available under `data/catalog/` in fixture mode.

---

## Known Limitations

- The legacy `collect`/`run-daily` pipeline still has its original SoccerStats fixture and date-window limitations; it is not used by the ESPN-only `automation` command.
- Playwright fallback is disabled by default.
- Prediction accuracy is not established against external reference projects without comparable frozen data; the automation benchmark reports its own internal baseline and sample size. NBA/NFL winner models are new and should be evaluated before relying on them.
- ESPN coverage is limited to what it publishes. The alternate ESPN host is tried on HTTP 403; if ESPN itself remains unavailable, the report records the actual failure and the next scheduled run retries. No provider can guarantee that every future HTTP response will succeed.

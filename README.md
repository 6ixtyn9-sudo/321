# 321 Soccer Analytics Platform

A robust, production-oriented, red-team-engineered soccer statistics platform focusing exclusively on analytical modeling. Collects public HTML data from SoccerStats with a global ESPN fallback, normalizes entities, builds features, and generates predictions using transparent baseline models.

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

[`.github/workflows/soccer-automation.yml`](.github/workflows/soccer-automation.yml) runs automatically on the default branch every three hours at `17 */3 * * *` UTC (approximately 02:17, 05:17, 08:17, 11:17, 14:17, 17:17, 20:17 and 23:17 SAST; GitHub may delay scheduled jobs). The schedule and optional manual dispatch both default to `auto`, `live`, `all` discovered leagues and three SAST dates starting today. The workflow and CLI support any window from 1 to 14 days; no user action is required for scheduled runs.

- Discovers leagues from SoccerStats' global league directory; there is no hard-coded league list or per-league implementation. Matchlists are fetched concurrently for all matching leagues (six workers by default). Optional filters are generic country/league/path substrings, for example `england` or `scotland/premiership`.
- If direct SoccerStats access is denied or challenged, the workflow tries public Jina Reader in its default Markdown mode (no key or HTML override), then SoccerStats' public sitemap. Jina's URL provenance is checked and challenge/empty responses are rejected; failed matchlist probes are bounded so a blocked relay cannot stall global discovery. If SoccerStats still cannot supply coverage, ESPN dynamically discovers active competitions and loads up to 120 days of global history; its alternate public host is also tried on HTTP 403. ESPN fallback is labeled in the report; it is not a bookmaker or odds source, and coverage is limited to what ESPN publishes.
- Predictions are frozen once per source fixture ID and never reissued retroactively; matching fixtures across SoccerStats and ESPN are not frozen twice. The durable ledger is `data/automation/ledger.json`; live runs commit it and metrics back to the selected branch. Reports and source snapshots are uploaded as a 30-day workflow artifact; latest JSON/Markdown is also committed for live prediction/settlement runs.
- `auto` predicts and settles; `predict` only freezes; `settle` only grades existing frozen records; `benchmark` runs walk-forward diagnostics without writing the canonical ledger. Missing finals stay pending, source disagreement is held, and explicit cancellation/abandonment is void. Regulation is 90 minutes plus stoppage; extra time/penalties are not silently treated as regulation.
- Fixture mode is an offline synthetic smoke test and cannot write the canonical ledger. It uses a single generic directory/history fixture, not league-specific files. Manual dispatch remains available for overrides and troubleshooting, not for normal operation.

```bash
# Offline demonstration; writes only to /tmp
python -m soccer_factory.cli automation --action auto --mode fixture --date 2026-12-27 --as-of 2026-12-26T10:00:00Z --state /tmp/soccer-ledger.json --output /tmp/soccer-reports

# Live (explicit confirmation); all discovered leagues, today + 2 SAST dates
python -m soccer_factory.cli automation --action auto --mode live --confirm-live
```

The model reports Brier scores against a smoothed league baseline and marks fewer than 30 comparable observations as `insufficient_sample`. It does not claim to outperform Edge Factory, Bullion or Ma Golide without comparable frozen predictions and outcomes.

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
| `automation` | Global SoccerStats/ESPN discovery, automatic prediction/settlement, durable ledger and walk-forward benchmark |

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

## Architecture Docs

| Document | What it covers |
|----------|---------------|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Full architecture, pipeline stages, data contracts, schemas, operations, model card, CLI reference |
| [docs/HISTORICAL_EVALUATION.md](docs/HISTORICAL_EVALUATION.md) | Roadmap, status, walk-forward evaluation plan, required ledger fields |
| [docs/SOURCE_CATALOG.md](docs/SOURCE_CATALOG.md) | Bounded discovery catalog structure and interpretation |
| [docs/TEST_FIXTURES.md](docs/TEST_FIXTURES.md) | Test HTML fixture inventory and DOM fidelity |

---

## Known Limitations

- The legacy `collect`/`run-daily` pipeline still has its original fixture and date-window limitations; the new `automation` command discovers leagues globally from SoccerStats.
- Playwright fallback is disabled by default.
- Prediction accuracy is not established against external reference projects without comparable frozen data; the automation benchmark reports its own internal baseline and sample size.
- Public SoccerStats availability and HTML layout can change; Jina Reader Markdown, the sitemap and global ESPN fallback are attempted automatically. The report records the transport and raw Jina Markdown (including its provenance header) when it succeeds. Individual fetch failures are warnings; if neither provider can supply usable coverage, the run reports an error and the next scheduled run retries.

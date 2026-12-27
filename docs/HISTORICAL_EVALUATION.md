# Historical Evaluation & Roadmap

> **Status**: The 321 platform is a verified, fixture-tested MVP with baseline prediction capability. **Prediction accuracy is not yet established** — walk-forward backtesting against frozen pre-match snapshots and graded final results is required before any accuracy claims can be made.

---

## Where We Are

The MVP foundation is complete:

- ✅ **Bounded discovery** — Safe page-family enumeration without exhaustive crawling
- ✅ **Live collection** — SoccerStats index + preview + result collection with lifecycle tracking
- ✅ **Fixture links** — `fixture_links.jsonl` with `lifecycle_state`, `kickoff_utc`, `pre_match_eligible`
- ✅ **Data schemas** — Pydantic-validated contracts for every stage
- ✅ **Parsers** — SoccerStats (index + preview)
- ✅ **Baseline model** — PPG heuristic for 1X2, Double Chance, O/U 2.5, BTTS
- ✅ **Identity matcher** — Fuzzy team matching with quarantine for ambiguous entities
- ✅ **Leakage protection** — `collected_at < kickoff_utc` enforced
- ✅ **Confidence grading** — A/B/C/X based on sample size
- ✅ **Run isolation** — Each live collection run is fully self-contained
- ✅ **Regression baselines** — Canonical hashes prove zero downstream drift
- ✅ **Test coverage** — 80%+ with `--cov-fail-under=80`

## Where We're Going

### Phase 1: Historical Validation (current focus)

1. **Accumulate ≥500 pre-match snapshots per league** via daily live collection
2. **Freeze predictions** before kickoff (immutable ledger records)
3. **Collect results** post-match via SoccerStats result-detail pages
4. **Walk-forward grade** each prediction against actual outcome
5. **Produce calibration curves** and Brier/Log-Loss per market. The ESPN automation now produces a regularised reliability curve across the whole 0%–100% band (11 ten-point anchors) and dynamically applies supported bands to new picks; it compares raw/calibrated Brier in its walk-forward benchmark. The legacy collection pipeline's ≥500 pre-match snapshots and independent validation remain outstanding.

#### Full-band feedback diagnostics

- Soccer 1X2, double chance, over/under 2.5 and BTTS and NBA/NFL winners each have separate scopes. A scope needs 20 distinct fixtures and a band needs 10 selection-outcome observations; bands without evidence in the effective scope retain raw probabilities. Adjacent supported anchors interpolate and fade to raw at an unsupported boundary. Soccer can fall back to pooled market evidence; contributing markets are reported and direct active scopes take precedence.
- Every band reports observed wins/sample, win rate, mean raw probability, observed error in percentage points, adjusted anchor and observed/adjusted ranks. The reports include all adjacent comparisons and all observed pairwise rank inversions, not just 50% versus 60%; `latest.json` includes all 55 band pairs. Ties share a rank; adjusted ranks can differ from observed ranks because of shrinkage. No global monotonicity is imposed.
- Full-band ECE is the observation-weighted absolute difference between observed win rate and mean raw probability; it is descriptive and not an independent accuracy claim. `max_calibration_error` is the maximum gap among directly supported bands. Linked soccer markets and binary outcomes preserve coherent distributions; binary markets combine both supported outcomes by sample size, and a raw-unsupported selection can change as a complement, with its raw value and linked adjustment retained in the audit.

### Phase 2: Evaluation Infrastructure

| Metric | Target | When |
|--------|--------|------|
| Brier Score per market | ≤0.25 | ≥500 matches/league |
| ECE across deciles | ≤0.10 | ≥500 matches/league |
| Accuracy (1X2) | TBD | ≥1000 matches |

### Phase 3: Model Improvements (only after Phase 1+2)

- Feature engineering improvements
- Alternative model approaches
- Market expansion (corners, cards, HT/FT, Asian handicap, player props)
- **Live betting / trading is explicitly out of scope** — permanently prohibited

---

## Required Ledger Fields for Historical Prediction Quality

Every recorded prediction MUST capture these fields for walk-forward evaluation:

| Field | Type | Description |
|-------|------|-------------|
| `snapshot_id` | VARCHAR | Raw HTML snapshot ID |
| `prediction_id` | VARCHAR | Frozen prediction record ID |
| `match_id` | VARCHAR | Canonical match ID |
| `collected_at` | TIMESTAMP | Pre-match collection (MUST be < `scheduled_kickoff`) |
| `prediction_timestamp` | TIMESTAMP | Prediction freeze timestamp |
| `scheduled_kickoff` | TIMESTAMP | Official kickoff |
| `market` | VARCHAR | 1X2, double_chance, over25, btts |
| `selection` | VARCHAR | Predicted selection |
| `model_probability` | DOUBLE | Internal model probability |
| `confidence_grade` | VARCHAR | A, B, C, X |
| `final_score` | VARCHAR | Verified final score (e.g. `2-1`) |
| `actual_outcome` | VARCHAR | Verified 1X2 outcome (`1`, `X`, `2`) |
| `market_settled_result` | BOOLEAN | True if prediction correct |
| `parser_version` | VARCHAR | Parser version |
| `model_version` | VARCHAR | Model version |

---

## Scope Restrictions

Until historical evaluation is complete:
- **No additional markets** (corners, cards, HT/FT, Asian handicap, player props)
- **No live betting / real-time trading** execution
- All predictions remain **experimental baseline estimates**

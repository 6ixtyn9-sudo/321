# 321 Sports Analytics

ESPN-only sports analytics. Soccer uses the dynamic form model; NBA and NFL retain their separate experimental ESPN winner models. Open `data/PICKS_YYYY-MM-DD.txt` directly from the data root: there is one file per South Africa Standard Time (SAST) kickoff date, and each file contains only that date. Diagnostic reports are separate and do not repeat picks.

> This is not a betting system. No bookmaker odds, staking, ROI or guaranteed outcomes are used. A prediction can be unavailable or held; no sport is claimed optimal.

## Quick start

```bash
pip install -e '.[dev]'

# Offline ESPN fixture; never writes the canonical ledger or picks
python -m soccer_factory.cli automation --action auto --mode fixture --date 2026-12-27 --as-of 2026-12-26T10:00:00Z --fixture-dir tests/fixtures/automation --state /tmp/321-ledger.json --output /tmp/321-reports

# Live ESPN scan; explicitly requires confirmation
python -m soccer_factory.cli automation --action auto --mode live --confirm-live
```

## Soccer model

- The soccer model uses a 120-day weighted, regularised league model and a dynamic last-five-games form signal. Recent overall and matching venue results are weighted with a 28-day half-life; venue samples exclude neutral-site games. The model records games, wins/draws/losses, scoring/conceding and goals for/against. Form is shrunk toward the seasonal model and contributes at most 30% when both teams have sufficient evidence.
- The existing ESPN machinery discovers leagues and loads history; there are no hard-coded teams or manual overrides. The model refreshes from newly available ESPN history and never uses a same-day historical result for a pre-match forecast.
- Markets are 1X2, double chance (1X/X2/12), over/under 2.5, BTTS and **1X2 + over/under 2.5** and **1X2 + BTTS**. Combination probabilities are joint score distributions, not independent multiplication; both legs must win. A combo must clear a 45% probability and 8-point baseline-edge gate, and both component markets must support it. Singles use their existing probability gates and a 5-point minimum edge. Selection also weighs recent/venue evidence and draw protection; an outright favorite is preferred when it is clearly supported. One highest-ranked market is published per fixture; a combo is published when it ranks highest, not as an extra pick. The picks file states when no combo met the gates; already frozen singles are never rewritten as combos.
- Soccer settlement is regulation only (90 minutes plus stoppage); extra time/penalties are not silently used. ESPN’s alternate public host is tried on HTTP 403. If ESPN remains unavailable, the report records the failure; it does not fall back to another provider.

## Automation

- `--sports all` enables soccer, NBA and NFL; use `--sports soccer`, `--sports nba,nfl` or `--sports basketball,american-football` to narrow the run. `--leagues` accepts comma-separated country, competition or path filters; `--leagues nba` or `--leagues nfl` also works.
- `auto` predicts and settles; `predict` only freezes; `settle` only grades current frozen records; `benchmark` evaluates walk-forward without writing the canonical ledger or picks. The horizon is 1–14 SAST dates. Missing finals remain pending, ambiguity is held and explicit cancellation/abandonment is void.
- Each ESPN fixture is frozen once, never retroactively. New distinct fixtures can be added until 60 minutes before kickoff by default; `--freeze-before-minutes` accepts 0–1440 minutes (for example, `1440` closes picks one day before kickoff). Existing frozen decisions stay visible and never rotate, including after the cutoff. If the soccer model changes, old soccer decisions and their calibration feedback are not republished. NBA/NFL models are independent and are not reset by soccer model changes.
- The durable ledger is `data/automation/ledger.json`. It stores fixture identity, kickoff, model version, selection, raw and adjusted probabilities, baseline, edge, form, selection evidence, issue timestamp and freeze deadline for new decisions. Human-readable picks are separate files named `data/PICKS_YYYY-MM-DD.txt` by SAST kickoff date; scans preserve files for other dates with current ledger decisions. `latest.txt`, `latest.md`, `latest.json` and `auto_tickets_performance.txt` are diagnostics, not duplicate picks.
- Fixture mode uses `tests/fixtures/automation/events.json`, an offline ESPN-shaped snapshot. It cannot write canonical state. It supports soccer; NBA/NFL tests use offline ESPN clients, and live NBA/NFL use their own ESPN scoreboards.

### Probability feedback and evaluation

The existing calibration machinery learns from settled current frozen picks and point-in-time historical replays. It reports full-band reliability at 10-point anchors, supports direct and linked soccer markets, and preserves coherent 1X2/double-chance and binary probabilities. Combo markets have their own scopes; their marginals remain linked to calibrated 1X2 and goals/BTTS. Feedback activates after 20 distinct fixtures and 10 observations in a band. Unsupported bands retain raw probabilities. The ledger retains the latest current-model summary so active feedback survives a temporary history outage; old soccer feedback is not restored into a new soccer model.

Walk-forward Brier scores compare the model and a smoothed league baseline; fewer than 30 comparable observations is `insufficient_sample`. Calibration and Brier scores are diagnostics, not independent proof of accuracy.

### NBA and NFL

NBA/NFL use a separate 120-day weighted Elo winner model, including overtime. NBA requires five prior games per team and NFL three; both require 30 league results. NBA ties are not treated as finals; NFL ties are possible and a home/away selection does not win on a tie. These models remain experimental and unvalidated on live outcomes.

## GitHub Actions

[`.github/workflows/soccer-automation.yml`](.github/workflows/soccer-automation.yml) runs every three hours at `17 */3 * * *` UTC (approximately 02:17, 05:17, 08:17, 11:17, 14:17, 17:17, 20:17 and 23:17 SAST; GitHub may delay scheduled jobs). Scheduled and manual runs default to `auto`, live, all sports, all discovered leagues and three SAST dates starting today. The workflow runs the ESPN tests and persists one picks file per kickoff date plus the ledger, metrics and diagnostic reports.

## Tests

```bash
python -m pytest -q
```

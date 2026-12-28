# 321 Sports Analytics

ESPN-only sports analytics. The 321 model covers soccer with a dynamic form model; NBA, NFL and NHL retain their separate experimental ESPN winner models. All four sports are scanned by default; see below for how to narrow a run. Open `data/PICKS_YYYY-MM-DD.txt` directly from the data root: there is one file per South Africa Standard Time (SAST) kickoff date, and each file contains only that date. Diagnostic reports are separate and do not repeat picks.

> This is not a betting system. No bookmaker odds, staking, ROI or guaranteed outcomes are used. A prediction can be unavailable or held; no sport is claimed optimal.

## Quick start

```bash
pip install -e '.[dev]'

# Offline ESPN fixture; never writes the canonical ledger or picks
python -m soccer_factory.cli automation --action auto --mode fixture --date 2026-12-27 --as-of 2026-12-26T10:00:00Z --fixture-dir tests/fixtures/automation --state /tmp/321-ledger.json --output /tmp/321-reports

# Live ESPN scan; explicitly requires confirmation
python -m soccer_factory.cli automation --action auto --mode live --confirm-live
```

## 321 model

- The soccer model uses a 120-day weighted, regularised league model and a dynamic last-five-games form signal. Recent overall and matching venue results are weighted with a 28-day half-life; venue samples exclude neutral-site games. The model records games, wins/draws/losses, scoring/conceding and goals for/against. Form is shrunk toward the seasonal model and contributes at most 30% when both teams have sufficient evidence.
- Replay showed the raw model was overconfident only at the top end (70–80% selections won materially less often, while 40–60% bands were near-calibrated), so the 321 model shrinks any market whose leading selection exceeds 60% toward its league baseline (up to 40% at 80%+), rebuilding derived markets so joint coherence is preserved. (Ledger records carry the identity stamp `soccer-dynamic-v2`; that string is load-bearing provenance and deliberately not renamed.) Because the raw distribution changed, 321 calibration feedback from earlier model versions is invalidated rather than carried into v2; picks already frozen by earlier versions stay published but are tagged with their issuing model and excluded from v2 calibration feedback.
- The existing ESPN machinery discovers leagues and loads history; there are no hard-coded teams or manual overrides. The model refreshes from newly available ESPN history and never uses a same-day historical result for a pre-match forecast.
- Markets are 1X2, double chance (1X/X2/12), over/under 2.5, BTTS and **1X2 + over/under 2.5** and **1X2 + BTTS**. Combination probabilities are joint score distributions, not independent multiplication; both legs must win. A combo must clear its nominal 45% probability gate and an 8-point baseline-edge gate, and both component markets must support it. Singles use their existing probability gates and a 5-point minimum edge. The Over/Under 2.5, BTTS and combo probability gates (and the combo goals-leg support gate) are calibration-adaptive: the nominal raw-probability gate is mapped through that market's own calibration curve, so it auto-relaxes when supported calibration evidence compresses the band (e.g. a raw 70% goals band observed nearer 57%), never below a floor (52% singles/leg, 40% combos) and never above nominal. Unsupported bands keep the nominal gate, and the calibrated baseline-edge gates are unchanged, so a goals pick still needs a genuine calibrated edge over its league baseline to outrank a double-chance pick. Selection also weighs recent/venue evidence and draw protection; an outright favorite is preferred when it is clearly supported. One highest-ranked market is published per fixture; a combo is published when it ranks highest, not as an extra pick. The picks file states when no combo met the gates; already frozen singles are never rewritten as combos.
- Soccer settlement is regulation only (90 minutes plus stoppage); extra time/penalties are not silently used. ESPN’s alternate public host is tried on HTTP 403. If ESPN remains unavailable, the report records the failure; it does not fall back to another provider.

## Automation

- Runs scan all sports by default. `--sports soccer`, `--sports nba,nfl`, `--sports basketball,american-football` etc. narrow the run. Picks frozen on an earlier run still settle on later runs even when the run itself is narrowed to other sports. `--leagues` accepts comma-separated country, competition or path filters; `--leagues nba` or `--leagues nfl` also works.
- `auto` predicts and settles; `predict` only freezes; `settle` only grades current frozen records; `benchmark` evaluates walk-forward without writing the canonical ledger or picks. The horizon is 1–14 SAST dates. Missing finals remain pending, ambiguity is held and explicit cancellation/abandonment is void.
- Each ESPN fixture is frozen once, never retroactively. New distinct fixtures can be added only once the freeze window opens, 12 hours before kickoff by default, and until 60 minutes before kickoff — so tomorrow's games are not frozen a day or more ahead; they are decided on the day, with the latest results included. `--freeze-opens-before-hours` accepts 1–72 hours and `--freeze-before-minutes` accepts 0–1440 minutes (for example, `1440` closes picks one day before kickoff). Fixtures whose window has not opened yet are listed in their PICKS file as provisional picks (the model's current selection, clearly marked unfrozen and not graded); the decision is re-made from scratch when the window opens. Existing frozen decisions stay visible and never rotate, including after the cutoff. If the soccer model changes, old soccer decisions and their calibration feedback are not republished. NBA/NFL/NHL models are independent and are not reset by soccer model changes.
- The durable ledger is `data/automation/ledger.json`. It stores fixture identity, kickoff, model version, selection, raw and adjusted probabilities, baseline, edge, form, selection evidence, issue timestamp and freeze deadline for new decisions. Human-readable picks are separate aligned-table files named `data/PICKS_YYYY-MM-DD.txt` by SAST kickoff date, with 🟢 WON / 🔴 LOST / ⚪ PENDING statuses, and `latest.md` carries the same picks as a Markdown table; scans preserve files for other dates with current ledger decisions. `latest.txt`, `latest.md` and `auto_tickets_performance.txt` are diagnostics, not duplicate picks; there is no generated `latest.json` copy of the ledger/report. Only the compact calibration state needed to restore reliability curves is stored in the ledger — diagnostic pairwise tables are not persisted, which keeps the append-only ledger from bloating beyond the frozen decisions themselves.
- Fixture mode uses `tests/fixtures/automation/events.json`, an offline ESPN-shaped snapshot. It cannot write canonical state. It supports soccer; NBA/NFL/NHL tests use offline ESPN clients, and live NBA/NFL/NHL use their own ESPN scoreboards.

### Probability feedback and evaluation

The existing calibration machinery learns from settled current frozen picks and point-in-time historical replays. It reports full-band reliability at 10-point anchors, supports direct and linked soccer markets, and preserves coherent 1X2/double-chance and binary probabilities. Combo markets have their own scopes; their marginals remain linked to calibrated 1X2 and goals/BTTS. Feedback activates after 20 distinct fixtures and 10 observations in a band. Unsupported bands retain raw probabilities. The ledger retains the latest current-model summary so active feedback survives a temporary history outage; old soccer feedback is not restored into a new soccer model.

Live accuracy is measured only on settled frozen picks (hit rate and frozen-pick Brier versus baseline, overall and per league/market/sport) and is reported as `unproven_insufficient_settled_frozen_picks` until at least 30 picks have settled. Walk-forward replay and calibration Brier scores are historical diagnostics from replayed fixtures and are labelled as such (replay-only scopes say so explicitly); they are never presented as live accuracy. Walk-forward Brier scores compare the model and a smoothed league baseline; fewer than 30 comparable observations is `insufficient_sample`.

### NBA, NFL and NHL

NBA/NFL/NHL use separate dynamic winner brains (one per sport, including overtime): each sport has its own Elo recency half-life (NBA 120 days, NFL 90, NHL 150), K and margin handling (hockey goals carry the most signal, football margins the least), a recent-form blend over a 28–42 day window capped at 25–35% by evidence (mirroring the 321 soccer form blend), a rest-day adjustment in NBA/NHL, and per-sport scoring shrinkage. NBA and NHL require five prior games per team and NFL three; all require 30 league results. NBA and NHL ties are not treated as finals; NFL ties are possible and a home/away selection does not win on a tie. Each winner sport also offers winner + total-points combos (over/under the sport's fixed .5 reference line: NBA 226.5, NFL 43.5, NHL 5.5), joined from the Elo winner probability and a normal total model via a Gaussian copula fitted to league history; combo picks face a 0.45 probability gate and 0.08 edge gate, relaxable only on active calibration evidence, mirroring the 321 soccer combo gates. These models remain experimental and unvalidated on live outcomes, so treat their picks accordingly; pass `--sports soccer` to exclude them from a run. The 321 top-band shrink (ledger stamp `soccer-dynamic-v2`) does not change the NBA/NFL/NHL models.

## GitHub Actions

[`.github/workflows/soccer-automation.yml`](.github/workflows/soccer-automation.yml) runs every three hours at `17 */3 * * *` UTC (approximately 02:17, 05:17, 08:17, 11:17, 14:17, 17:17, 20:17 and 23:17 SAST; GitHub may delay scheduled jobs). Scheduled and manual runs default to `auto`, live, all sports, all discovered leagues and three SAST dates starting today; pass the `sports` input (`soccer`, `nba`, `nfl`) to narrow a run. The workflow runs the ESPN tests and persists one picks file per kickoff date plus the ledger, metrics and diagnostic reports.

## Tests

```bash
python -m pytest -q
```

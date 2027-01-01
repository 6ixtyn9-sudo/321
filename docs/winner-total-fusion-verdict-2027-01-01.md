# 321 Winner–Total Fusion — Verification, Backtest, Verdict

**HEAD audited:** `ba438e4` (main, post-Phase-0-merge `cb7c64e` + one settlement commit). **Python** 3.12.16. Live ESPN payload checks fetched 2027-01-01. Reference documents: the Phase 0 design document dated 2027-01-01 and its tier panel (merged, PR #67).

**Verdict, three lines:**
1. **Reject as a live rule today.** The single strongest piece of evidence: the motivating case itself inverts at book prices — the model's total line for Phoenix–Knicks was 224.5, the book's was 215.5 (ESPN pickcenter, DraftKings, persisted), the game landed 223, so "Phoenix & Under" — the fusion's aligned leg — **wins only at the model's own line and loses at the book's**. The hypothesis's showcase is an artifact of settling a model-derived line nine points off the market.
2. The backtest on all 18 settled stamped NBA/NFL fixtures has **no statistical power** (cells n≤11, ±21pp Wilson widths; 279/arm needed to detect a 60→70% lift), and the one mechanism the fusion adds — copula total-direction alignment — showed **zero in-sample signal** (conditional aligned-total hit 50.0% at model lines, 43.8% at book lines, n=16 winner-wins, against 60.8% claimed).
3. **Reopen conditions are named below** (per-matchup total line, captured book totals/leg prices, ≥ ~280 settled fused outcomes at book lines) — and one genuinely new feasibility fact makes them *more* reachable than the received facts assumed: the ESPN summary payload **already carries the book's total line and leg prices** (`overUnder`, `overOdds`, `underOdds`) in the same pickcenter object the parser reads moneylines from; only the decoder is missing. No SGP joint price exists in the feed.

---

## 1. Verified / corrected / unverifiable facts

| Claim (as received) | Verdict | Evidence |
|---|---|---|
| winner_total probabilities exist for every NBA/NFL forecast; Gaussian copula over (margin, total), league-fitted, shrunk rho | **Verified** | `sports_model.py:224–226` (`rho = cov/√(var_t·var_m)`, shrunk `n/(n+50)`, clamped [−0.5, 0.7]); `_combo_probabilities` at 267–298 builds the four joints; `WINNER_COMBO_MARKETS = ("winner_total",)` at 43 |
| Total line is model-derived: `floor(weighted mean total)+0.5` | **Verified — and stronger than stated** | `sports_model.py:229–231` (`_reference_line`). Measured on the 18 stamped fixtures: the derived line is **nearly constant per date** (226.5 for 14 fixtures, 224.5 for 4) while books priced the same games 215.5–234.5 — it is a league-history line, not a matchup line |
| Production gate: joint ≥ 45% (calibration-adaptive floor 40%) + ≥ 8pp edge vs league baseline | **Verified** | `sports_model.py:44–46` (`COMBO_MIN_PROBABILITY 0.45`, `COMBO_MIN_EDGE 0.08`, `COMBO_ADAPTIVE_FLOOR 0.40`), mapped through calibration at 304–308 |
| winner_total has never frozen a pick | **Verified** | Ledger query: 0 records with `market = winner_total`; all 32 US frozen picks are `market = winner` |
| "Empirically zero settled fixtures clear 35%" | **Corrected — basis must be stated** | On the **calibrated** basis: true (max joint 33.8%, n=18 fixtures × 4 joints). On the **raw** basis: false — 17 joints ≥ 35%, 4 ≥ 45% (max 49.3%). The gate evaluates calibrated probabilities, so the *gate-level* claim holds, but "zero clear 35%" without a basis is wrong |
| No combo/SGP prices captured; parser extracts moneyline only; `_selection_odds` returns None for combos; combos freeze unpriced and ticket-ineligible | **Verified for the code, corrected for the feed** | `_offer_moneyline` (`source.py:312–340`) reads only `moneyline.{side}.{phase}.odds` / `homeTeamOdds/awayTeamOdds.moneyLine`; `_selection_odds` (`runner.py:566–603`) prices winner/1x2/double_chance only; `TICKET_RULES` markets exclude winner_total. **New fact (live fetches, receipts below):** ESPN summary pickcenter carries `overUnder` (book line) and `overOdds`/`underOdds` (book leg prices) in the same object — capturable with a decoder extension. SGP *joint* prices are absent from the payload |
| Generic combo displacement backtests failed (soccer argmax 21/0; US ≥30% 4/0; soccer +22%→−44% OOS; US +41%→−50%; production gates no-op) | **Unverifiable from the repo** | `benchmark.json` arms: `gate_calibration_replay`, `goalie_oracle`, `rest_ablation` + league replay rows — **no combo arms committed**. These are session artifacts. My own fusion OOS split (first-half fused 55.6% → second-half 33.3%, n=9/n=9) is directionally consistent with the OOS collapses but proves nothing at this n |
| Calibrated combo probabilities heavily compressed vs raw (US argmax cal 30% vs raw 39%); raw was the better-calibrated basis in backtest | **Compression verified; the calibration claim contested** | Measured: argmax joint raw avg 39.3% vs calibrated 30.1% (n=18). On which basis is *better calibrated*: the walk-forward `nba:winner_total` curve (≈706 observations in the 30% band) shows raw running ~5pp hot (raw 30% → observed 25.1%; raw 40% → 32.5%) with calibration correcting down — that evidence favors **calibrated**. My settled-pick sample (observed fused 44.4%, n=18) sits above both claims and cannot arbitrate. The basis is genuinely unresolved at available n; any EV must state which probability priced it |
| Phase 0 stamps `implied_devig` for moneyline-equivalent selections only; tier panel tests qualified legs; combos outside that population | **Verified** | `lifecycle.py` (merged); `TICKET_RULES` markets; no combo carries a stamp that could enter the panel |

**The motivating case, verified and completed.** Phoenix Suns vs New York Knicks, 2027-01-01 02:00 UTC (ledger `espn:21231:401910234`): raw winner 60.63%, calibrated 64.06% ✓; DraftKings Phoenix 2.14 (raw implied 46.7% ✓), devigged against the captured pair (Knicks 1.7407) = 44.9% ✓; gating-basis disagreement +13.9pp ✓; stamped EV +37.1% priced on the **calibrated** probability ✓; filler tier ✓; Phoenix won ✓ (121–102); rode the 6.694× builder ✓. Model joints: home & Under 224.5 at 34.8% raw / 28.4% cal is the argmax — the copula's aligned leg is **Under**. New, decisive: the **book's total line was 215.5** (ESPN pickcenter, DraftKings; Over −105 / Under −115). Game total 223. At the model's line: Under ✓ — fused wins. At the book's line: Over — **fused loses, winner-alone still wins**. A bettor buying "Phoenix & Under" bought Under 215.5 (books do not sell your custom line) and lost. The fused version of the motivating case was *worse* than the pick that actually rode.

---

## 2. Backtest

**Protocol.** Population: all settled NBA/NFL ledger picks (`market = winner`) carrying winner_total stamps — 18 of 32 (14 predate stamping and are excluded; of the 18, all carry a captured moneyline pair, so none excluded for pricing). Devigged book implied computed per record from the captured pair: `p_devig = (1/d_pick) / Σ(1/d_side)` (exclude rather than impute; nothing imputed). Disagreement = raw winner probability − devigged book implied (the gating basis; NBA gates raw — stated). Alignment = the total direction with the higher conditional probability given the picked winner under the stamped raw joint (this is the copula's dependence integrated over the winner's margin distribution — for a league with positive margin–total correlation, the favorite's aligned leg is Over). Bands as assigned. Wilson 95% intervals throughout. Whose probability prices every number is stated per column.

**Disagreement bands — winner-alone performance (raw model prob vs devigged book):**

| Band | n | W | Hit | 95% CI |
|---|---:|---:|---:|---|
| <0 | 11 | 11 | 100.0% | [74.1%, 100.0%] |
| 0..+5pp | 2 | 1 | 50.0% | [9.5%, 90.5%] |
| +5..+10pp | 1 | 1 | 100.0% | [20.7%, 100.0%] |
| +10..+15pp | 2 | 1 | 50.0% | [9.5%, 90.5%] |
| >+15pp | 2 | 2 | 100.0% | [34.2%, 100.0%] |

The winner legs ran hot everywhere (16/18 overall, 88.9%) — the familiar agree-side pattern (11 of 18 picks sat at *negative* disagreement, where book and model agree, and went 11/11). Note for the received claim that "the ≥15pp cell historically did not [win]": in this population the ≥ +15pp band is **n=2 and both won** (Lakers, Phoenix). The older census's model+10pp cell (60% at n=5) and this band disagree — both are noise at these n's, which is the point.

**Fused (winner + aligned total), same bands:**

| Band | n | Fused W | Hit | 95% CI | Winner-alone hit | Avg P(fused), raw | Avg P(fused), cal |
|---|---:|---:|---:|---|---:|---:|---:|
| <0 | 11 | 6 | 54.5% | [28.0%, 78.7%] | 100.0% | 40.9% | 30.7% |
| 0..+5pp | 2 | 0 | 0.0% | [0.0%, 65.8%] | 50.0% | 38.5% | 30.3% |
| +5..+10pp | 1 | 0 | 0.0% | [0.0%, 79.3%] | 100.0% | 37.0% | 29.1% |
| +10..+15pp | 2 | 0 | 0.0% | [0.0%, 65.8%] | 50.0% | 34.9% | 28.1% |
| >+15pp | 2 | 2 | 100.0% | [34.2%, 100.0%] | 100.0% | 36.1% | 28.6% |

**Nested-subset accounting (the displacement asymmetry, quantified).** Fused ⊂ winner by construction: 0 cases of fused winning while the winner leg lost (impossible), 16 winner wins, of which the aligned total lost **8/16 = 50.0%** at model lines — the fusion tax bit exactly half the winner-leg wins in sample. The model claimed conditional P(aligned total | winner) = 60.8% raw (avg); observed 50.0% at model lines, **43.8% (7/16) at book lines**. The alignment signal the fusion is supposed to monetize is, in this sample, a coin flip at the model's line and worse than one at the book's.

**Temporal split (kickoff order, n=9/n=9).** First half: winner 100.0%, fused-aligned 55.6% (model raw claim 40.1%). Second half: winner 77.8%, fused-aligned 33.3% (claim 38.3%). Selecting any regime on the first half and reporting untouched on the second reproduces the collapse pattern the displacement backtests found generically (here 55.6% → 33.3%). Reversed, it is the same two numbers with roles swapped. n=9 per half — nothing here is evidence of anything but noise.

**Settlement at book lines — the decisive re-run.** All 18 events' book total lines fetched from the persisted ESPN pickcenter (receipts in §3): model-vs-book line difference **mean −0.9 points, mean |diff| 4.3, max 10.0**; total-direction flips between the two lines: 1/18 — and that one is Phoenix. Fused-aligned re-settled at book lines: **7/18 = 38.9%** (vs 44.4% at model lines). Caveat stated: these are persisted (closing) pickcenter lines, not freeze-time captures — freeze-time book totals were never captured, and this is the best available proxy; a freeze-time sample could differ by line movement, though not by the 4.3-point structural league-line-vs-matchup-line gap.

**Breakevens (whose probability prices each number is stated).** Avg breakeven fused decimal: **2.59× at raw joints, 3.35× at calibrated joints** (n=18). Avg breakeven winner-alone at raw winner prob: 1.57×; avg captured winner decimal 1.50×. A constructible 2-leg parlay at captured leg prices ≈ winner 1.50× × total ~1.91× (−110-class) ≈ **2.86×** — EV at that price: **+12.1% if raw joints price the bet; −13.9% if calibrated joints price it** (observed-sample basis +11.3%). The walk-forward calibration curve (≈706 obs in the relevant band, raw running ~5pp hot) is the strongest available evidence and it points toward the calibrated, negative side. The sign of the whole idea lives inside an unresolved basis question at n=18.

**Power — the honest statement.** n=18 total; 10 band×alignment cells of which 6 have n=0; largest cell n=11 (Wilson ±27pp). To detect a 60%→70% uplift at one-sided 5%/80%: **279 per arm**. At current freeze rates (32 US picks over the ledger's lifetime, 18 stamped) the fused-event sample reaches any usable power in **years, not weeks**. Per the assignment: power is absent, and this section's point estimates are illustrative only — the conclusion rests on the power proof, the line mismatch, and the pricing gap, none of which needs the point estimates.

---

## 3. Price and line feasibility (payload evidence)

- **What the parser reads:** `source.py:312–340` — `moneyline.{side}.{phase}.odds` (phased DraftKings shape) or `homeTeamOdds/awayTeamOdds.moneyLine` (flat American). Nothing else. `parse_summary_odds` (`source.py:382+`) wraps the same decoder with the identity/fail-closed checks. No total, no spread, no SGP field anywhere in `source.py`.
- **What the feed carries (live fetch, 2027-01-01):** event summary `pickcenter[0]` for SA@CHA (event 401910234 class endpoints) exposes keys `overUnder 204.5`, `overOdds −111`, `underOdds −109`, plus `spread`/`pointSpread`/`total`; for Phoenix–Knicks (event 401910234): **`overUnder 215.5`, overOdds −105, underOdds −115**, moneyline close home +105 / away −124. **The book's total line and both total leg prices are one decoder extension away** — the same container, the same provider, the same fail-closed identity checks would apply. This partially corrects the received fact "no combo/SGP prices captured": leg prices are capturable today; the *SGP joint* price is not and never was in this payload.
- **What no feed in the ESPN stack provides:** a winner+total **joint** price. The design would have to price the fused event as a 2-leg parlay product of captured legs — a real constructible price at books that parlay legs without correlation repricing, but an *upper bound* on what same-game-parlay pricing yields, and the system's settlement disclaimers would have to say so explicitly. No synthetic joint price was graded anywhere in this report; every graded number names its basis.
- **Line mismatch, quantified (n=18):** mean |model line − book line| = **4.3 points**, max 10.0, and the model's line moves only with the league-history mean (226.5/224.5 across the sample) while books move per matchup (215.5–234.5). The model's total expectation carries **no matchup information** — the line is a league average. A live fusion rule settling at derived lines grades the model against itself; a rule betting at book lines bets an event whose probability the model never computed (its joints are for its own line). Both horns are fatal as things stand. The 1/18 direction-flip rate in this sample understates the problem: the *probabilities* transfer invalidly even when the realized direction coincides.

---

## 4. Verdict and reopen conditions

**Reject as a live rule today.** No design is proposed, no diff embedded — per the assignment's own rule, a design exists only if the backtest, pricing and line evidence leave the hypothesis alive, and they do not. What would reopen it, in order:

1. **A per-matchup total model.** The derived line must track the book's line to within ~1.5 points on average before any joint probability means anything as a betting probability. The current line is a league constant; this is the single hardest blocker and nothing downstream compensates for it. (The model's own expected total is matchup-free — verified: 14 fixtures share one line.)
2. **Capture the book's line and leg prices** (`overUnder`, `overOdds`, `underOdds`) via the decoder extension, stamped additively at freeze/capture in the Phase 0 pattern (`total_line_book`, `total_over_devig`, `total_under_devig`). Then the derived-vs-book line gap becomes a measured, monitored quantity — it is currently a fetched-after-the-fact proxy.
3. **Then, and only then, evidence at power**: ~280 settled fused outcomes at *book* lines showing conditional aligned-total hit ≥ ~55% among winner-won legs (the copula claims 60.8%; this sample's 43.8% at book lines, n=16, is the number to beat). At current freeze rates that is a multi-year accumulation — say so plainly.
4. **The basis question resolved**: raw vs calibrated joints, on captured-price settled outcomes at power. The walk-forward curve currently favors calibrated; nothing significant contradicts it.

**What would have changed my mind today:** a fused-event sample where the aligned total leg wins materially more than half the time among winner-won legs at *book* lines. I observed 7/16 (43.8%) — below the coin flip the fused bet needs just to break even against the winner-leg alone.

---

## 5. Red team against this report's own analysis

- **The Phoenix anecdote cuts both ways in my hands too.** I used it to *kill* the hypothesis (the fused leg loses at the book's line). Fair — but it is n=1, and my report treats its >15pp band (n=2, both winners won) with the same skepticism the received claim deserved. The honest reading: the anecdote is evidence about the *line-mismatch mechanism*, not about fusion economics; the line-mismatch evidence stands on the 18-fixture measurement (mean |4.3| pts), not on Phoenix alone.
- **My "alignment showed zero signal" is itself underpowered.** 50.0% and 43.8% conditional at n=16 carry ±25pp intervals; I cannot claim the copula is wrong — only that it is unvalidated, which is the correct gating standard for a live rule (Phase 0's own discipline: fail-closed until evidence).
- **The book lines I fetched are persisted pickcenter values, not freeze-time captures.** Line movement between freeze and close is unmeasured in this system (no totals were ever captured). The mean |4.3| mismatch could shrink or grow at freeze time; the structural league-constant-vs-matchup-line gap cannot shrink.
- **The 16/18 winner-leg hot streak inflates the fusion tax arithmetic.** Conditional-on-winner numbers computed on an 88.9% winner sample are conditional on a sample that will regress; the 50%/43.8% conditionals would move with it. The power-absence conclusion is unaffected; the point estimates are not load-bearing.
- **The walk-forward calibration curve is itself a fitted object** (walk-forward per the repo's design, but refit and seasonal); leaning on it to contest "raw is better calibrated" has its own circularity risk. Both sides of that dispute are within noise for *this* event class; I flagged it unresolved rather than adjudicated.
- **The line-mismatch sample is one week of one NBA slate** (plus 2 NFL fixtures; the NFL game's book line was fetchable — 18/18). Seasonality, scoring-regime drift and the shrunk-rho regime risk (rho fitted from results-only league history, half-life 120 days, clamp [−0.5, 0.7]) are all unmeasured beyond this window.
- **Could a smarter total model fix blocker #1 and rescue everything downstream?** In principle yes — that is precisely reopen condition 1, and it is why this is a reject-now with named reopeners, not a permanent kill. The verdict is against the fusion *on the current model and feed*, and the strongest version of the idea survives only behind a per-matchup total model that does not exist today.
- **And the old failure mode:** does disagreement-band fusion quietly re-create EV-gating (buying the largest model–book fights)? The band table says the fused event's *best* cells sit exactly where the winner legs already won — the fusion adds nothing except a second coin flip, at negative-to-unresolvable pricing. Buying bigger fights under a new name is what this would be if gated on the >15pp band at n=2; the assignment's instinct to distrust that band is correct in both directions.

*Every number above carries its n; every EV names the probability that priced it; nothing synthetic was graded as a book price; live payload receipts: ESPN summary endpoints for events 401910226 and 401910234, fetched 2027-01-01, pickcenter keys and prices as quoted.*

---

## 6. Recorded decision (2027-01-01)

> **Combo / winner–total fusion — parked (2027-01-01).** The winner–total fusion (disagreement-band winner leg fused with the model's total leg) was backtested on all settled NBA/NFL picks carrying winner_total stamps (n=18) and rejected: the model's total line is a league constant (mean 4.3 pts from book lines, max 10), the alignment mechanism showed no signal (conditional aligned-total hit 50.0% at model lines, 43.8% at book lines, vs 60.8% claimed), and no SGP joint price exists in the ESPN feed. The motivating Phoenix case loses at the book's line (model 224.5, book 215.5 opened 212.5, total 223) while the winner leg alone won. Reopen only as a whole, in order: a per-matchup total model validated to track captured book lines within ~1.5 pts; then joints remapped to book lines, stamps plus a pre-registered panel population, and an owner-confirmed auto-trigger at power (~280 settled fused outcomes at book lines, conditional aligned-total hit clearing breakeven). No instrumentation is built ahead of that model.

Closing notes from the adjudication exchange: because the book total opened 212.5 and closed 215.5, at freeze time (12h–60min before kickoff) the model's 224.5 sat 9–12 points from the book's line — the persisted closing value used above is the most charitable comparison, so no closing-line-movement rescue is available. An independent recount including NHL fixtures (9/18) landed on the same 50.0% conditional aligned-total hit at model lines as the US-only count (8/16).

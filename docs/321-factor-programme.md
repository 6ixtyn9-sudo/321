# 321 Factor Programme: Hit-Rate Tickets, Calibration Haircuts, Rest/Injury/Lineup Inputs, and Win+Total Combo Legs

**Prepared:** 2026-12-30 (analysis date; evidence snapshot 2026-12-30 15:18 UTC)
**Status:** Proposal. **This document proposes zero changes to active ticket rules.** Every builder/model change is gated behind the promotion protocol in §3; the only immediate work is instrumentation (Phase 0).
**Audience:** engineering agent implementing in `6ixtyn9-sudo/321`.
**Conventions:**
- `VERIFY-IN-CODE` — the repo API/field is not fully specified in the brief; confirm against source before implementing. Do not implement the assumption silently.
- `EXAMPLE-NOT-ACTIVE` — config sketch for a *future* rule version; must not be enabled.
- All kickoff dates SAST (UTC+2). Paper tickets, flat 1u, refusal is a valid output.

---

## Internal consistency checks and flags (read first)

Arithmetic that reconciles (no action): sport splits sum to 71 settled (20+47+1+3); market splits sum to 71 (34+24+6+5+2); all metrics factor buckets sum to 71 (42+21+8; 9+23+35+4; 41+21+9; 19+41+11). 84 frozen − 71 settled = 13 pending, consistent with 2 combo legs pending tonight.

Inconsistencies/ambiguities spotted:

| # | Flag | Detail | Action |
|---|------|--------|--------|
| F1 | **Sign-convention conflict** | Q1 defines adjustment as *raw − calibrated*, but the case-study numbers use *calibrated − raw* (Miami 61.7−67.7 = −6.0 ✓, Denver 60.1−58.9 = +1.2≈+1.3 ✓). Same subset, opposite signs. | Stamp schema v2 fixes ONE convention: `adjustment_pp = 100 × (calibrated − raw)`; **negative = haircut** (matches existing metrics buckets). All code in §6 uses it. |
| F2 | Cross-sport form asymmetry | Sabres (NHL) freeze 29 Dec 02:00 stamped numeric `rest_elo = 0.0` while *every* NBA freeze 27–29 Dec stamped `form = None`. Not a global code outage — discriminates between audit hypotheses H1/H2 (§1 Q3). | Audit (§6 iv). |
| F3 | Implicit unpriced-freeze behaviour | "Pricable picks wait for a captured price before freezing" + "frozen-unpriced picks exist" together imply waiting stops at the 60-min deadline and the pick freezes unpriced. Not stated explicitly. | `VERIFY-IN-CODE`; add test RT-19. |
| F4 | `min_legs=2` vs `cover_multiple=2.5` | Two 65% legs price ≈2.2–2.3x combined (< 2.5x), so in practice minimum is 3 legs unless higher-probability legs exist; if no combination reaches 2.5x the ticket must refuse. | Confirm intended; test RT-16. |
| F5 | NHL rest spec nearly inert | 2.0 Elo/day capped ±2 days → max ±4 Elo ≈ ±0.6pp. `rest_elo = 0.0` cannot distinguish "equal rest" from "degenerate/unknown". | Fixed by `rest_days_home/away` fields (§6 i, iv). |
| F6 | Denver not in the sliced subset | Denver's adjustment was **+1.3pp** — it is *not* in the ≤ −5pp slice it is cited as motivating. Classic post-hoc slice warning. | Discussed in Q1. |

---

## 0. Executive decision table

| # | Proposal | Decision | One-line rationale | Evidence threshold to change the decision |
|---|----------|----------|--------------------|--------------------------------------------|
| 1 | Add `adjustment_pp` + rest fields to freeze stamps (schema v2) | **Go** (Phase 0) | Pure instrumentation; derivation unchanged | n/a — always safe |
| 2 | Shadow flags in `presentation.derive_tickets` | **Go** (Phase 0) | Log/segment only; golden-tested byte-identical output | n/a |
| 3 | Pre-registered haircut segment (US winner, adj ≤ −5pp, PR-2026-12-30-01) | **Go — shadow only** (Phase 1) | n=7 slice is ~1.0σ from nothing; the all-sport ≤ −2pp bucket is 0.2σ (28/42 vs 68.3% mean, −1.6pp, SE 7.2pp) — full sample *contradicts* a strong effect | Promote only per §3 protocol: n ≥ 50 registered-window picks with hit ≥ 2 SE below calibrated mean **and** walk-forward gate ablation Brier delta with cluster-bootstrap 95% CI excluding 0 **and** split-half replication |
| 4 | Haircut as builder gate or ranking penalty | **No-go (shadow only)** | Post-hoc n=7; ranking penalty rejected on reproducibility grounds (see Q1a) | Same as row 3 |
| 5 | Rest-term audit + explicit `rest_days_home/away` stamping | **Go** (Phase 0) | `form=None` on 27–29 Dec NBA freezes is a reproducibility defect regardless of cause | n/a |
| 6 | Change rest spec (raise caps toward literature 3–5pp) | **No-go** | Current spec max effect: NBA ±8 Elo ≈ ±1.1pp, NHL ±4 Elo ≈ ±0.6pp; no ablation evidence | Phase 2: Brier/log-loss delta CI excluding 0 on 411 NBA / 541 NHL walk-forward |
| 7 | ESPN summary injury/lineup probe (fail-closed discovery → contract → stamp) | **Go — Phase 4 probe only** | No proven feed shape exists; stamp defaults to `"unknown"` | Contract fixture frozen per league → stamping begins; model use still gated by row 8 |
| 8 | Injury/lineup as model input | **No-go until data exists** | Zero point-in-time injury data stored; counterfactual claims impossible (Q3c) | ≥100 prospectively stamped fixtures per sport **and** injury-on/off ablation Brier CI excluding 0 |
| 9 | Combo legs (win+total) in hit-rate tickets | **No-go** | No SGP price path in ESPN feeds; worst ECEs are combo scopes (6.2–7.2pp); 29–53% legs violate the 65% philosophy | Proven SGP price path (contract-frozen) **and** combo-scope clustered ECE ≤ 3pp **and** owner signs off a labelled HV slot |
| 10 | Standalone combo picks continue as paper picks | **Go** | Evidence accumulation only (2 pending tonight) | Stop if live ECE > 5pp at n ≥ 50 settled |
| 11 | Labelled high-variance combo ticket slot | **Shadow / defer** | Depends entirely on row 9 | Same as row 9 |
| 12 | Freeze cutoff 60 min → 30 min (for confirmed starters) | **No-go — keep 60 min** | NBA starters ~30 min pre-tip; moving cutoff shrinks the price-capture window that the whole priced-gate policy depends on | Owner decision + Phase 4 probe showing lineup value exceeds price-capture loss |
| 13 | Cluster-bootstrap recompute of combo/over ECEs; direct joint calibration later | **Go — metrics only** | Correlated observations (multiple selections per fixture) overstate ECE confidence | Act if clustered ECE still > 5pp at n ≥ 200 fixtures per scope |
| 14 | NFL Thursday short-week rest hypothesis | **Shadow — pre-register** | Spec sets NFL rest = 0.0 "weekly by design"; Thursday games are the unmodelled exception (plausible 2–4pp) | PR + Phase 2 ablation arm; promote via row 6 threshold |
| 15 | Keep 65% leg floor | **Keep** (owner confirm) | Excludes the 60–62% profile shared by the motivating losses | Owner decision |
| 16 | Keep 2.5x `cover_multiple` | **Keep** (owner confirm) | With typical margins, 2×65% legs cannot reach 2.5x → tickets are realistically 3+ legs | Owner decision |
| 17 | Retroactive rest ablation from 120-day archive + benchmark | **Go** (Phase 2) | Schedule dates are stable public info; point-in-time safe | n/a |
| 18 | Prospective injury stamping (once probe contracted) | **Shadow** | Builds the dataset that would make future claims legitimate | Row 8 threshold |

---

## 1. Answers to Q1–Q5 (findings first, reasoning second)

### Q1 — The negative-haircut signal

**Findings.**
(a) Builders should *receive* the haircut (it belongs in the freeze stamp as immutable evidence) but must not *use* it: **shadow-only tracking now**. If ever promoted, the only acceptable form is an **exclusion gate in a new rule version** — not a ranking penalty.
(b) Pre-registered rule: **PR-2026-12-30-01** (full spec in §3 and §6 iii): segment = settled US winner picks with stamped `adjustment_pp ≤ −5.0` (calibrated − raw convention); display at n ≥ 30, formal review at n ≥ 50; promotion requires 2σ underperformance vs calibrated mean **plus** walk-forward ablation with CI excluding 0 **plus** split-half replication.
(c) The 65% floor makes the haircut **complementary, not redundant** — and it leaves a real, specific risk open: a raw-85% pick haircut to 76% still qualifies *and ranks first* under probability-first derivation, and no current rule screens it.

**Reasoning.**
(a) *Why stamp it:* the stamp is the project's evidence layer; the builder's ignorance of `adjustment_pp` is a schema gap, not a virtue. *Why not use it:* the segment is a post-hoc n=7 slice (3W-4L = 42.9% vs ~61.7% mean → delta ≈ −18.8pp; binomial SE at that p and n ≈ 18.7pp → **1.0σ**). Worse, the *broader registered-adjacent* bucket already in metrics contradicts it: all-sport adjustment < −2pp went 28/42 (66.7%) vs a 68.3% mean — delta −1.6pp at SE 7.2pp = **0.22σ**. If deep haircuts were toxic, the −2pp bucket should lean the same way; it doesn't. *Why a gate and never a ranking penalty:* probability-first ranking is the philosophical core of `ticket-hitrate`; a penalty silently reorders legs, is hard to version, hard to test, and impossible to explain on a ticket. An exclusion gate is binary, versioned, reproducible, and auditable (F4-style edge cases are testable).
(b) The n=7 slice can only "detect" effects ≥ ~36pp (2σ at n=7, p≈0.65); it cannot support a 19pp claim. Denver — one of the three motivating losses — had adjustment **+1.3pp** and is not even in the subset (F6): the anecdote set and the sliced set are different populations, the classic signature of narrative fitting. Hence: pre-register, collect forward-only, judge on power.
(c) The 65% floor screens the *level* of calibrated probability; the haircut screens a *local residual* of the calibration curve (raw optimism the curve is correcting). The example in the question is exact: raw 85% → calibrated 76% passes the floor and tops the ranking. If deep-haircut picks are systematically worse than their calibrated value (i.e., the curve under-corrects at high raw), nothing else in the system catches it. That is the precise, bounded risk the shadow segment exists to measure. Note also the counter-bucket: adjustment > +2pp went 8/8 — also n=8 noise, but it warns that haircut-sign effects may be curve artefacts in both directions.

---

### Q2 — Top calibration performer

**Findings.** Define "top performer" three ways; each has a different leader, and only one leader survives its own caveats:

| Definition | Leader | Verdict |
|---|---|---|
| D1: lowest historical walk-forward ECE (n ≥ 200 fixtures) | soccer:1x2_over25 (1.20pp, 751) | Best-calibrated *unproven* scope — not the answer |
| D2: live hit-vs-mean delta | NBA winner (+19.9pp, n=20) | Hottest but underpowered — not the answer |
| D3: live-confirmed Brier improvement with adequate n | **soccer:double_chance** (28W-6L, +5.9pp, n=34; Brier 0.1552 vs baseline 0.2038; the only scope with verdict `model_better`) | **The answer** |

**Why not soccer:1x2_over25 (D1):** (i) zero settled live picks — no out-of-walk-forward confirmation exists; (ii) combo-scope observations are correlated (multiple selections per fixture), so the effective n is well below 751 (design effect ≈ 1+(m−1)ρ ≈ 1.6 at m≈3, ρ≈0.3 → effective n ≈ 470); (iii) its probabilities are low and tightly bunched (mean 0.293, median 0.29), where small absolute ECE is easier to achieve and less meaningful for a hit-rate product; (iv) its ECE measures calibration of component-derived joint probabilities, not a directly calibrated joint. It is a *candidate*, not a champion.

**Why not NBA winner (D2):** n=20 gives SE ≈ 10.7pp; +19.9pp is 1.86σ — suggestive, not conclusive; the system's own metrics verdict is `insufficient_sample`; and live picks are a doubly-gated subset (calibrated ≥ 60% *and* edge ≥ 5pp), so hit-vs-mean on that subset conflates calibration quality with selection/edge. The +34.96% ROI on 8 priced picks points the same direction with even less power.

**Why soccer:double_chance (D3):** it is the only scope that simultaneously (a) has an adequate live n (34), (b) beats its calibrated mean in the expected direction (+5.9pp ≈ 0.8σ — modest but consistent), (c) shows a large live Brier edge over baseline (0.1552 vs 0.2038), and (d) passes the system's own `model_better` verdict. Caveat to record: calibrated-vs-raw Brier for double_chance is not in the snapshot (only calibrated vs baseline) — add to metrics output (`VERIFY-IN-CODE`).

**Falsifiers (pre-stated).**
- double_chance: next 50 settled picks show delta ≤ 0 vs mean, or live Brier rises above baseline → demote to "was hot".
- 1x2_over25: first 30 settled picks show observed-vs-calibrated gap > 5pp, or live ECE > 3pp → demote from D1 leader.
- NBA winner: next 30 picks regress to ≤ mean+5pp, or verdict still `insufficient_sample` at n=50 → stays "promising, unproven".
- Overall calibration value-add (calibrated 0.1807 < raw 0.1894 < baseline 0.2267) is falsified if calibrated Brier exceeds raw on any 200-pick window.

**Worst scopes and actions.** nba:winner_total 7.20pp [404], nhl:winner_total 6.22pp [540], soccer:over25 5.47pp [752].
1. Keep combos permanently out of ticket eligibility (already excluded — codify as `COMBO_MARKETS` exclusion, §6 vii).
2. Recompute all combo/over ECEs with per-fixture cluster bootstrap (row 13); report clustered ECE alongside raw.
3. Do not issue winner_total standalone picks even if the winner edge gate stops dominating — add an explicit block (currently they never issue "because the winner gate wins on edge", which is an accident, not a rule).
4. over25: standalone paper picks may continue (row 10); it would fail the 5pp ticket-ECE gate even if the market were eligible (F7 noted).
5. Longer term: direct joint calibration of combo scopes (calibrate the joint probability, not the product of calibrated components) once ≥ 200 settled joint observations exist per scope (currently 0 settled).

---

### Q3 — Rest/fatigue, injury, lineup inputs

**Findings.**
(a) They are absent for five defensible reasons — but the rest term has a live reproducibility defect (NBA `form=None` on 27–29 Dec).
(b) The rest term as specced is nearly cosmetic: NBA max ±8 Elo ≈ **±1.05–1.15pp** of probability; NHL max ±4 Elo ≈ **±0.6pp**; NFL zero by design. The 27–29 Dec `form=None` pattern is best explained by **per-league history availability (H1)** — NHL stamped numeric `rest_elo` in the same window (F2) — with a midday-29-Dec code change (H2) as the alternative; H3 (rest-diff genuinely zero) is effectively excluded because Denver was on a back-to-back (nonzero diff) yet stamped `None`, and late-December NBA is the most rest-asymmetric window of the season.
(c) **Nothing legitimate can be claimed** about rest/injury/lineup inputs improving past performance — no point-in-time injury data was ever stored. What *is* possible: a retroactive **rest** ablation (schedule dates are stable, public, point-in-time-safe) and a **prospective** injury/lineup evaluation that starts building the dataset today.

**Reasoning.**

(a) *Why absent (by design):*
1. **Point-in-time reproducibility.** Models rebuild from finished results in the 120-day archive; any replay is deterministic. Injury/lineup inputs would require freezing the exact feed state at every historical kickoff forever, or rebuilds stop reproducing — the same immutability contract tickets already rely on.
2. **Leakage.** Team news mutates in the final hours; "knowable at freeze" must mean "captured at freeze from a proven path", never re-read later.
3. **Feed limits / fail-closed rule.** Only scoreboard moneyline paths are proven. The summary pickcenter fallback was ported from Bullion but never captured live there either; injury/lineup sections of the summary endpoint are *unproven shapes* in this project, and the project's hard rule is to refuse unproven shapes.
4. **Freeze cutoff vs starter announcements.** NBA starters are confirmed ~30 min pre-tip — *after* the 60-min cutoff — so confirmed lineups are structurally unknowable at freeze. Only earlier designations (probable/questionable/OUT) could ever be stamped.
5. **Experimental scope.** Results-only models keep the hypothesis space small enough to power-test (411/541/751 fixtures per scope) — adding a dozen soft inputs would make every ablation underpowered.

(b) *Rest-term audit.*
- **Elo→probability conversion** (classic 400-scale logistic; `VERIFY-IN-CODE` the actual scale constant in `sports_model.py` — the spec's "scale 10/16/5" is margin-of-victory normalization, not the win-prob scale): ΔP = (ln10/400)·P(1−P)·ΔElo. At P=0.50: +0.144pp/Elo → ±8 Elo = **±1.15pp**; at P=0.65: +0.131pp/Elo → **±1.05pp**. NHL ±4 Elo ≈ ±0.55–0.58pp. A 1-day rest diff moves NBA by 4 Elo ≈ 0.5–0.6pp.
- **Hypotheses for `form=None` on 27–29 Dec NBA:**
  - **H1 (history window empty at those scans):** the archive held no finished NBA rows inside the 28-day form window at those freeze times; NHL rows existed (F2). Predicts: audit shows `games_in_window = 0` for NBA and `> 0` for NHL at the same timestamps.
  - **H2 (code change ~29 Dec midday):** the form/rest wiring (or its gating) changed that week; NHL's numeric stamps would then be coincidental timing. Predicts: a commit/deploy touching `sports_model.py`/`runner.py`/`espn.py` at 29 Dec midday, *and* NBA history rows already present on 27–28 Dec (audit shows `games_in_window > 0` despite `form=None`).
  - **H3 (rest-diff genuinely zero):** excluded in practice — Denver's back-to-back guarantees a nonzero diff, yet its record shows `form=None` (the whole evidence dict was absent, not zero); and all NBA freezes in a heavily congested holiday window stamping exactly zero rest-diff is implausible. H3 would also predict `blend_weight = 0` with populated form games, not `form=None`.
- **Proof procedure:** replay the archive point-in-time at each historical freeze (§6 iv `audit_rest_term`): count finished games per team inside the form window as of the freeze timestamp; cross-tabulate against the stamped `form` value. Zero rows + `None` stamps ⇒ H1; rows present + `None` stamps ⇒ H2 (then `git log --since 2026-12-26 -- src/factory321/automation/{sports_model,runner,espn}.py`, `VERIFY-IN-CODE` whether code-version stamps exist). Either way the fix is forward-only: explicit `rest_days_home/away` + `form_status` fields make `None` unambiguous forever.
- **Honest sizing note:** even had the term fired, Denver's calibrated 60.1% would have moved ≈ −0.5pp (−4 Elo) → ≈ 59.6%, below the 60% gate. That is a *boundary artefact*, not evidence the term helps; whether rest helps Brier at all is precisely what the Phase 2 ablation measures. Charlotte scoring 129 vs 106.6 expected (+22.4) is a variance story far outside any rest effect.

(c) *Counterfactual honesty.*
- **Cannot claim:** "injury/lineup inputs from day one would have improved performance." There is no stored point-in-time injury dataset; any retrospective reconstruction uses post-hoc sources and leaks (hindsight-curated knowledge). The three US losses are n=3 anecdotes; two of the three (Miami, Anaheim) are haircut-profile losses, Denver is a near-pick'em that lost — no shared mechanism is identifiable.
- **Can claim (narrowly):** the rest *term*, had it fired on Denver, would have shifted the pick by ≈ −0.5pp — mechanically true from the spec, and it would not have changed any other recorded pick's gate status except at boundaries.
- **Retroactive rest ablation (legitimate):** for each of the 411 NBA / 541 NHL walk-forward fixtures, compute `rest_days_home/away` from archive kickoff dates using only games finished before the fixture (point-in-time safe by construction). Run the benchmark twice — rest term on (current spec) vs off (`rest_elo_per_day = 0`) — plus one hypothesis arm (cap ±3 days). Report Brier/ECE/log-loss deltas with cluster bootstrap. **Expected result, stated in advance:** the term touches only asymmetric-rest fixtures with ≤ ±1.1pp, so ΔBrier ≈ 0.001–0.003 and the CI will likely include 0; a null result *keeps* the term (cheap, theoretically sound) but kills any proposal to raise caps (row 6).
- **Prospective injury/lineup evaluation (Phase 4, fail-closed):** stamp at freeze from proven paths only; default `"unknown"`; never `"fit"`. Design in §6 vi. Starter-timing rule: only designations *published* before the freeze timestamp may be stamped; anything confirmed inside the final 60 min is unreachable by policy (and NBA confirmed starters are ~30 min pre-tip, i.e., structurally unreachable — do not move the cutoff for this, row 12).
- **Expected effect sizes (priors, with caps) and entry mechanism:**

| Input | Plausible true effect | Prior cap in model | Entry mechanism |
|---|---|---|---|
| NBA rest/B2B | 2–5pp (public sports-modelling literature, low single digits) | current ±8 Elo (±1.1pp); hypothesis arm ±16 Elo | Elo delta pre-calibration, spec-versioned |
| NHL rest/B2B | 2–4pp | current ±4 Elo (±0.6pp) | same |
| NFL Thursday short week | 2–4pp | 0 today (weekly-by-design) — pre-register PR | same, only after ablation |
| NBA star OUT (top-3 usage) | 5–15pp (elite hubs at the top) | ≤ 25 Elo (≈ 3.6pp), shrunk 50% in season 1 | Elo delta pre-calibration |
| NHL goalie: backup starting | 2–4pp | ≤ 20 Elo (≈ 2.9pp) | Elo delta pre-calibration |
| NFL QB1 OUT | 5–10pp elite / 0–3pp average | ≤ 30 Elo (≈ 4.3pp) | Elo delta pre-calibration |
| Soccer key striker/GK | 1–3pp | ≤ 12 Elo-equivalent | xG adjustment pre-calibration |

  All enter **pre-calibration** so the reliability curve re-learms the residual — never as builder gates (double-counting risk, §8). Books already price much of this: expect Brier improvement without EV improvement (§8 R2); under the hit-rate philosophy that is still worth having, but say so honestly.

---

### Q4 — Win + over/under acca legs

**Findings.**
(a) The owner's ~10x-for-three-legs arithmetic is only true at the *top* of the observed combo range with a near-zero hold. Three 47% legs: joint 10.4%, fair 9.63x; at a realistic 15–25% same-game-parlay hold the offered price is **7.2–8.2x** (EV −15% to −25% by construction, since EV = 1 − hold at any price the book offers). 10x on 47% legs would be +3.8% EV — books do not offer that on SGPs. Three typical 40% legs: joint 6.4%, fair 15.6x, offered ~11.7–13.3x. The two issued legs (53.1%, 47.1%): joint 25.0%, fair 4.00x, offered ≈ 3.4x at 15% hold.
(b) "Over/under 2.5" is a **binary total-goals market** (3+ goals or not) — this is what `1x2_over25` already prices. An **exact scoreline** or **exact total** is a different, many-outcome product (most likely exact totals ~15–25%, exact scores ~8–12%) whose joints are far worse. The owner's belief is about the binary product; the codebase already models it; there is no exact-score product and none should be built.
(c) Design: keep combos **out of all ticket builders** (No-go, row 9). Requirements for any future labelled high-variance slot: component-support gates, cluster-adjusted combo-scope ECE ≤ 3pp (winner_total is 6.2–7.2pp today — fails by 2x), calibrated joint-probability floor, and a **captured** SGP price (single number for the exact leg set from a proven path; absent price ⇒ no ticket leg, ever).
(d) Plain statement: combo legs at 29–53% are the *opposite product* to the hit-rate philosophy. A 3×65% ticket hits 27.5%; replacing one leg with a 40% combo leg drops it to 16.9%; with a 30% leg, 12.7%. Mixing them guts the hit rate the `ticket-hitrate` rule exists to maximize.

**Reasoning and arithmetic.**

Fair odds = 1/p. Per-leg and combined scenarios (3 legs, unless stated):

| Leg p | Joint p (3 legs) | Fair combined | @5% hold | @15% hold | @25% hold |
|---|---|---|---|---|---|
| 0.30 | 2.70% | 37.0x | 35.2x | 31.5x | 27.8x |
| 0.40 | 6.40% | 15.6x | 14.8x | 13.3x | 11.7x |
| 0.47 | 10.38% | 9.63x | 9.15x | 8.19x | 7.22x |
| 0.53 | 14.89% | 6.72x | 6.38x | 5.71x | 5.04x |

Issued legs: 53.1% → fair 1.88x; 47.1% → fair 2.12x; the pair as a ticket: joint 25.0% → fair 4.00x, ≈ 3.40x at 15% hold.

Hit-rate ticket calibration point (for contrast): 3 legs at 65% with ~4.5% per-leg margin → offered ≈ 3.17x (passes 2.5x cover), joint hit 27.5%, EV ≈ 0.87. The hit-rate product knowingly trades EV for hit rate (EV is stamped for accounting, never gates — consistent with the rule). The all-NBA acca intuition (17.11x at ~5.6% model probability → EV ≈ 0.96, hit 1-in-18) is the same product at maximum variance; the disciplined version of it is exactly the 2.5x cover rule.

**Price-capture problem (the binding constraint).** ESPN moneyline feeds do not price win+over SGPs, and `ticket_eligibility` shows `1x2_over25 priced=0`. Fail-closed capture design, Bullion-style:
- **R1:** an SGP price must arrive as *one captured number for the exact leg set* from a contract-frozen feed path. Component prices (moneyline, total line) may be stamped separately if their paths are proven (`VERIFY-IN-CODE` whether totals ever appear in scoreboard odds objects — do not assume).
- **R2:** never compose a parlay price by multiplying component prices — that invents a margin the system does not know.
- **R3:** absent price ⇒ no ticket leg, ever. No fair-odds fallback, no assumed hold.
- **R4:** combo picks remain standalone paper picks (row 10) purely to accumulate settled joint observations for direct joint calibration (Q2 action 5).

**If the owner still wants a labelled HV slot eventually**, the design is: max 1 ticket, excluded from headline hit-rate metrics and reported under its own label; legs gated on component support + cluster-adjusted combo ECE ≤ 3pp + calibrated joint ≥ 40% + captured SGP price with model-implied edge ≥ 5pp. Every one of those fails today, which is why the decision is No-go rather than "build it disabled".

---

### Q5 — Complete factor awareness without tweaking nonsense

Findings and the full matrix are §2; the anti-nonsense protocol is §3. Headline conclusions:
1. **Cheap, leakage-safe, and missing:** rest-day stamps (model input exists but is unaudited and ambiguous), adjustment_pp (metrics-only today), rest-advantage segments — all Phase 0/1.
2. **Expensive, leakage-prone, and correctly absent:** injuries, lineups, weather, officials, travel — probe-only (Phase 4) with `"unknown"` defaults; never model inputs without ablation.
3. **Structurally unreachable:** confirmed NBA starters (announced inside the 60-min cutoff). Only earlier designations are ever stampable.
4. **Declined:** officials (~0 effect everywhere), exact-scoreline products.
5. The protocol's teeth: prospective stamps → pre-registered hypothesis/threshold/min-n → walk-forward Brier/ECE ablation (benchmark, never live anecdotes) → promotion only via a new versioned forward-only rule. With ~45 metrics buckets examined per refresh, expect 2–3 spurious "significant" segments per refresh *by construction* (§3); min-n display, pre-registration, replication and ablation are the only defence.

---

## 2. Factor inventory matrix

Priority key: **P0** = do now (instrumentation/audit) · **P1** = shadow metrics / cheap stamps · **P2** = pre-registered ablation or fail-closed probe · **P3** = backlog (absent, low priority) · **P4** = declined.
Status key: **input** = model input · **stamp** = stamped-only · **metrics** = metrics-only · **absent**.
Effect sizes are prior ranges in probability points at typical pick probabilities; every P2+ effect carries the §3 prior-cap rule.

### Soccer

| Factor | Effect (pp) | Point-in-time source at freeze (12h–60min) | Leakage risk | Status | Priority |
|---|---|---|---|---|---|
| Schedule congestion / short turnaround | 1–3 | archive finished dates (proven) | low | stamp (rest days in context) | P1 |
| Rest asymmetry vs opponent | 1–2 | archive dates | low | stamp only (not a soccer model input) | P2 ablation |
| Injuries (key striker/GK out) | 2–6 | ESPN summary — **unproven** | high (team news ~1h pre) | absent | P2 probe |
| Lineups / cup rotation | 1–4 | lineups ~40–60min pre — at/after cutoff | very high | absent | P3 |
| Style / matchup (xG over/under-performance) | 0–2 | derived from prior results | low | input (xG prior) | P3 |
| Venue splits (home/away asymmetry) | 0–2 | archive | low | implicit (`VERIFY-IN-CODE` home term) | P3 |
| Motivation / table stakes (dead rubber, relegation) | 1–3 | standings from archive | low | stamp | P1 metrics |
| Weather / pitch | 0.5–2 | no feed | medium (forecast drift) | absent | P3 |
| Officials | 0.5–1 | no feed | low | absent | P4 no |
| Market price / movement | 1–3 (drift info) | scoreboard odds (proven); opening line **not stored** | low | input (EV stamp) + gates; movement absent | P1 |
| Calibration-band artefact (haircut) | 0–6 observed | internal | none | metrics → stamp (P0) | P0 |
| Head-to-head | 0–1 (small n, mostly noise) | context stamp | low | stamp | P3 |
| Season progress | 0.5–1 | context stamp | low | stamp | P3 |

### NBA

| Factor | Effect (pp) | Source at freeze | Leakage risk | Status | Priority |
|---|---|---|---|---|---|
| Rest / B2B / 3-in-4 | true 2–5; modeled ≤ 1.1 | archive dates (proven) | low | input (audit defect found) | **P0 audit**, P2 ablation |
| Star injury OUT (top-3 usage) | 5–15 | injury report — **unproven** | medium (designations update intra-day) | absent | P2 probe |
| Confirmed starters / rotation | 2–5 | ~30min pre-tip — **after cutoff** | very high | absent | P4 (only if cutoff ever changes) |
| Travel / timezone / altitude | 1–2 | schedule + venue (derivable) | low | absent | P3 |
| Pace / matchup | 1–3 | derived | low | implicit (margin-weighted Elo, scoring expectations) | P3 |
| Venue / HCA | 2–4 baseline | constant | low | input (`VERIFY-IN-CODE`) | P3 residual |
| Motivation (tanking, seeding) | 1–4 | standings derived | low | stamp | P1 metrics |
| Officials | ~0 | — | — | absent | P4 no |
| Market price / movement | 1–3 | scoreboard moneyline (proven) | low | input (EV) | P1 |
| Calibration haircut | 0–6 | internal | none | metrics → stamp | P0 |
| Late-scratch news timing | n/a — leakage hazard | inside final 60min | high | absent | P4 no |

### NFL

| Factor | Effect (pp) | Source at freeze | Leakage risk | Status | Priority |
|---|---|---|---|---|---|
| Short week (Thursday) | 2–4 | schedule (proven) | low | spec rest = 0.0 by design — unmodelled exception | **P2 pre-register** |
| Bye-week rest | 1–2 | schedule | low | rest term 0 by design | P3 |
| QB1 injury / confirmation | 5–10 elite / 0–3 avg | practice reports — **unproven** | medium | absent | P2 probe |
| Weather (wind/rain/snow) | 1–3 win / 2–6 totals | forecasts — no feed | medium | absent | P3 |
| Travel / body clock | 1–2 | schedule | low | absent | P3 |
| Motivation (clinched / eliminated) | 2–5 | standings | low | stamp | P1 metrics |
| Officials | ~0 | — | — | absent | P4 |
| Market price / movement | 1–3 | scoreboard | low | input (EV) | P1 |
| Calibration haircut | 0–6 | internal | none | metrics → stamp | P0 |
| Regular-week rest asymmetry | ~0 (both ~7 days) | schedule | low | modeled 0 — correct | no action |

### NHL

| Factor | Effect (pp) | Source at freeze | Leakage risk | Status | Priority |
|---|---|---|---|---|---|
| Rest / B2B (incl. 3rd game) | true 2–4; modeled ≤ 0.6 | schedule (proven) | low | input (2.0/day cap — nearly inert, F5) | P2 ablation |
| Goalie confirmation (backup starting) | 2–4 | day-of / morning skate — **unproven** | medium-high (often day-of, usually pre-cutoff) | absent | **P2 probe — highest-value NHL factor** |
| Skater injuries | 1–4 | **unproven** | medium | absent | P2 probe |
| Travel (long road trips) | 1–2 | schedule | low | absent | P3 |
| Matchup / pace | 1–3 | derived | low | implicit | P3 |
| Venue | 2–3 baseline | constant | low | input (`VERIFY-IN-CODE`) | P3 |
| Motivation (standings) | 1–3 | standings | low | stamp | P1 |
| Officials | ~0 | — | — | absent | P4 |
| Market price / movement | 1–3 | scoreboard | low | input (EV) | P1 |
| Calibration haircut | 0–6 | internal | none | metrics → stamp | P0 |

*(Out of scope: MLB pitcher factors — no MLB model exists. Soccer "striker confirmation" is covered by the soccer injury row.)*

---

## 3. Statistical discipline

### 3.1 Pre-registration template (every hypothesis, no exceptions)

```
PR-<YYYY-MM-DD>-<NN>
Hypothesis:        <one sentence, direction specified>
Universe:          <exact population, e.g. "settled US winner picks, all rule versions">
Segment predicate: <code reference — the SegmentSpec in metrics_segments.py; no prose definitions>
Primary metric:    <walk-forward Brier on scope S via benchmark ablation>
Secondary metrics: <ECE, log-loss, live hit-vs-mean (descriptive only)>
Threshold:         <exact numeric rule, e.g. "hit <= mean - 2*SE at n=50">
Minimum n:         <selections AND fixtures, cluster-adjusted>
Review points:     <n or date checkpoints>
Promotion rule:    <what ships, as which rule version, with which gate values>
Registered:        <date, author>
Exclusions:        all data before registration date is post-hoc: labelled, shown
                   separately, never admissible as evidence.
```

Currently registered by this document: **PR-2026-12-30-01** (US haircut ≤ −5pp), **PR-2026-12-30-02** (rest-advantage/disadvantage segments), **PR-2026-12-30-03** (NFL Thursday short week, ablation arm), plus registered complements (haircut ≥ +5pp; all-sport haircut ≤ −5pp) to prevent one-sided reading.

### 3.2 Power table (binomial SE; "2σ delta" = smallest delta distinguishable from noise)

| n | SE @ p=0.50 | SE @ p=0.65 | SE @ p=0.75 | 2σ delta @ p=0.65 |
|---|---|---|---|---|
| 7 | 18.9pp | 18.0pp | 16.4pp | ±36.0pp |
| 20 | 11.2pp | 10.7pp | 9.7pp | ±21.3pp |
| 50 | 7.1pp | 6.7pp | 6.1pp | ±13.5pp |
| 200 | 3.5pp | 3.4pp | 3.1pp | ±6.7pp |

n required (2σ, p≈0.65) to detect a delta of: 5pp → ~365 observations; 10pp → ~91; 15pp → ~41; 20pp → ~23. **Consequences:** the n=7 haircut slice can only detect ≥ 36pp effects — it cannot adjudicate a 19pp claim. The NBA +19.9pp live delta (n=20) is 1.86σ. A 5pp miscalibration needs ~400 observations to confirm. Segments display no delta below n=30 and support no promotion case below n=50.

### 3.3 Multiple-comparisons discipline

Metrics already segments by ~15 factor sections × ~3–4 buckets ≈ **45 simultaneous comparisons per refresh**. At α=0.05, P(≥1 spurious "significant" bucket) ≈ 1 − 0.95⁴⁵ ≈ **90%** — expect 2–3 noise segments glowing at any time.
Rules:
1. Every metrics bucket shows n always; win-rate/delta/verdict text only at n ≥ 30 (`min_n_display`).
2. Any bucket not backed by a PR id is labelled "exploratory" and is inadmissible in promotion discussions.
3. Promotion requires the §3.1 chain: PR → n ≥ 50 → 2σ → walk-forward ablation with cluster-bootstrap 95% CI excluding 0 → split-half replication → new rule version.
4. Every claim reports the number of segments examined alongside it.
5. New slices discovered in review become *new* PRs with forward-only data — they may never cite the data that suggested them.

### 3.4 Walk-forward sample sizes and correlated-observation caveats

- Available walk-forward fixtures per scope: soccer 751–752 per market scope; NBA winner 411; NHL winner 541; NFL winner 192; NBA winner_total 404; NHL winner_total 540.
- **Combo scopes emit multiple correlated selections per fixture.** Design effect ≈ 1+(m−1)ρ; at m≈3, ρ≈0.3 → ≈1.6 → effective n ≈ 470 of 751. All combo-scope ECE/Brier figures must be cluster-bootstrapped by fixture (§6 v); unclustered combo ECE is a display number, never promotion evidence.
- **Live picks are gated subsets** (calibrated ≥ 60%/65% and, for US, edge ≥ 5pp; priced gates). Live hit-vs-mean therefore measures the *product* (model × selection × price), not model calibration. The benchmark (ungated, all walk-forward fixtures) is the unbiased estimator of model quality; live metrics are the business report.
- **Refusal-rate accounting:** any ablation arm that gates must report pick counts alongside Brier — a gate that refuses everything "improves" Brier vacuously.

---

## 4. Target architecture

```
PROVEN ESPN FEEDS (scoreboard odds: moneyline; finished scores; league calendars)
        │  fail-closed parsers (source.py, espn.py)
        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ STAMP LAYER (immutable freeze-time evidence)                            │
│  runner._ticket_stamp / runner._context_stamp                            │
│  selection, raw_p, calibrated_p, adjustment_pp*, curve_ece, price/EV,   │
│  strength, caps, form evidence (blend_weight, rest_days_home/away*,     │
│  rest_delta_days*, rest_elo, form_status*), context (table, last-5,     │
│  H2H, rest, motivation, season progress), rule_version, freeze_utc,     │
│  stamp_schema_version*        (* = added in Phase 0)                     │
└───────────────┬──────────────────────────────┬──────────────────────────┘
                │ reads ALL fields             │ reads ALL fields
                ▼                              ▼
┌───────────────────────────┐   ┌──────────────────────────────────────┐
│ TICKET BUILDER            │   │ METRICS SEGMENTS                     │
│ presentation.derive_      │   │ metrics_segments.py: pre-registered  │
│ tickets(stamps, rule_ver) │   │ SegmentSpecs, min-n display rules,   │
│ reads ONLY stamps + the   │   │ exploratory labels, PR ids           │
│ versioned rule config for │   │ (shadow flags logged here — never    │
│ the freeze date. Shadow   │   │  feed back into derivation)          │
│ flags are computed and    │   └──────────────────────────────────────┘
│ logged but NEVER read.    │
└───────────────┬───────────┘
                │ no data flows from builder back to model
                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ BENCHMARK / ABLATION LAYER (benchmark action; issues no picks)           │
│  ablation.py: arms = spec/gate variants (rest off, haircut gate, …)      │
│  walk-forward over 120-day archive; Brier/ECE/log-loss + cluster         │
│  bootstrap by fixture; refusal-rate audit                                │
│  >>> THE ONLY PATH by which a factor may enter MODEL INPUT or a RULE <<< │
└─────────────────────────────────────────────────────────────────────────┘
```

**Layer permission matrix** (who may use which factor):

| Factor | Stamp | Model input | Builder / rule | Metrics segment | Ablation arm |
|---|---|---|---|---|---|
| price / EV | ✓ captured | ✗ | ✓ (priced gate; cover_multiple; EV stamped, never gates in hitrate) | ✓ | ✓ |
| calibrated_p | ✓ | (output) | ✓ (65% floor) | ✓ | ✓ |
| adjustment_pp | ✓ (Phase 0) | ✗ never (it is downstream of the model) | ✗ until a promoted rule version | ✓ shadow (PR-01) | ✓ (gate arm) |
| rest_days / rest_elo | ✓ (Phase 0) | ✓ existing term | ✗ | ✓ shadow (PR-02) | ✓ (rest arms) |
| form blend | ✓ | ✓ | ✗ | ✓ | ✓ |
| injuries / lineups | ✓ `"unknown"` default (Phase 4) | ✗ until ablation | ✗ | ✓ shadow | later |
| context (table/H2H/motivation/season) | ✓ | ✗ | ✗ | ✓ | later |
| combo component/joint probs | ✓ | ✗ | ✗ (combos excluded) | ✓ | later (joint calibration) |

---

## 5. Phased roadmap

| Phase | Content | Entry criteria | Exit criteria | Rollback (forward-only) |
|---|---|---|---|---|
| **0 — Instrumentation** | Stamp schema v2 (`adjustment_pp`, rest fields, `form_status`, `stamp_schema_version`); sign convention fixed (F1); rest-term audit (§6 iv); metrics plumbing for new fields; all §7 tests | Owner approves this doc; golden replay currently green | 100% of new freezes carry schema v2; audit report names H1/H2 verdict with evidence; golden replay of full ledger byte-identical; RT-01…RT-20 green | None needed (additive fields; old stamps read as `None`). Defects are fixed forward; written stamps are never edited |
| **1 — Shadow metrics** | PR-01/02 segments live with min-n display; register NFL-Thursday PR-03; haircut complement segments | Phase 0 exit | `us_haircut_deep` reaches n=30 (first look) and n=50 (formal review), or 60 days elapse with n < 30 | Segments are display-only: disabling a segment changes no tickets |
| **2 — Walk-forward ablations** | Ablation harness (§6 v): rest off / cap-±3 arms on 411 NBA + 541 NHL; haircut-gate arm on benchmark winner scopes; cluster bootstrap; refusal-rate audit | Audit (Phase 0) proves the rest data path is point-in-time reproducible | Ablation report with CIs; each arm marked promote / keep / null against its pre-registered threshold | n/a — benchmark issues nothing |
| **3 — Gated builder changes** | *Only* if a pre-registered arm passes: new rule version (e.g. `ticket-hitrate-v2`) with the gate; mixed-rule days resolved by freeze date; metrics split by rule version | A Phase 2 arm passes its promotion threshold AND owner sign-off | One sprint of simulated (non-issuing) rule run reproducing expected tickets; mixed-rule-day tests green | Forward-only: ship `ticket-hitrate-v3` removing the gate. Stamps and old versions untouched; past tickets reproduce identically |
| **4 — Injury/lineup & combo-price probes** (fail-closed, time-boxed) | Summary shape discovery per league → contract fixtures → parser → `"unknown"`-default stamps (§6 vi); SGP price requirement checklist (§6 vii); `VERIFY-IN-CODE` whether totals appear in scoreboard odds | Probe budget approved; contract-fixture workflow merged | Either contracted shapes (stamping begins; model use still gated by row 8: ≥100 stamped fixtures/sport + ablation) or time-box closes with "no proven shape" and combos stay refused | Probes refuse by default; disabling changes nothing downstream (stamps stay `"unknown"`) |

---

## 6. Proposed code

All snippets are drop-in shaped against the module layout given. Anything marked `VERIFY-IN-CODE` must be confirmed against the repo before implementing; assumed names are flagged inline and are not to be invented silently.

### 6(i) Stamp schema v2 — `runner._ticket_stamp` + `_capture_missing_price`

New/changed stamp fields:

| Field | Type | Since | Meaning | `None` semantics |
|---|---|---|---|---|
| `stamp_schema_version` | int | 2 | schema marker | absent = v1 |
| `adjustment_pp` | float \| None | 2 | `100 × (calibrated − raw)`; **negative = haircut** (F1) | not recorded (v1 stamp) |
| `rest_days_home` / `rest_days_away` | int \| None | 2 | days since that team's previous *finished* game | no prior game in archive |
| `rest_delta_days` | int \| None | 2 | clamped home−away diff | either side unknown |
| `rest_elo` | float \| None | 2 | existing term, now explicit | term not computable |
| `blend_weight` | float \| None | 2 | form blend actually applied | form path not run |
| `form_status` | str \| None | 2 | `ok` / `partial_history` / `no_history` | v1 stamp |

```python
# --- src/factory321/automation/runner.py ------------------------------------
# PHASE 0. Additive stamp fields. Derivation MUST NOT read them until a
# promoted rule version does. Readers use .get() and treat None as
# "not recorded" -- NEVER as 0.0 (F5).

STAMP_SCHEMA_VERSION = 2


def _adjustment_pp(fixture: dict) -> float | None:
    """Calibration haircut in probability points: 100 * (calibrated - raw).
    Negative = curve cut the probability (haircut). Positive = curve raised it.
    Fail-closed: None unless both probabilities exist. Sign convention fixed
    by F1 -- do not "fix" the sign anywhere else."""
    block = fixture.get("calibration") or {}        # VERIFY-IN-CODE: key name
    raw = block.get("raw_probability")              # VERIFY-IN-CODE: key name
    cal = block.get("calibrated_probability")       # VERIFY-IN-CODE: key name
    if raw is None or cal is None:
        return None
    return round(100.0 * (cal - raw), 2)


def _rest_evidence(fixture: dict) -> dict:
    """Copy rest/form evidence from the model's fixture record into the stamp.
    Assumes sports_model attaches a form-evidence dict (VERIFY-IN-CODE: exact
    key/attribute). Returns {} when absent (soccer, v1 records)."""
    ev = fixture.get("form_evidence") or {}         # VERIFY-IN-CODE
    return {
        "rest_days_home": ev.get("rest_days_home"),
        "rest_days_away": ev.get("rest_days_away"),
        "rest_delta_days": ev.get("rest_delta_days"),
        "rest_elo": ev.get("rest_elo"),
        "blend_weight": ev.get("blend_weight"),
        "form_status": ev.get("status"),   # "ok" | "partial_history" | "no_history"
    }


# --- inside Runner._ticket_stamp (existing method; additive diff) -----------
def _ticket_stamp(self, fixture: dict, pick: dict, rule_version: str,
                  freeze_utc) -> dict:
    stamp = self._base_stamp(fixture, pick)         # EXISTING fields, UNCHANGED:
    #   selection, market, league, kickoff_sast, raw_probability,
    #   calibrated_probability, price, ev, edge, curve_ece, strength, caps,
    #   rule_version, freeze_utc ...                  (VERIFY-IN-CODE exact set)
    stamp["stamp_schema_version"] = STAMP_SCHEMA_VERSION
    stamp["adjustment_pp"] = _adjustment_pp(fixture)
    stamp.update(_rest_evidence(fixture))
    return stamp


# --- _capture_missing_price: later pre-deadline price attach (existing) -----
def _capture_missing_price(self, stamp: dict, fixture: dict, now_utc) -> dict:
    """Attach a price to a frozen-unpriced pick at a later pre-deadline scan.

    INVARIANTS (tested by RT-01, RT-19):
      * freeze-time evidence (selection, probabilities, adjustment_pp, rest
        fields, rule_version, freeze_utc) is NEVER rewritten;
      * the original ledger row is preserved; price fields are appended to a
        copy (VERIFY-IN-CODE: ledger append-vs-update semantics);
      * capture is refused after the 60-minute cutoff;
      * no proven price path -> return unchanged (refusal).
    """
    kickoff = stamp["kickoff_utc"]                  # VERIFY-IN-CODE: key name
    if now_utc >= kickoff - timedelta(minutes=60):  # RT-19
        return stamp
    if stamp.get("price") is not None:
        return stamp

    price = self._scoreboard_price(fixture)         # existing PROVEN path
    if price is None:
        price = self._summary_pickcenter_price(fixture)  # fail-closed fallback
    if price is None:
        return stamp                                # refusal, no invented price

    out = dict(stamp)                               # copy-on-write
    out["price"] = price
    cal = stamp.get("calibrated_probability")
    if cal is not None:
        out["ev"] = round(100.0 * (cal * price - 1.0), 2)   # EV% at captured price
        # out["edge"] = ...   # VERIFY-IN-CODE: reuse the existing edge formula
    out["price_captured_at"] = now_utc.isoformat(timespec="seconds")
    # adjustment_pp / rest_* are freeze-time evidence: deliberately NOT
    # recomputed here. They ride along untouched in the copy.
    return out
```

**Tests:** RT-01 (price capture never rewrites freeze fields), RT-05 (v1 stamp missing new fields → `None`, no `KeyError`, never `0.0`), RT-19 (capture refused inside cutoff), RT-02 (golden replay unchanged).
**Acceptance:** every new freeze carries schema v2 with the seven new fields; replaying the existing ledger reproduces PICKS byte-identically; a stamp hashed before price capture keeps its hash over all freeze-time fields after capture.

### 6(ii) Shadow-mode haircut awareness — `presentation.derive_tickets`

```python
# --- src/factory321/automation/presentation.py -------------------------------
# PHASE 0/1. Shadow flags are computed, logged and segmented -- NEVER read by
# derivation. Output of derive_tickets is byte-identical with/without this.

from dataclasses import dataclass, asdict

SHADOW_FLAG_SPECS_VERSION = 1
HAIRCUT_DEEP_PP = -5.0          # PR-2026-12-30-01 (negative = haircut, F1)


@dataclass(frozen=True)
class ShadowFlags:
    haircut_deep: bool | None        # adjustment_pp <= -5.0
    haircut_positive: bool | None    # adjustment_pp >= +5.0 (registered complement)
    rest_disadvantage: bool | None   # backed side rested >= 1 day LESS than opp
    rest_advantage: bool | None      # backed side rested >= 1 day MORE than opp


def compute_shadow_flags(stamp: dict) -> ShadowFlags:
    adj = stamp.get("adjustment_pp")                # None on v1 stamps
    rdh, rda = stamp.get("rest_days_home"), stamp.get("rest_days_away")
    backed_home = stamp.get("backed_side") == "home"   # VERIFY-IN-CODE: field
    rest_delta = None
    if rdh is not None and rda is not None:
        rest_delta = (rdh - rda) if backed_home else (rda - rdh)
    return ShadowFlags(
        haircut_deep=None if adj is None else adj <= HAIRCUT_DEEP_PP,
        haircut_positive=None if adj is None else adj >= 5.0,
        rest_disadvantage=None if rest_delta is None else rest_delta <= -1,
        rest_advantage=None if rest_delta is None else rest_delta >= 1,
    )


def derive_tickets(stamps, rule_version, shadow_log: list | None = None):
    """UNCHANGED DERIVATION. shadow_log (metrics/benchmark callers only)
    receives per-stamp flags for segmentation; derivation never reads them.
    (VERIFY-IN-CODE: derive_tickets is module-level vs method — keep the
    existing shape and add only the optional third argument.)"""
    tickets = _derive_tickets_impl(stamps, rule_version)    # existing logic
    if shadow_log is not None:
        for s in stamps:
            shadow_log.append({
                "stamp_id": s.get("stamp_id"),              # VERIFY-IN-CODE
                "flags": asdict(compute_shadow_flags(s)),
                "rule_version": rule_version,
            })
    return tickets
```

**Tests:** RT-03 (derive with vs without `shadow_log` → identical tickets; property test over 1,000 seeded random stamps), RT-02.
**Acceptance:** zero behavioural delta provable by golden replay; shadow log rows appear in metrics input for PR-01/02 segments.

### 6(iii) Pre-registered metrics segments with minimum-n display

```python
# --- src/factory321/automation/metrics_segments.py (NEW) ---------------------
# Pre-registered segment registry. Rules (§3):
#  * every segment has a PR id, registration date, exact predicate, min_n;
#  * rows below min_n render n only -- no hit rate, no delta, no verdict;
#  * pre-registration-date data is shown separately as "post-hoc, not
#    evidence" and never merged into the registered window.
# Integration point into the existing metrics builder: VERIFY-IN-CODE.

import statistics
from dataclasses import dataclass
from typing import Callable

US_SPORTS = {"nba", "nfl", "nhl"}


@dataclass(frozen=True)
class SegmentSpec:
    key: str
    pr_id: str
    registered_on: str                 # ISO date (SAST)
    description: str
    predicate: Callable[[dict], bool]
    min_n_display: int = 30


def _adj(r: dict) -> float | None:
    return r.get("adjustment_pp")


def _rest_delta_backed(r: dict) -> int | None:
    ctx = r.get("context") or {}       # context stamps (runner._context_stamp)
    return ctx.get("rest_delta_backed")    # VERIFY-IN-CODE: field name


PRE_REGISTERED_SEGMENTS: tuple[SegmentSpec, ...] = (
    SegmentSpec(
        key="us_haircut_deep", pr_id="PR-2026-12-30-01", registered_on="2026-12-30",
        description="US winner picks, adjustment_pp (cal-raw) <= -5.0",
        predicate=lambda r: (r.get("sport") in US_SPORTS
                             and r.get("market") == "winner"
                             and _adj(r) is not None and _adj(r) <= -5.0),
    ),
    SegmentSpec(  # registered complement: prevents one-sided reading
        key="us_haircut_positive", pr_id="PR-2026-12-30-01", registered_on="2026-12-30",
        description="US winner picks, adjustment_pp >= +5.0",
        predicate=lambda r: (r.get("sport") in US_SPORTS
                             and r.get("market") == "winner"
                             and _adj(r) is not None and _adj(r) >= 5.0),
    ),
    SegmentSpec(
        key="all_haircut_deep", pr_id="PR-2026-12-30-01", registered_on="2026-12-30",
        description="All picks, adjustment_pp <= -5.0",
        predicate=lambda r: _adj(r) is not None and _adj(r) <= -5.0,
    ),
    SegmentSpec(
        key="rest_advantage_backed", pr_id="PR-2026-12-30-02", registered_on="2026-12-30",
        description="Backed side has >= 1 more rest day than opponent",
        predicate=lambda r: (_rest_delta_backed(r) is not None
                             and _rest_delta_backed(r) >= 1),
    ),
    SegmentSpec(
        key="rest_disadvantage_backed", pr_id="PR-2026-12-30-02", registered_on="2026-12-30",
        description="Backed side has >= 1 fewer rest day than opponent",
        predicate=lambda r: (_rest_delta_backed(r) is not None
                             and _rest_delta_backed(r) <= -1),
    ),
)


def render_segment(records: list[dict], spec: SegmentSpec) -> dict:
    """One metrics row. Registered-window records only for the delta;
    pre-registration records counted separately and labelled post-hoc."""
    hits = [r for r in records if spec.predicate(r)]
    in_window = [r for r in hits
                 if (r.get("settled_date") or "") >= spec.registered_on]
    n = len(in_window)
    row = {"key": spec.key, "pr_id": spec.pr_id, "n": n,
           "n_posthoc_preregistration": len(hits) - n}
    if n < spec.min_n_display:
        row["display"] = f"insufficient sample (n={n} < {spec.min_n_display})"
        return row                                   # RT-11
    wins = sum(1 for r in in_window if r.get("won"))
    mean_p = statistics.fmean(r["calibrated_probability"] for r in in_window)
    se = (mean_p * (1.0 - mean_p) / n) ** 0.5
    row.update(
        wins=wins, losses=n - wins, hit=wins / n, mean_p=mean_p,
        delta_pp=round(100.0 * (wins / n - mean_p), 2),
        se_pp=round(100.0 * se, 2),
        sigma=round((wins / n - mean_p) / se, 2) if se else None,
        segments_examined=len(PRE_REGISTERED_SEGMENTS),   # §3.3 rule 4
        display="ok",
    )
    return row


def render_all(records: list[dict]) -> list[dict]:
    return [render_segment(records, s) for s in PRE_REGISTERED_SEGMENTS]
```

**Tests:** RT-11 (n=29 → "insufficient sample", no delta), post-hoc/registered window split correctness, predicate determinism (same record → same bucket).
**Acceptance:** metrics output renders the five segments; the existing exploratory buckets remain but are labelled exploratory; no segment below min-n shows a win rate.

### 6(iv) Rest-term audit + explicit rest-day evidence — `sports_model.py`

```python
# --- src/factory321/automation/sports_model.py -------------------------------
# PHASE 0. (1) Make form-evidence 'None' unambiguous (F5). (2) Audit why NBA
# freezes 27-29 Dec stamped form=None while NHL stamped numeric rest_elo.
# VERIFY-IN-CODE: existing form/function names — extend, do not rename.


def rest_days_before(team_id, kickoff_dt, finished_games) -> int | None:
    """Days since the team's previous FINISHED game, strictly before kickoff.
    None when the team has no prior game in the archive (first game of the
    archive window). Point-in-time safe: caller passes only games already
    finished at the freeze being evaluated."""
    prev = max((g.kickoff for g in finished_games
                if team_id in (g.home_id, g.away_id) and g.kickoff < kickoff_dt),
               default=None)
    if prev is None:
        return None
    return max(0, (kickoff_dt.date() - prev.date()).days)     # SAST dates


def form_evidence(fixture, history, spec) -> dict:
    """Extended version of the existing form-evidence builder
    (VERIFY-IN-CODE current signature/return shape). Always reports
    rest_days + a status reason code; 'None' is never ambiguous again."""
    kickoff = fixture["kickoff"]                              # VERIFY-IN-CODE
    window = [g for g in history
              if g.finished and kickoff - spec.form_window <= g.kickoff < kickoff]
    rdh = rest_days_before(fixture["home_id"], kickoff, history)
    rda = rest_days_before(fixture["away_id"], kickoff, history)

    if not window:
        # H1 lands here: no finished games in the form window at freeze time.
        return {"status": "no_history", "rest_days_home": rdh,
                "rest_days_away": rda, "rest_delta_days": None,
                "rest_elo": None, "blend_weight": 0.0}
    if rdh is None or rda is None:
        return {"status": "partial_history", "rest_days_home": rdh,
                "rest_days_away": rda, "rest_delta_days": None,
                "rest_elo": None, "blend_weight": 0.0}

    d = max(-spec.rest_cap_days, min(spec.rest_cap_days, rdh - rda))
    return {"status": "ok", "rest_days_home": rdh, "rest_days_away": rda,
            "rest_delta_days": d, "rest_elo": spec.rest_elo_per_day * d,
            "blend_weight": spec.max_form_blend,     # VERIFY-IN-CODE: actual blend calc
            "form_elo": None}                        # VERIFY-IN-CODE: actual value


@dataclass(frozen=True)
class RestAuditRow:
    freeze_utc: str
    league: str
    home: str
    away: str
    games_in_window_home: int | None   # finished games in form window AT freeze
    games_in_window_away: int | None
    rest_days_home: int | None
    rest_days_away: int | None
    stamped_form: object               # what the ledger actually recorded
    verdict: str                       # "history_absent" | "code_path_changed"
                                       # | "consistent" | "zero_rest_diff"


def audit_rest_term(archive, ledger_freezes) -> list[RestAuditRow]:
    """Replay each historical NBA/NHL freeze against the archive AS IT WAS
    (only games finished before the freeze timestamp). Decision table:
      games_in_window == 0 and stamped form is None  -> "history_absent"  (H1)
      games_in_window  > 0 and stamped form is None  -> "code_path_changed" (H2)
      stamped form populated and rest_delta == 0     -> "zero_rest_diff"   (H3)
      else                                            -> "consistent"
    Writes a benchmark-style report; never issues picks. Cross-checks the
    NHL/NBA asymmetry (F2): NHL rows in the same window should already be
    'consistent' if H1 is per-league history availability."""
    ...
```

**Tests:** RT-12 (neutral site / missing history / NFL weekly: `rest_delta` `None` vs 0 vs `rest_elo` 0.0 with `status="ok"` all distinct), RT-13 (1-day NBA diff → `rest_elo ±4.0`; NHL → ±2.0), RT-18 (point-in-time: games finishing after freeze excluded).
**Acceptance:** audit report classifies every 27–29 Dec NBA freeze and the contemporaneous NHL freezes; the H1-vs-H2 question is answered with data, not narrative; `form_status` populates on all new stamps.

### 6(v) Benchmark / ablation harness

```python
# --- src/factory321/automation/ablation.py (NEW) -----------------------------
# PHASE 2. Plugs into the existing benchmark action (VERIFY-IN-CODE its
# entrypoint/CLI). Walk-forward protocol identical to the benchmark: refit
# calibration on the past, evaluate the next fixture, never look ahead.
# Issues no picks. Every gating arm reports pick counts (refusal audit).

from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class AblationArm:
    name: str
    spec_overrides: Mapping[str, object]    # e.g. {"rest_elo_per_day": 0.0}
    gate_overrides: Mapping[str, object]    # e.g. {"exclude_adjustment_lte": -5.0}


DEFAULT_ARMS: tuple[AblationArm, ...] = (
    AblationArm("baseline"),
    AblationArm("rest_off",      spec_overrides={"rest_elo_per_day": 0.0}),
    AblationArm("rest_cap3",     spec_overrides={"rest_cap_days": 3}),     # hypothesis
    AblationArm("haircut_gate",  gate_overrides={"exclude_adjustment_lte": -5.0}),
)


@dataclass(frozen=True)
class ArmResult:
    arm: str
    n_fixtures: int
    n_picks: int                 # refusal-rate audit: a gate that refuses
    brier_cal: float             # everything "improves" Brier vacuously
    brier_raw: float
    ece_pp: float                # clustered (see cluster_bootstrap_delta)
    log_loss: float


def run_arm(arm: AblationArm, fixtures: Sequence, archive) -> ArmResult:
    """Walk-forward replay with the arm's spec/gate overrides applied.
    VERIFY-IN-CODE: how SPECS are instantiated per sport in sports_model.py
    and how the benchmark enumerates fixtures per scope."""
    ...


def cluster_bootstrap_delta(metric_a: Sequence[float],
                            metric_b: Sequence[float],
                            cluster_ids: Sequence[str],
                            n_boot: int = 2000, seed: int = 13):
    """Resample CLUSTERS (fixture ids), not rows: combo scopes emit several
    correlated selections per fixture (§3.4). Returns (mean_delta, lo95, hi95).
    Seeded for reproducibility (RT-17)."""
    ...


def ablation_report(arms: Sequence[AblationArm] = DEFAULT_ARMS,
                    sports: Sequence[str] = ("nba", "nhl")) -> dict:
    """Writes benchmark/ablation_<date>.json: per-arm ArmResult, pairwise
    deltas vs baseline with cluster-bootstrap 95% CIs, pick counts, and the
    pre-registered promotion verdict for each arm (promote/keep/null)."""
    ...
```

**Tests:** RT-17 (seeded bootstrap reproducible), refusal-rate reporting, no-pick-emission guard (harness cannot write PICKS files).
**Acceptance:** `rest_off` vs `baseline` and `haircut_gate` vs `baseline` produce CI-bearing deltas over 411 NBA + 541 NHL fixtures; report marks each arm against its pre-registered threshold.

### 6(vi) Fail-closed ESPN summary injury/lineup probe (Phase 4)

```python
# --- src/factory321/automation/probes/espn_summary_probe.py (NEW) ------------
# PHASE 4. FAIL-CLOSED. Nothing here runs on the pick path. HARD RULE: no
# ESPN field names are asserted in code. Key paths are DATA, discovered from
# captured JSON and frozen as checked-in contract fixtures under
# tests/data/espn_summary_contracts/<league>/. Unproven shape => refusal.

PROBE_STATUS = "discovery"        # discovery -> contracted -> active | refused
INJURY_UNKNOWN = "unknown"        # the ONLY default; never "fit"/"out"


def probe_fetch_summary(event_id: str, league: str, at_utc) -> dict | None:
    """Probe-only fetch of the summary endpoint. REFUSES (None) when
    at_utc is inside the 60-minute cutoff or after kickoff: post-freeze feed
    state must never reach a stamp (leakage guard RT-08). VERIFY-IN-CODE:
    summary URL construction — reuse whatever source.py already builds."""
    ...


def discover_paths(summary_json: dict) -> dict:
    """Walk the raw JSON; record every key path + primitive type to a sidecar
    (probes/discovery/<league>/<event_id>.json). Pure observation: no
    interpretation, no field-name assumptions."""
    ...


def freeze_contract(discovery_dir: str, contract_path: str) -> None:
    """Promote an observed shape to a contract fixture (checked-in JSON +
    expected paths). A human reviews the diff; nothing auto-promotes."""


def validate_shape(summary_json: dict, contract: dict) -> bool:
    """Exact-match validation: every contract path present with the same type.
    Any drift (missing key, renamed key, type change) -> False."""


def parse_injury_designations(summary_json: dict, contract: dict) -> dict | None:
    """Return {"home": [...], "away": [...]} or None on ANY mismatch.
    NEVER guess: a missing/renamed field is a refusal, not an empty list.
    All path strings come from the contract, never from literals in code."""


def stamp_injuries(parsed: dict | None, stamp: dict) -> None:
    """Stamp writer with refusal defaults (RT-09)."""
    if parsed is None:
        stamp["injury_status_home"] = INJURY_UNKNOWN
        stamp["injury_status_away"] = INJURY_UNKNOWN
        stamp["injury_source"] = "unproven_or_absent"
    else:
        stamp["injury_status_home"] = summarise(parsed["home"])  # opaque list
        stamp["injury_status_away"] = summarise(parsed["away"])
        stamp["injury_source"] = "espn_summary_contract_v1"
    # Stamps are immutable: a later fetch with different content appends a new
    # observation record; it NEVER rewrites the frozen values (RT-08).
```

**Tests:** RT-07 (mutate contract fixture → parser returns `None`), RT-08 (post-freeze fetch never mutates a stamp), RT-09 (absent fields → `"unknown"`, never `"fit"`/`"out"`).
**Acceptance:** per league either a frozen contract + stamps accumulating `"unknown"`-defaulted evidence, or a time-boxed close-out recording "no proven shape"; zero code paths from probe to model or builder.

### 6(vii) Combo-leg price capture requirements + builder exclusion

```python
# --- src/factory321/automation/presentation.py (constants) -------------------
# Combos are excluded from ticket builders. This is now an EXPLICIT rule, not
# an accident of the winner edge gate winning (Q2 action 3).

COMBO_MARKETS = frozenset({"1x2_over25", "1x2_btts", "winner_total"})
TICKET_ELIGIBLE_MARKETS = frozenset({"winner", "1x2", "double_chance"})  # unchanged


def is_ticket_eligible(stamp: dict) -> bool:
    if stamp["market"] in COMBO_MARKETS:
        return False                    # R0: combos never ticket-eligible today
    return stamp["market"] in TICKET_ELIGIBLE_MARKETS and _passes_rule_gates(stamp)


# SGP PRICE CAPTURE REQUIREMENTS (currently unsatisfiable -> combos excluded):
# R1  A same-game-parlay price must be ONE captured number for the EXACT leg
#     set (win + over), from a contract-frozen, proven feed path.
# R2  Component prices (moneyline; total line if it EVER appears in
#     scoreboard odds — VERIFY-IN-CODE, do not assume) may be stamped
#     separately, but are NEVER composed into a parlay price: composing
#     assumes a book margin the system does not know.
# R3  Absent price => no ticket leg, ever. No fair-odds fallback, no assumed
#     hold, no EV estimate from composed components.
# R4  Combo picks remain standalone paper picks (evidence accumulation only,
#     row 10) feeding future direct joint calibration.
```

**Tests:** RT-10 (unpriced combo never becomes a ticket leg), RT-20 (grep-level guard: no code path multiplies component prices into a parlay price).
**Acceptance:** `is_ticket_eligible` returns `False` for all three combo markets regardless of gate values; ticket derivation output unchanged today.

### 6(viii) Versioned-rule config (forward-only)

```python
# --- src/factory321/automation/rules.py (NEW, or a section of presentation.py)
# Forward-only versioned ticket rules. Derivation selects the rule by FREEZE
# DATE, never by current time: past tickets reproduce identically forever.

from dataclasses import dataclass


@dataclass(frozen=True)
class TicketRule:
    version: str
    effective_from: str                       # SAST date, inclusive
    eligible_markets: frozenset
    leg_probability_floor: float | None       # hitrate gate (calibrated prob)
    leg_ev_floor: float | None                # standard gate (EV %) — stamped,
                                              # never gating, in hitrate rules
    require_priced: bool
    require_calibration_active: bool
    curve_ece_max_pp: float
    max_legs: int
    max_tickets: int
    max_per_league: int
    cover_multiple: float | None
    min_legs: int
    exclude: tuple = ()                       # promoted gates only


TICKET_RULES: tuple[TicketRule, ...] = (
    TicketRule(
        version="ticket-standard",
        effective_from="2026-12-29",
        eligible_markets=frozenset({"winner", "1x2", "double_chance"}),
        leg_probability_floor=None, leg_ev_floor=5.0,
        require_priced=True, require_calibration_active=True,
        curve_ece_max_pp=5.0,
        max_legs=4, max_tickets=4, max_per_league=2,
        cover_multiple=None, min_legs=1,
    ),
    TicketRule(
        version="ticket-hitrate",             # CURRENT
        effective_from="2026-12-30",
        eligible_markets=frozenset({"winner", "1x2", "double_chance"}),
        leg_probability_floor=0.65, leg_ev_floor=None,
        require_priced=True, require_calibration_active=True,
        curve_ece_max_pp=5.0,
        max_legs=4, max_tickets=4, max_per_league=2,
        cover_multiple=2.5, min_legs=2,
        exclude=(),                           # NO haircut gate — shadow only
    ),
    # EXAMPLE — NOT ACTIVE. Ships only if PR-2026-12-30-01 passes Phase 2+3:
    # TicketRule(
    #     version="ticket-hitrate-v2",
    #     effective_from="<promotion date>",
    #     eligible_markets=frozenset({"winner", "1x2", "double_chance"}),
    #     leg_probability_floor=0.65, leg_ev_floor=None,
    #     require_priced=True, require_calibration_active=True,
    #     curve_ece_max_pp=5.0,
    #     max_legs=4, max_tickets=4, max_per_league=2,
    #     cover_multiple=2.5, min_legs=2,
    #     exclude=(("adjustment_pp_lte", -5.0),),
    # ),
)


def rule_for_freeze(freeze_date_sast: str) -> TicketRule:
    eligible = [r for r in TICKET_RULES if r.effective_from <= freeze_date_sast]
    if not eligible:
        raise Refusal(f"no ticket rule effective on {freeze_date_sast}")
    return max(eligible, key=lambda r: r.effective_from)
```

**Tests:** RT-04 (mixed-rule days: freeze 2026-12-29 23:59 → `ticket-standard`; 2026-12-30 00:01 → `ticket-hitrate`), RT-14 (post-promotion interplay: calibrated 76%, `adjustment_pp −9`, ECE 4.9 → v1 includes, v2 excludes, both stable across replays), RT-15 (ECE boundary 5.00/5.01), RT-16 (cover unreachable → refusal recorded).
**Acceptance:** rule selection depends only on freeze date; adding a version never changes derivation of stamps frozen under earlier versions; ledger replays under each historical rule version reproduce the PICKS files exactly.

---

## 7. Red-team test plan

| ID | Test | Property under attack |
|---|---|---|
| RT-01 | `test_price_capture_never_rewrites_freeze_fields` — capture price on a frozen stamp; assert selection/probabilities/`adjustment_pp`/rest fields/`rule_version`/`freeze_utc` byte-identical | Stamp immutability |
| RT-02 | `test_derivation_golden_replay` — replay full ledger snapshot → PICKS files byte-identical to stored artifacts, before and after every change in this document | Reproducibility |
| RT-03 | `test_shadow_flags_do_not_alter_derivation` — derive with/without `shadow_log` over 1,000 seeded random stamps; assert identical tickets | Shadow-only guarantee |
| RT-04 | `test_mixed_rule_day` — freezes on both sides of a rule `effective_from` boundary derive under their own versions | Forward-only versioning |
| RT-05 | `test_v1_stamp_missing_new_fields` — schema-v1 stamps: `.get()` everywhere; `None`, never `0.0`; no `KeyError` | Backward compatibility |
| RT-06 | `test_scoreboard_odds_absent` — fixture with no odds object → no price, no exception, no invented price | Fail-closed feeds |
| RT-07 | `test_summary_shape_drift_refuses` — delete/rename/type-change any contract path → parser returns `None` | Fail-closed unproven shapes |
| RT-08 | `test_post_freeze_fetch_never_mutates_stamp` — probe fetch at t > freeze with different content appends an observation, never rewrites frozen values | Leakage |
| RT-09 | `test_injury_unknown_default` — absent/unproven injury fields stamp `"unknown"`, never `"fit"`/`"out"` | Refusal defaults |
| RT-10 | `test_unpriced_combo_never_ticket_leg` — combo stamp with no price (and even with component prices) cannot enter any ticket | Fail-closed combo pricing |
| RT-11 | `test_segment_min_n_hidden` — n=29 renders "insufficient sample"; no win rate, no delta, no verdict | Small-n false positives |
| RT-12 | `test_rest_zero_cases` — neutral site, missing history, NFL weekly: `rest_delta None` vs `0` vs `rest_elo 0.0 with status ok` are three distinct, correct states | Rest-term degeneracy |
| RT-13 | `test_rest_diff_back_to_back` — 1-day NBA diff → `rest_elo ±4.0`; NHL → ±2.0; 3-day diff clamps at spec caps | Spec conformance |
| RT-14 | `test_haircut_gate_interplay` — calibrated 76%, `adjustment_pp −9.0`, ECE 4.9pp: v1 includes and ranks first; v2 (EXAMPLE) excludes; both replay stably | Gate composition |
| RT-15 | `test_ece_gate_boundary` — ECE 5.00 vs 5.01 around the ticket gate | Boundary determinism |
| RT-16 | `test_cover_multiple_unreachable_refuses` — all candidate legs 65% with realistic margins → no 2.5x combination → ticket refuses and refusal is recorded | Refusal is an output |
| RT-17 | `test_cluster_bootstrap_seeded_reproducible` — same seed → same CI | Ablation determinism |
| RT-18 | `test_context_stamp_point_in_time` — fixtures finishing after the freeze timestamp never enter `_context_stamp` or form evidence | Leakage |
| RT-19 | `test_price_capture_inside_cutoff_refused` — capture attempt at t ≥ kickoff−60min returns unchanged stamp | Freeze policy |
| RT-20 | `test_no_parlay_price_composition` — static/behavioral guard: no code path multiplies component prices into a combo price | Fail-closed pricing |

Additional properties to verify once, in code, before Phase 0 merges: whether totals ever appear in scoreboard odds objects (feeds row 9 / R2); whether a code-version stamp exists for correlating H2 with deploys; exact ledger append-vs-update semantics for price capture.

---

## 8. Risks and failure modes

| # | Risk | Mechanism | Mitigation |
|---|---|---|---|
| R1 | Calibration absorbs a feature, then a builder gate double-counts it | Rest enters Elo; the reliability curve learns the residual; a later haircut/rest gate re-prices what the model already prices, excluding good picks | Layer permissions (§4): gates only on stamped evidence not already in the model; when in doubt, ablate the *pair* (feature + gate), not the gate alone |
| R2 | Books price injury news, so probability gains never become EV | Model Brier improves; captured price already moved; edge unchanged or worse; ROI does not follow | State expectations up front (Q3c): under the hit-rate philosophy Brier improvement is still valuable; EV is stamped for accounting; never claim ROI gains from injury inputs |
| R3 | Correlated combo observations overstate ECE quality | Multiple selections per fixture shrink effective n (~470 of 751); 1x2_over25's 1.20pp looks better than it is | Cluster bootstrap mandatory (§6 v); combo scopes never promoted on unclustered ECE; direct joint calibration only at n ≥ 200 settled |
| R4 | Freeze-cutoff conflicts if lineup timing changes | NBA starters ~30min pre-tip; any future move of the cutoff (or a league changing announcement timing) silently changes what is knowable at freeze | Cutoff changes are versioned policy changes with new tests; leakage guards (RT-08, RT-19) refuse in-cutoff reads regardless; never read feeds inside the final 60 min |
| R5 | Sign-convention drift on `adjustment_pp` | Two conventions already coexist in the evidence (F1); a future reader flips the sign and gates the wrong tail | One definition in the stamp doc + a sign-convention unit test asserting Miami-style values are negative |
| R6 | Stamp schema drift breaks golden replay | New fields, renamed keys, in-place rewrites | Additive-only schema; versioned; tolerant reader (RT-05); golden replay in CI (RT-02) |
| R7 | Small-n seduction | NBA +19.9pp (n=20, 1.9σ) and 8/8 buckets will tempt promotion | §3 protocol; min-n display; PR ids on every segment |
| R8 | Refusal-rate invisibility | A gate that refuses everything "improves" every metric | Every ablation arm and rule version reports pick counts alongside metrics |
| R9 | Multiple comparisons manufacturing signals | ~45 buckets per refresh → 2–3 spurious "significant" segments at any time | §3.3 rules; exploratory labelling; forward-only PR data |
| R10 | Narrative pressure from the three US losses | n=3 anecdotes with no common mechanism (two haircut-profile, one pick'em) | This document's Q1/Q3 answers are the standing rebuttal; hypotheses are cheap, gates need n |
| R11 | NHL rest term creating false coverage | ±4 Elo ≈ 0.6pp — "rest is modeled" when it is nearly inert | F5 flag; `rest_days` stamps make the term's actual application auditable |
| R12 | Mixed-rule-day metrics blending | 2026-12-29/30 boundary means one metrics refresh spans two rule versions | Metrics split by `rule_version` stamp (Phase 3 exit criterion) |

---

## 9. Decisions needed from the owner

1. **Confirm the 65% leg floor** (row 15). It already excludes the 60–62% profile shared by the motivating losses. Recommendation: keep.
2. **Confirm the 2.5x `cover_multiple`** (row 16) — and confirm the intended behaviour when no leg combination reaches 2.5x (refusal, F4/RT-16). Recommendation: keep; refusal is the feature.
3. **Haircut threshold** (rows 3–4): approve PR-2026-12-30-01 as shadow-only at ≤ −5pp, or name a different threshold *before* data collection starts. Recommendation: −5pp shadow-only.
4. **Appetite for a labelled high-variance combo slot** (rows 9/11): the arithmetic in Q4 shows ~7–8x realistic (not 10x) for three 47% legs, at 15–25% hold. Recommendation: no slot until a proven SGP price path and combo ECE ≤ 3pp exist; standalone combo paper picks continue.
5. **Freeze cutoff** (row 12): keep 60 min (lineups unreachable, price window intact) or move to 30 min for confirmed starters. Recommendation: keep 60 min.
6. **Approve Phase 4 probe budget** (rows 7/8): time-boxed, fail-closed, no model/builder use. Recommendation: approve; NHL goalie confirmation is the highest-value target.
7. **Confirm EV remains stamped in hit-rate rules for accounting** (it already does — keep it that way).
8. **Confirm standalone combo picks continue** (row 10) so direct joint calibration becomes possible at n ≥ 200 settled per scope.

---

## 10. Appendix

### 10.1 Formulas

**Elo → probability** (classic logistic; `VERIFY-IN-CODE` the scale constant `S` actually used in `sports_model.py` — the SPECS "scale" values 10/16/5 are margin-of-victory normalization):

P = 1 / (1 + 10^(−ΔElo / S)),  with S = 400:
ΔP ≈ (ln 10 / S) · P(1−P) · ΔElo = 0.005756 · P(1−P) · ΔElo

| ΔElo | ΔP at P=0.50 | ΔP at P=0.65 |
|---|---|---|
| ±4 (NHL rest max; NBA 1-day diff) | ±0.58pp | ±0.52pp |
| ±8 (NBA rest max) | ±1.15pp | ±1.05pp |
| ±16 (hypothesis arm) | ±2.30pp | ±2.09pp |
| ±25 (proposed star-OUT cap) | ±3.59pp | ±3.27pp |
| ±50 | ±7.14pp | ±6.53pp |

**Binomial SE:** SE = √(p(1−p)/n). **2σ detectable delta:** 2·SE. **n required (2σ):** n ≈ (2·√(p(1−p))/δ)².

**EV at decimal price d:** EV% = 100·(p·d − 1). **Book hold h on a parlay:** offered = fair·(1−h) ⇒ EV = 1−h regardless of p; +EV requires model joint p > 1/offered.

**Design effect (cluster correlation):** DE = 1 + (m−1)ρ; effective n = n/DE (m≈3 selections/fixture, ρ≈0.3 ⇒ DE≈1.6).

### 10.2 Combined-odds scenarios (3 legs unless stated; 2-leg row for the issued pair)

| Legs | Joint p | Fair | @5% hold | @15% hold | @25% hold |
|---|---|---|---|---|---|
| 0.531 × 0.471 (issued pair) | 25.0% | 4.00x | 3.80x | 3.40x | 3.00x |
| 0.30 × 0.30 × 0.30 | 2.70% | 37.0x | 35.2x | 31.5x | 27.8x |
| 0.40 × 0.40 × 0.40 | 6.40% | 15.6x | 14.8x | 13.3x | 11.7x |
| 0.47 × 0.47 × 0.47 | 10.38% | 9.63x | 9.15x | 8.19x | 7.22x |
| 0.53 × 0.53 × 0.53 | 14.89% | 6.72x | 6.38x | 5.71x | 5.04x |
| 0.65 × 0.65 × 0.65 (hit-rate ticket) | 27.5% | 3.64x | 3.46x | 3.10x | 2.73x |

Owner's "~10x for three legs": only at ≈47% legs with ≤ ~4% hold (fair 9.63x); realistic SGP holds give 7.2–8.2x (EV −15% to −25% by construction). A 10x offer on 47% legs would be +3.8% EV. Contrast: 3×65% hit-rate ticket = 27.5% hit at ≈3.2–3.5x offered (passes the 2.5x cover).

### 10.3 Evidence tables (restated, snapshot 2026-12-30 15:18 UTC)

**Overall:** 84 frozen; 53W-18L settled (71 picks, 74.65%); Brier calibrated 0.1807 / raw 0.1894 / baseline 0.2267; 8 priced settled, flat ROI +34.96% (tiny sample).

**By sport (settled live):** NBA 17W-3L (85.0% vs 65.1% mean, +19.9pp, n=20) · soccer 34W-13L (72.3% vs 71.9%, +0.5pp, n=47) · NFL 1W-0L · NHL 1W-2L (33.3% vs 61.7%, −28.3pp, n=3).

**By market (settled live):** double_chance 28W-6L (82.4% vs 76.4%, +5.9pp; Brier 0.1552 vs baseline 0.2038; verdict `model_better`) · winner 19W-5L (79.2% vs 64.8%, +14.4pp; Brier 0.1849→0.1748; `insufficient_sample`) · 1x2 2W-4L (33.3% vs 61.1%, n=6) · over25 3W-2L · btts 1W-1L · 1x2_over25 0 settled (2 pending at 53.1%/47.1%).

**Historical walk-forward ECE:** soccer:1x2_over25 1.20pp [751] · nhl:winner 1.57 [541] · soccer:1x2_btts 1.87 [751] · nba:winner 2.48 [411] · soccer:double_chance 2.52 [752] · nfl:winner 2.53 [192] · soccer:1x2 2.54 [751] · soccer:btts 3.74 [752] · soccer:over25 5.47 [752] · nhl:winner_total 6.22 [540] · nba:winner_total 7.20 [404]. (Combo scopes correlated; cluster-adjust before any promotion use.)

**Factor buckets (settled, n=71 each axis):** adjustment < −2pp: 28/42 (66.7% vs 68.3%, −1.6pp) · −2..+2pp: 17/21 (+9.8pp) · > +2pp: 8/8 · model p < 60%: 3/9 (−23.6pp) · 60–70%: 17/23 (+11.5pp) · 70–80%: 30/35 (+10.0pp) · 80%+: 3/4 · home-backed 29/41 (+2.5pp) · away-backed 20/21 (+20.5pp) · no-single-team 4/9 (−18.5pp) · edge < 10pp: 10/19 (−18.3pp) · 10–20pp: 34/41 (+15.8pp) · 20pp+: 9/11.

**Combo probability facts:** soccer 1x2_over25 candidates: mean 0.293, median 0.29, max issued 0.531. US winner_total raw: mean 0.25, median 0.272, max 0.526; never issued (winner gate wins on edge). No combo prices captured anywhere.

**Case studies:** Miami 28 Dec (cal 61.7 / raw 67.7 / adj −6.0 / expected 116.6–106.6 / lost 123–129) · Buffalo 29 Dec (cal 61.4 / raw 67.1 / adj −5.7 / expected 3.3–2.7 / rest_elo 0.0 / lost 2–6) · Denver 29 Dec (cal 60.1 / raw 58.9 / adj +1.3 / expected 115.8–114.7 / form=None / back-to-back / lost 101–113). All-NBA acca 30 Dec: 17.11x at ~5.6% model probability. 27–29 Dec NBA stamps: `form=None`; from 29 Dec midday: `blend_weight 0.35`, `rest_elo ∈ {−4, 0, +4}`. US picks calibrated < 62%: 8/13 (62%). US adjustment ≤ −5pp: 3W-4L (incl. Anaheim 30 Dec: raw 67.9 / adj −6.9 / cal 60.9 / lost 2–5). Context stamps populated on 14/84 records (recent soccer).

### 10.4 US model specs (restated)

NBA: half-life 120d, K=20, margin cap 1.5 / scale 10, form 28d/14d, max blend 0.35, rest 4.0 Elo/day capped ±2d (max ±8 Elo ≈ ±1.1pp). NFL: 90d, K=20, 1.3/16, 42d/21d, 0.25, rest 0.0 (weekly by design; Thursday exception unmodelled — PR-2026-12-30-03). NHL: 150d, K=18, 1.7/5, 35d/18d, 0.30, rest 2.0/day capped ±2d (max ±4 Elo ≈ ±0.6pp). US pick gates: calibrated ≥ 60% and edge ≥ 5pp. Ticket gates (`ticket-hitrate`, current): calibrated ≥ 65%, priced, calibration-active, curve ECE ≤ 5pp, ≤ 4 legs, ≤ 4 tickets, ≤ 2 per league, combined odds ≥ 2.5x, min 2 legs; EV stamped, never gates or ranks.

---

*End of document. Implementation order: §6(i) → 6(iv) audit → §6(ii)/(iii) → §7 tests in the same PRs; §6(v)–(viii) follow the §5 phase gates.*

---

## Arena implementation review (appended 2026-12-30, not part of the original document)

Phase 0 implemented on branch `arena/0bd3aa27-321` (executive rows 1, 2, 5). VERIFY-IN-CODE resolutions against the actual repo:

1. **`_ticket_stamp`** is a module-level function in `runner.py` — `_ticket_stamp(fixture, selection, sport, now, calibration, suspended, sport_strengths=None, form_evidence=None, context=None)` — not a method. `Pick` already carries `raw_probability` and a `calibration` dict whose `adjustment_pp` is `(final - raw) * 100` (`calibration.py:799`), so the stamp reads it directly with a raw-probability fallback. Sign convention (F1) as specified: negative = haircut.
2. **`_capture_missing_price(record, fixture, now, client, mode, cache)`** updates the existing stamp dict in place (`stamp.update(...)`), so schema-v2 freeze fields are preserved automatically and never recomputed. Refusals after the freeze deadline/kickoff already exist (F3 resolved: price waiting stops in the final 120m / within one scan interval of the deadline, after which an unpriced freeze is by design).
3. **`derive_tickets(rows, shadow_log=None)`** wraps the previous implementation (`_derive_tickets_impl`); rows are ledger records with embedded stamps. Backed side is derived from selection codes (`home`/`1`/`1X` vs `away`/`2`/`X2`). Derivation is byte-identical with/without the shadow log (tested).
4. **Rest evidence sources:** `sports_model` form dicts now carry explicit `rest_days_home/rest_days_away/rest_delta_days` (also when the Elo term is zero, fixing F5 ambiguity); the runner context stamp supplies fractional rest days for all sports. Stamp prefers context, then form.
5. **F4 nuance:** two legs *can* reach 2.5x when prices are long (e.g. 1.6 x 1.6 = 2.56); at typical fair-priced ~65% legs (~1.54) two legs give ~2.37x, so three is usual. Unreachable pools already refuse.
6. **Metrics integration** is `runner._metrics()` factor sections. The pre-registered deep-haircut segment (PR-2026-12-30-01) is Phase 1 and deliberately not yet wired: the existing adjustment < -2pp bucket remains the display, and the segment can now be computed prospectively from schema-v2 stamps.
7. **Errata in the original text** (left verbatim): "re-learms" in section 1 Q3 should read "re-learns".
8. **Historical audit (H1 vs H2):** unresolved from the ledger alone — no code-version stamp exists on the Dec 27-29 NBA freezes, and the archive snapshots of those scans were not persisted. Prospectively resolved: `form_status` (`ok`/`partial_history`/`no_history`), explicit rest days, and `rest_elo`/`blend_weight` make a future `form=None` unambiguous. A CI replay of the 120-day archive (Phase 2 ablation) can still discriminate H1/H2 historically.

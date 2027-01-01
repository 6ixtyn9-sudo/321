# 321 Sports Analytics — Automatic Rule Lifecycle (Auto-Sunset / Auto-Sunrise)

> **Record note (2027-01-01):** Filed under `docs/` together with the Phase 0 audit (`phase0-audit-2027-01-01.md`). Per audit finding F-1, the Block D false-switch statistic has been adjudicated at 1,200 trials to ~8.8% ±0.8pp; the two sentences the audit specified are integrated above (sunrise non-automation note and decision D5). Other mentions of the earlier 10.4% (250-trial) draw are retained as published; see the audit for the full adjudication.

**Design document, revised after adversarial review and Phase 0 implementation. Written 2027-01-01 against `main @ 28b1199` (331 tests) plus the Phase 0 patch built in this pass (355 tests pass with it; historical derivation verified byte-identical).**

Repo access was available throughout: every number marked **[measured]** was re-verified on this HEAD from `data/automation/ledger.json`, `data/automation/reports/auto_tickets_performance.txt`, and `data/automation/reports/benchmark.json`. Every number marked **[simulated]** comes from `scripts/lifecycle_calibration.py` — now **in-repo** (500 trials, seed 20260101; Monte-Carlo error is rate-dependent: ≈±0.8pp at a 3% rate, ≈±1.1pp at 7%). Numbers marked **[assumed]** are pre-registered assumptions the first quarter will revise. Numbers marked **[render-only]** come from a 6-day ledger and decide nothing.

**Revision note (2027-01-01, post red-team).** The first draft was adversarially reviewed. Three load-bearing defects were confirmed and corrected before any constant was frozen — the implied-probability basis (§3.2), the evidence population (§3.1), and the calibration script's location (now in-repo). Smaller slips fixed: the 12-31 starved-pool multiple is 2.191× (the file's own number), not 1.505× (a pre-#66 render); G1 was mis-stated as existing behaviour (it is a candidate rule); the feasibility governor gained a quiet-week guard. **Phase 0 is now built and running render-only** — see §9.2. Full disposition in the Revision Log.

---

## 0. The one-paragraph answer

At the current data rate, *no* statistical engine — automatic or manual — can decide anything at ticket level for months (Wilson ±24.4pp at n=10 tickets **[simulated, closed-form]**). The design therefore automates exactly the two decisions that are (a) decidable on legs, not tickets, and (b) fail-closed: **tier-quality sunsets** (a rule stops issuing when its anchor or filler legs measurably underperform the book on a devigged basis) and a **feasibility governor** (a rule that issues nothing, with a pool to issue from, stands down). It renders, but does not automate, **sunrises**: the paired challenger-vs-incumbent test carries a ≥10.4% false-switch rate under the null at every practical sample size **[simulated]**, so promoting a new rule stays an owner decision with the statistics rendered next to it. On the real ledger today, the honest testable population is **4 qualified settled priced legs on the devigged basis** (2 hit-rate-era anchors, 2 standard-era fillers), with 5 legacy direct legs correctly excluded and the cover era's 18 qualified priced legs awaiting settlement **[measured]** — the engine makes no decision on this evidence, which is exactly what fail-closed means.

---

## 1. Objective definition and the decision

### 1.1 The objective

**Primary: expected paper units per day, `U = I × E[u per ticket]`**, at flat 1u stakes, over the full ledger history — never a single day. Two multiplicative factors, both mandatory:

- `I` = issuance rate (tickets/day). A rule that never issues has `U = 0` regardless of per-ticket quality. Observed failure mode: `ticket-hitrate` pools reached only ~2.1–2.3× against a 2.5× floor and issued ~0.33 tickets/day **[measured]**.
- `E[u per ticket]` = mean paper units per issued ticket. Observed failure mode: the 2026-12-30 `ticket-standard` builder emitted a −13.9% EV ticket because nothing at assembly required EV > 0 — `_best_cover_subset` (`presentation.py:702`) takes the *best-EV* subset reaching the floor, which is not the same as an EV-positive subset **[verified in code]**.

Guardrails (constraints, not objectives):

| ID | Guardrail | Status |
|---|---|---|
| G1 | Per-ticket model EV ≥ 0 at stamped prices — **a candidate rule (§5, registered), not current behaviour**: the builder can still emit EV-negative tickets when anchors take the positive-EV legs | candidate + render |
| G2 | Issuance floor: active rule issues ≥ 2 tickets per trailing 14 days, and the window contained priced picks (a quiet calendar is not starvation) | **new** (feasibility governor) |
| G3 | ≤ 4 tickets/day, ≤ 2 per league, ≤ 4 legs, flat 1u | existing caps, unchanged |
| G4 | Pooled suspension unchanged: ≥ 20 settled at ≤ −0.30u/settled, all eras, outranks the entire engine | existing, unchanged |

(The ÷1.052 real-margin haircut in earlier analysis is an analytical proxy measured from 1x2 overrounds; it appears nowhere in the code and is labelled as such wherever used.)

### 1.2 "Fillers hurt us" — operationalized, on a pinned basis

A filler is a leg at 0.55 ≤ model probability < 0.65 admitted to reach the 2.5× cover. The mechanism of harm: fillers carry the ticket's largest model-vs-book disagreements. But the *size* of a disagreement depends entirely on which probability plays against which implied — the draft's headline example was basis-inconsistent, and the review caught it. The real numbers, both ways **[measured]**:

| Leg | Raw prob | Stamped (calibrated) prob | Price | Implied | Disagreement on gating basis (raw − implied) | On stamped-EV basis (calibrated − implied) |
|---|---:|---:|---:|---:|---:|---:|
| Phoenix Suns (NBA, direct 2.140) | 0.6063 | 0.6406 | 2.140 | 0.4673 | **+13.9pp** | **+17.3pp** |
| Colchester (soccer DC, derived 2.400) | 0.5734 | 0.5547 | 2.400 | 0.4167 (margin-free) | **+15.7pp** | **+13.8pp** |

A +15pp filler cap **blocks Phoenix and keeps Colchester on the stamped basis, and the reverse on the gating basis** — the draft's "blocks Phoenix, keeps Colchester" was an artifact of mixing them. The basis is now pinned once, everywhere: **stamped probability (the one EV uses) against `implied_devig`** (margin-free implied, stamped from the captured moneyline; §6). Historical direct legs have no captured counterpart in the ledger, so their devigged implied is uncomputable — they are excluded from the test population rather than pooled with a vig bias, and the same honesty applies to the cap: historical direct legs are not re-evaluated; new legs are capped on the pinned basis from their first freeze.

Detection is leg-level and tier-attributed: `d_i = hit_i − implied_devig_i`, pooled per tier per rule era. The engine never compares rules on tickets (impossible, §3.5); it compares each rule's tiers against the book.

### 1.3 Rejected alternatives

| Objective | Why rejected (with the evidence) |
|---|---|
| Maximize hit rate | Degenerates to short prices that never reach the cover: hit-rate era issued ~0.33/day with pools maxing ~2.1–2.3× **[measured]**. The 13/16 negative-EV legs that all won carry no edge — they won where the book already agreed. |
| Maximize E[u per ticket] alone | Ignores `I`; invites `ticket-standard`-era behaviour. The 12-30 tickets went 0/2 at −2.00u **[measured]**. |
| Maximize P(ROI > 0) | A meta-goal, not a decision variable: estimating it to useful precision needs ~400+ settled tickets (§3.5). |
| Minimize drawdown / variance | A guardrail (G3/G4), not an objective — optimizing it means never issuing. |

### 1.4 The automation-scope decision (the honest answer)

- **Automated**: tier sunsets and the feasibility governor. Both are fail-closed: when they fire, the engine issues *less* or stands down — the worst case on paper is zero issuance, the system's existing "refusal is the feature" posture.
- **Not automated (owner-confirmed, statistics rendered)**: sunrises. The paired challenger-vs-incumbent test has a ~8.8% false-switch rate under the null even at n_min = 60 paired days (1,200-trial calibration; earlier documents quoted 10.4%/250-trial and 5.3%/150-trial draws of the same statistic), and the permutation gate does not reduce it (14.8% → 14.8% at n_min 30) because the null is symmetric noise, not clustering **[simulated, Block D]**. No threshold tuning fixes this at attainable n.
- **Proof that full automation buys little today**: §8 shows the engine over 2026-12-27 → 2027-01-01 would have made **zero** statistical transitions — the testable population never exceeded 4 legs — while the ledger recorded three rule versions in three days (standard 12-29, hit-rate 12-30, cover 12-31), each switch philosophy-driven. The engine's value is *stopping* rules that measurably fail and *rendering* the evidence continuously — not creativity.

---

## 2. Lifecycle state machine

```
                 register (spec-hash committed, append-only)
  ┌────────────┐                                    ┌────────────┐
  │ REGISTERED  │───────────────────────────────────▶│ CHALLENGER │  (shadow derivation only;
  └────────────┘                                    └────────────┘   never issues)
                                                        │ sunrise protocol §4 passes
                                                        │ + owner confirm (phase ≤ 2)
                                                        ▼
  ┌────────────┐  feasibility: 14d issuance < 2 WITH a live pool   ┌────────────┐
  │CONSERVATIVE│◀────────────── (tenure ≥ 3d) ─────────────────────│   ACTIVE   │
  │  FALLBACK  │                                           └────────────┘
  └────────────┘                                           │ tier test fires (§3.2, tenure ≥ 21d)
       ▲                                                  ▼
       │            14-day cooldown; sunrise protocol ┌────────────┐  second sunset within 60d
       └─────────── ◀─────────────────────────────────│ SUSPENDED  │──────────▶ ┌─────────┐
                        (or fallback)                  └────────────┘             │ RETIRED │
                                                                                   └─────────┘
  GLOBAL MODE: AUTO ⟷ MANUAL (meta-kill, §7). In MANUAL every automatic transition is advisory-only.
```

`CONSERVATIVE FALLBACK` is a pre-registered rule (candidate #4 in §5: anchors-only, floor 2.0×, no fillers), not a dynamic choice. If it is itself suspended, the engine stands down entirely until the owner acts.

### 2.1 Transition table (all guards)

| Transition | Guard (all must hold) | Cooldown / cap |
|---|---|---|
| REGISTERED → CHALLENGER | spec hash committed; ≤ 2 challengers open; ≤ 8 candidates registered per season | — |
| CHALLENGER → ACTIVE (sunrise) | §4 protocol passes **and** owner confirm ≤ 48h (silence = decline; fail-closed) and active-rule cooldown ≥ 14d since last pointer change | ≤ 2 pointer changes / rolling 30d, else meta-kill |
| ACTIVE → SUSPENDED (tier sunset) | tier test fires (§3.2: n_eff ≥ 60, (d̄ + 0.02)/SE < −1.645 on the devigged basis) **and** rule tenure ≥ 21 days | ≤ 1 statistical sunset per rule per 30d |
| ACTIVE → SUSPENDED (feasibility) | trailing-14d issuance < 2 tickets **and** tenure ≥ 3 days **and** ≥ 10 priced stamped legs existed in the window (an international break with no pool is not starvation — quiet-week guard added in revision) | ≤ 3 feasibility sunsets / rolling 30d |
| SUSPENDED → ACTIVE (re-sunrise) | sunrise protocol + owner confirm + 14-day cooldown since suspension | — |
| ACTIVE → RETIRED | second sunset (either kind) within 60 days | quarantine 30d; re-entry only under a *new* spec hash |
| any → MANUAL | meta-kill conditions (§7) | re-arm = explicit owner commit |

Hysteresis and anti-chatter: 21-day minimum tenure before a *statistical* sunset (feasibility is exempt — issuing nothing with a live pool is unambiguous, and its 14-day trailing window plus 3-day tenure plus the quiet-week guard already block single-freak-day and calendar-quiet fires); 14-day cooldown between any two pointer changes; hard cap of 2 pointer changes per rolling 30 days, the third being a meta-kill by definition. Under the null (both tiers healthy), P(any false sunset per 200-day horizon) ≈ 1 − (1 − 0.068)² ≈ 13% **[simulated]** — over a season the engine *will* occasionally suspend a healthy rule; the caps bound this to at most one switch plus a cooldown, and a false sunset costs a switch to the conservative fallback on paper, never capital.

---

## 3. Metrics and statistics

### 3.1 Evidence unit, population, and attribution — pinned

The evidence unit is the **settled, priced, *qualified* leg** — the rule's own pool, not all priced legs, and not the best-EV-selected issued subset (which biases deviations upward). Population and attribution are code-pinned in `lifecycle.tier_panel` (Phase 0, built):

- **Tier**: the frozen `anchor` stamp flag (live since the cover rule, `runner.py:539`), with legacy stamps resolved by the canonical `lifecycle.tier_of` — legacy hit-rate legs that cleared the probability gate are anchors; EV-rule legs never are. (The draft proposed a new `tier` field; the review correctly killed it as redundant and mis-tiering for NBA raw-gate legs. `_ticket_anchor` in presentation now delegates to the same canonical function, so derivation and the panel can never disagree.)
- **Implied basis**: `implied_devig`, a new additive stamp field — 1/decimal for derived (margin-free by construction) legs; direct legs normalised against every captured side of their market; `None` (excluded from the test population) when a counterpart was never captured.
- **Issued-leg statistics render alongside** the population cells, never pooled into them.

Corrected census on the real ledger **[measured, from the built panel]** — this supersedes the draft's table, which pooled all priced settled legs and bucketed tiers by probability:

| Population | n | Detail |
|---|---:|---|
| priced settled legs | 24 | 20W/4L |
| qualified priced settled | 9 | the rule pools |
| — testable on devigged basis | **4** | hit-rate era: 2 anchors, 100% hit vs 81.5% devigged implied (dev +18.5pp); standard era: 2 fillers, 50% vs 59.3% (dev −9.3pp) |
| — excluded (legacy direct, vig-in, no counterpart) | **5** | rendered, never pooled |
| cover era, qualified priced, awaiting settlement | **18** | tests cannot run until they settle — rendered explicitly |

### 3.2 The tier sunset test (the engine's only statistical trigger)

Weighted statistic with evidence decay (age in days at peek time), on the devigged basis:

```
w_i  = 0.5 ** (age_i / 90)                  # half-life 90 days
SW   = Σ w_i
n_eff = SW² / Σ w_i²                        # effective sample size
d̄    = Σ w_i · d_i / SW                     # d_i = hit_i − implied_devig_i
s²_w = Σ w_i (d_i − d̄)² / SW
SE   = sqrt(s²_w · DEFF / n_eff)           # DEFF = 1.5 (pre-registered)
FIRE SUNSET  iff  n_eff ≥ 60  and  (d̄ + 0.02) / SE < −1.645
```

Read: *we are ≥ 95% confident the tier is more than 2pp below the devigged book, on at least 60 effective legs*. −1.645 is the one-sided 95% normal quantile.

**Why the basis correction matters to the null**: for direct-priced legs, `1/decimal` includes the vig, so a perfectly calibrated tier sits *below* it by roughly half the vig (~1.5–3pp on NBA moneylines) — with a 2pp margin, pooling vig-in legs with margin-free legs would push a healthy tier's null to the sunset boundary. On the devigged basis the null is d̄ = 0 for both leg bases, which is exactly what the calibration simulates. (The draft's simulation was basis-agnostic and remains valid for the corrected test; the *production* implied definition was what had to change — and now has, in code.)

**Derivation of every constant:**

| Constant | Value | How derived |
|---|---|---|
| margin | 2pp | Null simulation, 500 trials × 200 daily peeks: false-sunset 6.8% at margin 2 vs 17.4% at margin 0 and 3.8% at margin 3 **[simulated, Block B]**. Margin 0 is disqualified outright; 3pp is the conservative alternative (owner decision D2); 5pp detects a −10pp filler tier only 64% of the time within 200 days. |
| n_min | 60 legs | Same grid: n_min 40/60/100 changes false-sunset by < 2pp at margin 2 (6.6/6.8/5.0%), but n_min 60 is where the Wilson half-width tightens to ±11.3pp — the smallest n at which a 10pp tier deviation is even measurable **[closed-form]**. |
| DEFF | 1.5 | Same-day legs share slates, conditions and book state: `1 + (m−1)ρ` with m ≈ 4–8 legs/day-pool and a pre-registered ρ ≈ 0.08–0.12. Not yet measurable (6 kickoff days); re-estimated quarterly from the ledger by day-block bootstrap once ≥ 30 day-clusters exist. A measured DEFF > 1.5 recalibrates the margin before the *next* sunset can fire — a registered event, never a silent retune. |
| half-life | 90 days | ≈ half a season: a January reading keeps 25% weight at season's end. Steady-state n_eff ≈ 238 legs at 1.4 fillers/day, ≈ 510 at 3/day **[closed-form]**. |
| peek cadence | daily | Each hourly scan recomputes; the simulation calibrates exactly this sequential peeking. |

Display statistics (never triggers): Wilson 95% interval on tier hit rate; beta(4,4) posterior on tier hit rate vs implied — prior strength 8 pseudo-legs, 12% weight at n=60. The decision test itself is prior-free; the margin does the sequential-validity work.

### 3.3 Priors (summary table)

| Quantity | Prior | Weight at n=60 | Used for |
|---|---|---|---|
| tier hit rate | beta(4,4) | 12% | display only |
| tier deviation d̄ | none (normal approx on weighted mean) | — | decision test |
| season-split tier cell | shrink to tier-global, k=20 pseudo-obs | 25% | pooling (§3.6) |

### 3.4 Sequential-testing discipline

Naive daily significance is disqualified by construction: peeking daily at p<0.05 under the null false-fires 17–21% of the time over a 200-day horizon **[simulated]**. The margin+n_min structure buys the validity, and its price is quantified above — a simulation-calibrated operating point, not an anytime-valid guarantee; that is exactly why phase 1 is supervised (§9) and the thresholds were frozen before any cover-era leg settled (still true as of this revision: the cover era's 18 qualified priced legs are all unsettled).

### 3.5 Power table — what can and cannot be decided

**Classical fixed-n power (one-sided 5%, 80%)** — the honest ceiling for a one-shot test **[closed-form]**:

| Detect tier deviating | filler n raw | × DEFF 1.5 | days @1.4/d | anchor n raw | × DEFF 1.5 | days @4/d |
|---|---:|---:|---:|---:|---:|---:|
| 5pp below implied | 618 | 927 | 662 | 464 | 696 | 174 |
| 10pp below implied | 155 | 233 | 166 | 116 | 174 | 44 |
| 15pp below implied | 69 | 104 | 74 | 52 | 78 | 20 |

Ticket-level rule-vs-rule comparison (p=0.30 vs 0.40): **279 tickets per arm raw, 419 at DEFF 1.5, ≈ 524 days per arm at 0.8 tickets/day/arm** [closed-form]. **A ticket-level comparison of two rules inside a season is statistically impossible at this issuance rate; the leg is the only decidable unit.**

**Sequential detection (the actual engine, 500 trials)** **[simulated, Block C]**:

| Degraded tier (n_min 60; simulated margin noted per row) | median detect | 75th | 90th | P(≤ 200d) |
|---|---:|---:|---:|---:|
| filler −10pp @1.4 legs/day (margin 2) | 63d | 104d | 145d | 91.0% |
| filler −10pp @3 legs/day (margin 2, current pace) | 34d | 61d | 87d | 99.8% |
| filler −15pp (margin 3 — margin 2 fires faster) | 49d | 67d | 97d | 99.4% |
| filler −5pp (margin 3) | 89d | 138d | 174d | **34.4% — undetectable; do not pretend otherwise** |
| anchor −10pp (margin 3; at margin 2: 29d) | 33d | 54d | 82d | 99.6% |
| anchor −5pp (margin 3) | 80d | 134d | 177d | 53.0% |

Wilson half-widths for calibration of expectations: ±24.4pp at n=10 tickets (the current manual checkpoint — it cannot decide anything at ticket level), ±17.0pp at n=24, ±11.3pp at n=60 legs, ±8.8pp at n=100.

### 3.6 Non-stationarity

- **Decay**: half-life 90 days in the test statistic — old evidence never fully vanishes but cannot dominate a regime change.
- **Season boundary**: evidence is *not* reset (paper system, model continuous). Tier tests split by season label; a `tier × season` cell with n < 20 shrinks to the tier-global cell with k=20 pseudo-observations (hierarchical pooling); at n ≥ 20 the cell stands alone.
- **Change-point advisory**: if the trailing-30-day anchor-tier *point estimate* (no significance requirement) is worse than −8pp, render a loud advisory banner. Advisory only.
- **Arrival-rate drift**: handled mechanically by the feasibility governor's trailing window and by re-running the calibration quarterly with *measured* arrivals.
- **Data-quality starvation**: priced fraction of stamped picks < 30% over 7 days → advisory + meta-kill condition (§7).
- **Evidence expiry**: legs older than two seasons drop out of tests entirely (priors only).

---

## 4. Shadow evaluation protocol and anti-overfitting discipline

### 4.1 Machinery (all existing)

Counterfactual derivation uses the repo's own pure-function property: `derive_tickets(rows, shadow_log=...)` (`presentation.py:559`) already derives from frozen stamps only, and the benchmark already persists replay arms (`rest_ablation`, `goalie_oracle`, `gate_calibration_replay` written to `benchmark.json` at `runner.py:1970–2039`). A `ticket-rule replay` arm derives, per day, from the *same frozen stamps*: (a) the active rule's tickets, (b) each open challenger's tickets, (c) the incumbent's tickets under the challenger's changed dimension. All settle against actual results at stamped prices. Zero issuance risk; turns 0.3–3 live tickets/day into 3–12 shadow tickets/day.

### 4.2 The biases, confronted one by one

| Bias | Mechanism | Discipline |
|---|---|---|
| Partial pools | Only 42/117 stamped picks are priced (36%) **[measured]** — unpriced legs admit no counterfactual | Comparisons restricted to priced-pool days; shadow-day coverage % rendered per arm; if challenger coverage < 60% of incumbent's, the comparison is void |
| Correlated arms | Challenger and incumbent share most legs | **Paired** day-level comparison of units (challenger − incumbent on the same days), never two-sample; day-cluster bootstrap CI |
| Multiple comparisons | 8 candidates × daily reads × 2 tiers | ≤ 8 registered candidates/season (family-wise: 8 × 6.8% ≈ 43% chance of ≥1 false sunset under a season-long null — accepted because a false sunset costs a switch, not capital, and the 30-day cap bounds churn to ≤ 2); ≤ 2 open challengers; one dimension changed at a time (coordinate ascent, never a grid sweep) |
| Post-hoc window selection | Evaluating a challenger on days chosen after seeing results | Forward-only: a challenger is scored solely on days after its spec-hash registration date; the 2026-12-27 → 2027-01-01 window is render-only evidence for every candidate, forever |
| Selection into issuance | Issued legs are the best-EV subset — their deviations run high by construction | Population stays the *qualified* pool; issued-leg stats render alongside, never pooled into the test (§3.1; enforced in code by the panel) |

### 4.3 Sunrise protocol (all must pass; owner confirms in phase ≤ 2)

1. ≥ 20 decision-eligible priced days since registration;
2. paired day-level mean units difference `d̄_pairs > +0.10u/day`;
3. day-cluster bootstrap 95% CI on `d̄_pairs` excludes 0;
4. permutation gate: observed `d̄_pairs` exceeds the 95th percentile of 500 sign-flip shuffles;
5. challenger's own tier tests clean: n_eff ≥ 40 legs per tier, no negative deviation;
6. challenger shadow issuance ≥ 0.5 tickets/day;
7. cooldowns and caps of §2 satisfied.

Calibration of what this protocol can promise **[simulated, Block D]**: the statistical core (tests 2–3) alone false-switches 10.4% of the time under the null at n_min = 60 paired days, and the permutation gate does not improve it. This is the formal statement of why sunrise is owner-confirmed: **no attainable sample size makes it safe this season.**

---

## 5. Candidate rule space (pre-registered for this cycle)

Fixed everywhere: max_legs 4, max_per_league 2, max_tickets 4, flat 1u, ECE gate 5pp, NBA winner raw gate (PR #62 evidence). Dimensions a challenger may vary:

| Dimension | Values allowed | Motivation boundary |
|---|---|---|
| anchor gate | 60 / **65** / 70 | brackets the calibrated band shrink (soccer 70% band adjusts −6.8pp, NBA 70% band −3.0pp **[measured]**) |
| filler floor | none / **55** / 60 | 55 is live; 60 tightens the risk tier (§1.2) |
| min_anchors | 2 / **3** / 4 | spine strength vs reachability |
| cover floor | 2.0 / **2.5** / 3.0 | 2.0 is reachable by 3–4 anchors alone (1.26³ ≈ 2.0); 2.5 is the philosophy "a hit pays"; 3.0 starves (observed) |
| filler disagreement cap | **none** / +15pp | blocks the largest model-vs-book fights from filler slots — **on the pinned basis** (stamped probability vs `implied_devig`; §1.2) |
| NHL gate | **calibrated** / raw | replay leans raw (61.1% n=72 vs 60.0% n=45 **[measured]**) but the written promotion path (`segments.py:175–180`) requires four-arm agreement first |

The full grid is 3×3×3×3×2×2 = 486 rules — an explosion that is exactly how systems overfit. The engine holds the incumbent plus at most two challengers, each varying one dimension (coordinate ascent). Registered queue for this cycle, in order:

| # | Candidate (change vs incumbent in bold) | Registered motivation |
|---|---|---|
| 1 | incumbent = `ticket-hitrate-cover` | live since 2026-12-31 (commit 034e9f1) |
| 2 | + **filler cap +15pp** on the pinned basis | the model+10pp cell hit 60% vs implied ~66% **[measured, render-only, n=5]**; the §1.2 table shows what the cap does once the basis is pinned — the two bases disagree on *which* leg it blocks, which is why the basis is pinned before the cap registers |
| 3 | + **floor 2.0×** | starved-pool relief: the 12-31 pool maxed **2.191×** under the 2.5× floor **[measured]**; 2.0 is anchor-reachable without fillers |
| 4 | **anchors-only, floor 2.0×, no fillers** | the conservative fallback (§2); also the "fillers hurt us" null hypothesis |
| 5 | + **anchor gate 60** | admits the 60–65% dead zone (7 of 10 priced NBA legs sat there **[measured]**) |
| 6 | + **filler floor 60** | tightens the risk tier |
| 7 | + **min_anchors 2** | more assembly freedom, weaker spine |
| 8 | **NHL raw gate** | the open gate question; four-arm agreement required |

Non-candidates, permanently: EV-gated legs (the settled EV-boundary lesson — EV ranks subsets, never gates a leg); max_legs 5 (correlation, unmeasured); stakes above 1u (the paper suspension rule governs sizing, not this engine).

---

## 6. Stamp/schema changes and the freeze-time decision algorithm

### 6.1 Additive, immutability-preserving — and minimal after review

The draft proposed a `tier` stamp field and a `lifecycle` evidence block. The review killed the `tier` field (the `anchor` flag already exists and its legacy resolution is canonical — duplication would drift) and Phase 0 deferred the `lifecycle` block (no pointer machinery exists yet to fill it). **What actually changed in code (Phase 0, built):**

- **`implied_devig`** — new additive stamp field (`runner.py`, `_ticket_stamp`), stamped at freeze *and* on late price capture (added to `_PRICE_CAPTURE_KEYS`): margin-free implied probability of the priced selection; `None` when not devigable. Evidence-only: derivation never reads it (regression-tested).
- **`lifecycle.tier_of`** — canonical anchor resolution; `presentation._ticket_anchor` delegates to it, so derivation and the panel share one definition.
- No ledger-state pointer yet (Phase 1 machinery, designed in §2 but not built — deliberately).

Future (Phase 1+, unchanged from the draft in intent): the append-only `rule_pointer` ledger block and the `decide_transitions` scan-time function with the guards of §2.1; stamps record the rule version at freeze, so a suspended rule can never retroactively change a frozen leg, and `_ticket_rule_by_version` (`runner.py:634`) keeps resolving late captures from the stamp's own rule.

### 6.2 Freeze/scan-time decision algorithm (Phase 1 pseudocode — not yet live)

```python
def decide_transitions(state, now) -> list[Event]:
    rule = state.rule_pointer.active
    events = []

    # 1. tier sunset — the statistical layer (fail-closed direction)
    for tier in ("anchor", "filler"):
        legs = settled_qualified_priced_legs(state, rule=rule, tier=tier,      # population §3.1
                                             basis="devigged", max_age_seasons=2)
        stat = tier_statistic(legs, now)                                      # §3.2, as implemented in lifecycle.py
        if stat.n_eff >= 60 and stat.z < -1.645 and tenure_days(rule, now) >= 21:
            events.append(Sunset(rule, f"{tier}_tier_below_book_2pp_devigged"))

    # 2. feasibility governor — mechanical (fail-closed direction)
    if trailing_14d_tickets(state, rule) < 2 and tenure_days(rule, now) >= 3 \
       and priced_stamps_in_window(state, rule, days=14) >= 10:               # quiet-week guard
        events.append(Sunset(rule, "issuance_starved_with_live_pool"))

    # 3. sunrise — renders a recommendation only (phase ≤ 2); owner confirms
    for cand in open_challengers(state):        # ≤ 2
        if sunrise_protocol_passes(cand, state) and cooldown_ok(state):
            events.append(SunriseRecommendation(cand))

    # 4. guards — the engine governs itself
    if statistical_sunsets_30d(state) > 2 or pointer_changes_30d(state) >= 2 \
       or sunrise_then_resunset_30d(state) or priced_fraction_7d(state) < 0.30 \
       or unhandled_exception:
        events.append(MetaKill("see §7"))       # -> MANUAL, conservative fallback

    return apply(state, events)   # ties / no decision -> rule unchanged (fail-closed)
```

---

## 7. Interaction with the pooled suspension; failure modes; the meta-kill-switch

### 7.1 Precedence (nothing here weakens the existing brakes)

Pooled suspension (`runner.py:1415`: ≥ 20 settled at ≤ −0.30u/settled, pooled across all eras) **outranks the engine**. When it fires: all rules SUSPENDED, engine → MANUAL, owner action required to re-arm. Division of labour, quantified on a −10pp filler tier with honest anchors: ticket paper-EV stays slightly positive (the anchor spine carries it), so the pooled suspension may *never* fire while the tier sunset fires at median 34–63 days — the tier test is the only detector for moderate single-tier degradation. With broken anchors too, units/settled ≈ −0.8u and the pooled suspension fires within ~20 settled tickets (~3–6 weeks), while the anchor tier test fires at median 29–33 days — overlapping, as designed.

### 7.2 Failure modes and adversarial review (each quantified)

| Attack / failure | Engine behaviour | Quantified probability or bound |
|---|---|---|
| Model quietly degrades (anchors 10pp below book) | anchor-tier sunset | median 29–33d to detect, ~100% ≤ 200d **[simulated]** |
| Book sharpens (edge evaporates uniformly) | same path via both tiers | −10pp fillers: 63d median; −15pp: 49d |
| Price capture droughts | feasibility governor + priced-fraction advisory | mechanical; 7-day window; quiet-week guard prevents calendar-quiet false fires |
| Same-league correlation cluster loss | day-clustered SE (DEFF) absorbs inference; 2/league cap bounds exposure | correlation itself unmeasured (n=41 pairs, underpowered) — registered segment, re-measure quarterly |
| **Three freak days** | **cannot fire anything**: n_min 60 ≈ 43+ days of fillers at 1.4/day | structurally 0; the governor needs 3-day tenure + a 14-day window + a live pool |
| False sunset of a healthy rule | switch to conservative fallback for ≥ 14d; re-sunrise per §4 | 6.8%/tier/200d; ≈ 13%/season both tiers; cost = paper opportunity only |
| False sunrise of a bad rule | tier tests re-sunset it in ≤ 34–63d; pooled suspension bounds the bleed at −0.30u/settled beyond 20 settled | statistical layer alone: 10.4% at n_min 60 — hence the owner gate; bounded paper cost ≈ flat 1u × 20–60 tickets |
| Engine bug / unhandled state | exception → MANUAL, pointer frozen, conservative fallback if active rule was just suspended | fail-closed by construction; derivation never reads lifecycle state |
| Churn (engine thrash) | 2 pointer changes / 30d hard cap; 3rd is a meta-kill; RETIRED after 2 sunsets / 60d | ≤ 2 switches per month, ever |

**Adversarial summary:** the worst sequence the engine can produce ends in *less issuance* (conservative fallback → stand-down), which on paper is identical to a no-pick day. The only fail-open direction is sunrise, and that is the one transition held behind the owner.

### 7.3 Meta-kill-switch (the engine as a registered monitor of itself)

Trips (any one) → `lifecycle_mode = MANUAL`, loud banner in `auto_tickets_performance.txt`, all transitions advisory, re-arm only by explicit owner commit:
1. > 2 statistical sunsets in a rolling 30 days; 2. a sunrise followed by re-sunset of the same rule within 30 days; 3. pooled suspension fires while the engine was active; 4. priced fraction of stamped picks < 30% over 7 days; 5. any unhandled exception in `decide_transitions`.

---

## 8. Retro-simulation on real history and the synthetic protocol

### 8.1 Replaying 2026-12-27 → 2027-01-01 (the required window)

Applying §6.2 day by day, using only evidence available each day (population and basis as pinned in §3.1):

| Day | Real history (owner) | Engine (retro) |
|---|---|---|
| 12-29 | `ticket-standard` active (EV gate) | same; tier tests: 0–2 testable legs → below n_min, no action. Correct. |
| 12-30 | owner switches to `ticket-hitrate` (philosophy: EV→hit-rate); 2 tickets issued from standard/legacy-stamped legs (both lost, −2.00u) | **engine makes no switch** — no statistical basis exists, and the switch was a design decision outside the engine's charter. Pointer stays on `ticket-standard`; the derivation runs under standard-era assembly from the same stamps — a *different counterfactual slate*, unclaimable as better or worse at n=2. |
| 12-31 | owner switches to `ticket-hitrate-cover` (feasibility: hit-rate pools starve, max 2.191× vs the 2.5× floor) | **engine makes no switch**: `ticket-standard`'s trailing-14d issuance = 2 ≥ 2; tenure 2d < 3d anyway. The *hit-rate* starvation the owner reacted to never materializes under the engine, because the engine never activated hit-rate. |
| 01-01 | 3 cover tickets issued (open) | pool identical; assembly under standard's EV semantics issues a different slate; both slates settle in the §4 shadow arm. **Not claimable — 5 issued tickets in history is below any decision threshold, which is the point.** |

Pooled suspension: n=2 settled < 20 → correctly not fired despite −1.00u/settled.

**Verdict, stated honestly:** over this window the engine would have made **zero statistical transitions** — the corrected testable population is 4 legs (§3.1), nowhere near n_min 60, and the cover era's 18 qualified priced legs are all unsettled. The draft's census (24 priced legs, 13 anchor-tier/11 filler-tier) overstated the population twice over: it included unqualified legs and mixed vig-in direct legs into the deviations. Under the engine the pointer sits on `ticket-standard` through 01-01; the actual −2.00u settles the same in both worlds; the counterfactual Jan-1 slate divergence is unmeasurable at n=3-open. The owner's 12-30/12-31 switches were philosophy moves the engine is explicitly not chartered to make. **Where history is too thin to say anything — flagged explicitly:** the corrected census cells above; the disagreement cells (agree±10pp n=14 hit 85.7%, model+10pp n=5 hit 60%, book+10pp n=5 hit 100%, EV<0 legs 16/16 won — a post-hoc trap); the NHL gate arms (n=45/72); the cover era (0 settled legs). Nothing in this section supports any sunrise.

The owner's live checkpoint — "at 10 issued cover-rule tickets, compare the hit rate against odds-implied rates" (`runner.py`, comment on `ticket-hitrate-cover`) — currently stands at 3 issued (open) **[measured]**, arriving in ~3–9 days. This design **converts it**: at n=10 tickets the Wilson half-width is ±24.4pp — the checkpoint cannot decide anything at ticket level. Under the design, the 10-ticket moment renders the tier panel instead (§9.2 shows the live panel): the anchor test approaches n_min around 15–20 settled cover tickets, the filler test reaches n_eff 60 around Jan-21 (at 3/day) to Feb-13 (at 1.4/day) — and those are the dates the engine's first *possible* statistical decision exists.

### 8.2 Synthetic protocol (validation before arming)

The calibration script *is* the synthetic protocol — **now in-repo at `scripts/lifecycle_calibration.py`** (seed 20260101), with the devigged basis stated in its header so the null cannot be silently re-mis-specified. Ground-truth tiers {0, −5, −10, −15pp} × arrival rates × the exact sequential statistic with decay and DEFF. Acceptance criteria, pre-registered before phase 1 arms:

| Criterion | Bar | Result |
|---|---|---|
| Null false-sunset per tier-test (200d horizon) | ≤ 8% | **6.8% — pass** |
| Detection of −10pp filler tier within 200d | ≥ 85% | **91.0% — pass** |
| Detection of −10pp anchor tier | ≥ 95% | **~100% — pass** |
| Paired sunrise false-switch (n_min 60) | as low as attainable | 10.4% — **fails any auto-sunrise bar; owner gate retained** |

Re-run quarterly with measured arrival rates and the measured DEFF; a recalibration that changes the margin is a registered event, never a silent one.

---

## 9. Rollout phases, reporting panel, test plan

### 9.1 Phases (dates are the plan; gates are the discipline)

| Phase | Window | Live | Not live |
|---|---|---|---|
| 0 — render-only | **now (built)** → 2027-01-15 | tier panel + advisories in `auto_tickets_performance.txt`; `implied_devig` stamping | pointer state (no transitions at all) |
| 1 — supervised sunset | 01-15 → 02-15 | tier sunsets + feasibility governor apply automatically; sunrises render only | sunrise (owner-only) |
| 2 — supervised sunrise | from 02-15 | sunrise protocol renders with owner confirm (48h, silence = decline) | — |
| 3 — full-auto sunset (owner-gated) | not before 2027-03 | everything fail-closed automated | **sunrise stays owner-confirmed** — armed only if two supervised sunrises both proved correct *and* measured filler arrival ≥ 2/day sustained |

Phase 1 is deliberately timed so the first live statistical decision can only occur when the filler tier actually reaches n_eff 60 (≈ Jan-21 to Feb-13) — the supervised window sees the first real event, not a hypothetical one.

### 9.2 Phase 0 — built, tested, and rendering on the live ledger

**Code** (the patch accompanying this document, `321-phase0-tier-panel.patch`, against `main @ 28b1199`; 5 files, +1048/−12):

- **New `src/factory321/automation/lifecycle.py`** — canonical `tier_of` (anchor resolution, shared with derivation), `devigged_implied` (margin-free implied with full-market arity checks: a 1x2 leg priced with a missing draw side refuses rather than two-way-normalising), the pre-registered `sunset_statistic` (§3.2, exactly as designed), `tier_panel` (population per §3.1: qualified priced settled legs, devigged basis, issued-leg stats alongside, per-rule trailing issuance with active-rule framing, pending-by-rule so untested eras render instead of vanishing), and `render_tier_panel`.
- **`runner.py`** — `implied_devig` stamped at freeze (`_ticket_stamp`) and on late capture (`_capture_missing_price`, whitelisted in `_PRICE_CAPTURE_KEYS`); `_issued_ticket_evidence` attributes each derived ticket to the rule governing its pool's *last freeze* (not the kickoff date's rule — the 12-30 pool froze across the standard→hit-rate boundary); `_metrics` carries the panel.
- **`presentation.py`** — `_ticket_anchor` delegates to the canonical `tier_of` (one definition, no drift); `_ticket_performance` renders the panel after the eligibility lines.
- **`scripts/lifecycle_calibration.py`** — in-repo, seeded, devigged basis stated in the header.

**Verification:** 355 tests pass (331 pre-existing + 24 new: tier resolution across eras, devig arity and refusal cases, statistic boundaries and null behaviour, panel populations/basis/attribution, stamping at freeze and capture, and derivation-ignores-lifecycle-fields). Historical derivation reproduces **byte-identically** with the patch present: 2026-12-30 → 2 tickets (2.848×, 8.438×), 2026-12-31 → 0, 2027-01-01 → 3 cover tickets (6.694×, 7.077×, 4.565×) **[measured]**.

**The live panel, as rendered today** (from the real ledger):

```
TIER PANEL — RULE LIFECYCLE (RENDER-ONLY, PHASE 0)
qualified priced settled legs; tier per frozen anchor flag (legacy resolved); implied = devigged
  ticket-hitrate · anchor: n=2 W2 hit 100.0% vs implied(devig) 81.5% dev +18.5pp · n_eff 2.0 · se 1.1pp · z +18.18 · no action (below n_min (60))
  ticket-standard · filler: n=2 W1 hit 50.0% vs implied(devig) 59.3% dev -9.3pp · n_eff 2.0 · se 40.4pp · z -0.18 · no action (below n_min (60))
  all rules · anchor: n=2 W2 hit 100.0% vs implied(devig) 81.5% dev +18.5pp · n_eff 2.0 · se 1.1pp · z +18.18 · no action (below n_min (60))
  all rules · filler: n=2 W1 hit 50.0% vs implied(devig) 59.3% dev -9.3pp · n_eff 2.0 · se 40.4pp · z -0.18 · no action (below n_min (60))
  basis: 4 devigged legs testable · 5 legacy direct legs excluded (vig-in, no counterpart captured)
  issued legs (on derived tickets; best-EV-selected so deviations run high — rendered alongside, never pooled into the test): filler n=2 hit 50.0% dev -9.3pp
  issuance reference · ticket-hitrate (inactive rule): 2 ticket(s) issued in trailing 14 days
  feasibility advisory · ticket-hitrate-cover (active rule): 3 ticket(s) issued in trailing 14 days
  issuance reference · ticket-legacy (inactive rule): 0 ticket(s) issued in trailing 14 days
  issuance reference · ticket-standard (inactive rule): 0 ticket(s) issued in trailing 14 days
  awaiting settlement · ticket-hitrate-cover: 18 qualified priced legs not yet settled — tests cannot run until they settle
  statistical sunset armed at n_eff >= 60 legs with margin 2pp (DEFF 1.5, half-life 90d); feasibility floor 2 tickets/14d; nothing here acts — Phase 0 renders only
```

The panel is doing exactly what Phase 0 exists to do: it shows the true testable population (4 legs), the excluded legacy bias (5 legs), the untested era (18 pending), the honest non-decisions, and the feasibility state of the active rule — and it changes nothing.

### 9.3 Remaining test plan (Phases 1–2)

- Pointer determinism (same ledger state → same pointer), boundary n_eff 59.9/60, d̄ at margin, tenure clocks, cooldowns, 30-day caps, RETIRED quarantine, meta-kill trips 1–5, MANUAL fail-closed defaults.
- The retro-simulation of §8.1 as a frozen pytest fixture (expected: zero statistical transitions; pointer divergence note) — the engine's behaviour on real history becomes a regression test, not a memory.
- Reproduce-identically suite re-run at every pointer-machinery change (stamps stay self-sufficient).

---

## 10. Owner decisions required, recommended defaults, residual risks

| # | Decision | Recommended default | Cost of the other way |
|---|---|---|---|
| D1 | Objective = units/day with G1–G4 guardrails (§1.1) | **adopt** | hit-rate-first re-runs the starvation era; EV-first re-runs 12-30 |
| D2 | Sunset operating point: margin 2pp / n_min 60 / DEFF 1.5 / half-life 90d **on the devigged basis**, calibration in-repo and rerunnable | **adopt** (6.8% false, 91% detection of −10pp fillers) | margin 3pp: 3.8% false but slower (71d median at margin-3 equivalents); margin 5pp effectively waits for the pooled suspension |
| D3 | First challenger = +15pp filler cap on the pinned basis | **register as challenger #1** | without it the biggest fights stay in the weakest slots; with it, real edge may be blocked — the shadow arm measures which |
| D4 | Cover floor this cycle | **keep 2.5×**; floor 2.0× is challenger #3, not a default | lowering now changes two variables at once (floor + fillers) and forfeits the one-dimension-at-a-time discipline |
| D5 | Sunrise automation | **owner-confirmed permanently for now** (Block D: ~8.8% false-switch is irreducible at attainable n (1,200-trial estimate)) | full-auto sunrise = a ~1-in-10 chance per switch of installing a worse rule, self-corrected only after ~34–63 days of paper bleed |
| D6 | NHL raw gate | **challenger only**, via the existing four-arm promotion path | promoting on the 61.1% vs 60.0% replay alone is an n=72 decision |
| D7 | Conservative fallback = anchors-only, 2.0×, no fillers | **adopt** | without a pre-registered fallback, a sunset must choose dynamically — exactly the creativity that causes thrash |
| D8 | Ship Phase 0 (the built patch) | **ship** | the evidence clock only starts when `implied_devig` stamping and the panel are live on main |

**Residual risks, honestly:** every threshold rests on arrival rates (1.4 fillers/day planning, 3/day current pace), DEFF 1.5, and a margin calibrated by simulation — the first quarter will revise all three, and the revision discipline (registered recalibration, never silent) is the only protection. The cover era has zero settled legs today. The 6-day ledger cannot validate anything prospectively, which is why §8 is render-only forever. Single-book, margin-proxy economics understate real-book haircuts by an unmeasured amount. Correlation remains unmeasured (n=41 pairs). Legacy direct legs (5 of them, and every pre-`implied_devig` NBA leg to come) can never join the devigged test population — that evidence is simply lost to the engine, by design rather than by fudge. And the engine cannot make design decisions — if the pool starves, its answer is the conservative fallback, not imagination; the owner remains the only source of new rules, exactly as intended.

---

## Revision Log (adversarial review disposition, 2027-01-01)

| # | Review finding | Disposition |
|---|---|---|
| 1 | Implied basis inconsistent (devigged for derived legs, vig-in for direct); the filler-cap example flipped verdicts depending on basis; the null for direct legs sits below zero by the vig, inside the 2pp margin | **Confirmed and fixed.** `implied_devig` stamped (freeze + late capture, arity-checked, fail-closed on partial markets); test population devigged-only; §1.2 rewritten with both bases shown; the reviewer's exact devigged number for Phoenix was unverifiable from the ledger (no captured counterpart — which is precisely the defect fixed), direction confirmed |
| 2 | Evidence population ambiguous (all priced vs qualified vs issued); the draft's census mixed them; proposed `tier` field redundant with the existing `anchor` stamp and would mis-tier NBA raw-gate legs | **Confirmed and fixed.** Population pinned to qualified priced settled legs; issued-leg stats rendered alongside; `tier` field dropped; canonical `tier_of` shared by derivation and panel (no drift possible); corrected census in §3.1 (the reviewer's ad-hoc recount direction was right; the code-pinned numbers are now authoritative) |
| 3 | Calibration script not in repo; constants unverifiable; MC error optimistic | **Confirmed and fixed.** `scripts/lifecycle_calibration.py` in-repo, seeded, devigged basis stated in header; MC error quoted rate-dependently |
| 4 | G1 "per-ticket EV ≥ 0" claimed as existing behaviour — it isn't (the builder can emit EV-negative tickets); ÷1.052 proxy is nowhere in code | **Confirmed and reworded** — G1 is a registered candidate; the proxy is labelled analytical wherever used |
| 5 | 12-31 pool "max achievable 1.505×" wrong — the file says 2.191× | **Confirmed and fixed** (1.505× was the pre-#66 render; both numbers real, different eras) |
| 6 | Feasibility governor's 3-day tenure too twitchy (quiet week / international break would sunset a healthy rule) | **Confirmed and guarded** — governor now requires a live pool (≥10 priced stamps in the window); render wording carries the condition |
| 7 | MC error ±0.8pp optimistic at 500 trials | **Confirmed for the 6.8% cell (±1.1pp)**; noted rate-dependently in script and document |

---

*Calibration provenance: `scripts/lifecycle_calibration.py` (in-repo), 500 trials, seed 20260101, 200-day horizons, decay 90d, DEFF 1.5, arrivals fillers ~1.4/day and anchors ~4/day (planning) with a 3/day filler sensitivity case. Phase 0 patch: `321-phase0-tier-panel.patch` against `main @ 28b1199` — 355 tests pass with it; historical derivation verified byte-identical (12-30 ×2, 12-31 ×0, 01-01 ×3). All ledger/report/benchmark figures re-verified on `main @ 28b1199` on 2027-01-01: 117 fixtures, 93 settled (70W/23L), 42 priced of 57 stamped, 5 tickets issued (2 settled lost, 3 open), pooled suspension not fired (n=2 < 20).*

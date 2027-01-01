# 321 Phase 0 Audit — Tier Panel on `main` (PR #67)

**HEAD audited:** `cb7c64e` — "Merge pull request #67 from 6ixtyn9-sudo/arena/aed2d255-321" (2027-01-01T05:59:55Z), containing commits `cd4a0aa` (from-spec rebuild) then `d8b5ed7` ("Adopt delivered Phase 0 patch implementation"). Merge presence confirmed by `git log --merges -1`.
**Environment:** Python 3.12.16 (no 3.11 interpreter available in this audit environment — one verification is limited by this and flagged in F-6); ruff 0.17.8; pytest as configured by the repo. The repo's `requires-python` floor is 3.11 (`pyproject.toml` `target-version = "py311"`).
**Reference documents:** the design document dated 2027-01-01 (`321-auto-sunset-sunrise-design-2027-01-01.md`), and the delivered patch handoff (`321-phase0-tier-panel.md`, markdown-embedded diff).

**Verdict, three lines:**
1. **The merged implementation is semantically identical to the delivered Phase 0 patch at every layer.** AST comparison of all five files against a reconstructed delivered state shows the graft added only formatting normalization, `typing`→`collections.abc` import modernization, one implicit-concatenation cleanup, and the f-string backslash fix — zero behavior change, proven structurally and behaviorally.
2. **All four verification claims PASS on independent methods**: 355/355 tests, ruff clean on the five touched files, derivation code-neutral on both the pre-merge and current ledgers, panel and calibration numbers reproduce (with one discrepancy fully adjudicated — see F-1).
3. **No code defects found. Nothing to patch.** The findings below are documentation/provenance corrections and by-design observations, not defects; the implementation is clean, and this report says so plainly rather than manufacturing severity.

---

## 1. Verified claims

| # | Claim | Verdict | Evidence (command + output excerpt) |
|---|---|---|---|
| 1 | 355 tests pass (331 existing + 24 new; 353 in CI dirs); ruff check clean on the five touched files; format not enforced | **PASS** (one wording nit, F-4) | `python -m pytest -q` → **355 passed**. Breakdown: `tests/unit` → 351, `tests/contract` → 2, `tests/integration` → 2 (CI runs `tests/unit tests/contract` = 353 — `.github/workflows/321-automation.yml:91` confirms; the PR's "353 in CI dirs" is exact). `ruff check <five files>` → **All checks passed!** CI contains no lint or format step — format is indeed not enforced, and (F-4) neither is ruff. |
| 2 | Historical derivation byte-identical with the patch present (12-30 ×2, 12-31 ×0, 01-01 ×3) | **PASS** (independent method, stronger than a stash A/B) | 4-way isolation: derivation re-run under pre-merge code (`git worktree` at `28b1199`, pristine) vs HEAD code, each against **both** ledgers. `diff old-code×new-ledger new-code×new-ledger` → **IDENTICAL**; `diff old-code×old-ledger new-code×old-ledger` → **IDENTICAL**. Counts: 12-30 ×2 (2.848419, 8.438215), 12-31 ×0, 01-01 ×3 (6.694118, 7.077494, 5.114759). The 01-01 ticket *set* drifted vs the pre-merge ledger snapshot for a data reason unrelated to the patch — mechanism fully traced in F-2. |
| 3 | Live panel renders documented cells/basis/pending; Dec-30 pool attributed to `ticket-hitrate` via governing rule on last freeze date | **PASS** | Rendered from `runner._metrics` on the cb7c64e ledger: cells exactly as documented (hit-rate anchor n=2 W2 +18.5pp; standard filler n=2 W1 −9.3pp); basis line 4 testable / 9 excluded / 15 pending — **matching the PR body's numbers** (the design document's embedded render showed 5 excluded / 18 pending because it was produced on the pre-merge ledger; drift arithmetic closes exactly: 4 direct legs settled, +1 new frozen direct leg, see F-3). `issued tickets: [('2026-12-30', 'ticket-hitrate', …), …]` — Dec-30 attribution confirmed. |
| 4 | Calibration script runs to completion, default trials, seeded deterministically; Block B/C/D numbers; adjudicate the D discrepancy | **PASS** | Default run (300 trials, seed 20260101) completes in ~33 s; double run → byte-identical output (`diff` clean). 500-trial run reproduces every design-document number exactly: Block B margin 2pp/n60 = **6.8%**; Block C filler −10pp@margin2 = **63d median / 91.0%**, @3/day = 34d/99.8%, anchor −10pp@margin2 = 29d/100%; Block D n_min=60 = **10.4%**. Default (300) run: Block B 7.0%, Block D n_min=60 = **5.3%** (the PR's number). Adjudication at 1,200 trials (F-1): **8.83% ± 0.8pp**. |

---

## 2. Findings (severity-ranked)

No blockers. No majors. No code defects of any severity. The items below are documentation/provenance corrections and observations, each with its reproduction.

### F-1 — MINOR (documentation/provenance): three published values of the same Block D statistic, none with its trial count stated

**Where:** the design document dated 2027-01-01 (§4.3, §10 D5: "10.4% false-switch") and PR #67's body ("Block D paired false-switch at n60 = 5.3% in this rerun").
**Mechanism:** the script's Block D runs at `max(trials // 2, 100)` trials — 150 at the default 300, 250 at the 500-trial configuration. Same seed, but Blocks B and C consume different amounts of randomness before D starts, so the two configurations are independent Monte-Carlo draws of the same statistic. Neither document states the trial count behind its number (the script does print it in the Block D header — disclosed, but easy to miss).
**Reproduction:** `python3 scripts/lifecycle_calibration.py --trials 300 --seed 20260101` → `n_min= 60 days: raw 5.3%`; `--trials 500 --seed 20260101` → `n_min= 60 days: raw 10.4%`; my adjudication run (same statistic, 1,200 trials, seed 777) → **`n_min=60: raw false-switch 8.83%`** (MC error ±0.8pp; n_min=30 → 12.67%).
**Observed vs expected:** 10.4% (250 trials) is ~1.2σ above the best estimate; 5.3% (150 trials) is ~2.2σ below it. Both are honest draws; the best current estimate of the paired false-switch rate at n_min=60 is **8.8%**.
**Does the owner-gated-sunrise conclusion survive?** Under all three values — 5.3%, 8.8%, 10.4% — yes, unchanged: every value is far above any acceptable auto-promotion false-switch rate, and at n_min=30 it is ~12.7%. The gate stays.
**Fix:** no repo file carries these numbers (the design document is a delivered artifact, not in the repo), so no unified diff applies. Corrected sentences, verbatim, for the owner's copy of the design document:
> "the paired challenger-vs-incumbent test has a ~8.8% false-switch rate under the null even at n_min = 60 paired days (1,200-trial calibration; earlier documents quoted 10.4%/250-trial and 5.3%/150-trial draws of the same statistic)"
and in D5:
> "Block D: ~8.8% false-switch is irreducible at attainable n (1,200-trial estimate)".

### F-2 — MINOR (observation, no defect): the open 01-01 ticket set re-derives until kickoff, and it did — 41 minutes before the merge

**Where:** ledger data between `28b1199` and `cb7c64e`; affects any future comparison of the 01-01 render against the ledger.
**Mechanism:** the third Jan-1 ticket changed from 4.565× (Norwich/Swansea/Western Sydney + Crewe) to 5.115× (Norwich/Western Sydney/**Al Nassr** + Crewe) because fixture `espn:21231:401900840` (Al Nassr vs Al Hilal, kickoff 2027-01-01 18:30 SAST) **froze at 05:18:14Z — 41 minutes before the merge** — stamped `ticket-hitrate-cover`, priced @1.3545, anchor=True, and the best-EV subset search legitimately swapped the weakest anchor (Swansea, EV −2.77%) for it (EV −1.43%).
**Reproduction:** derivation dump on the pre-merge ledger vs current ledger (same code): old third ticket `fixture_ids [401879659, 401879657, 401892108, 401880674]` → new `[401879659, 401892108, 401900840, 401880674]`; the new fixture's `issued_at: 2027-01-01T05:18:14Z`.
**Observed vs expected:** this is **pre-existing derivation semantics** (stamps-governed re-derivation each scan; the A/B in claim 2 proves the patch is code-neutral — pre-merge code on the current ledger produces the identical new ticket). Recorded here so nobody later "discovers" the 4.565→5.115 drift and misattributes it to Phase 0. No fix.

### F-3 — MINOR (observation, by design): the first cover-era settled legs are invisible to the tier tests

**Where:** `lifecycle.tier_panel` population rules; current ledger.
**Mechanism:** between the pre-merge render and the audited HEAD, four cover-era direct-priced legs settled — Cincinnati Bengals, New Orleans Pelicans, Oklahoma City Thunder, Phoenix Suns (all won). All four froze pre-merge, carry no `implied_devig` and no captured counterpart, so they land in the excluded bucket, not the test population. The pending arithmetic closes exactly: 18 − 4 settled + 1 new frozen = 15 pending; 5 + 4 = 9 excluded.
**Reproduction:** the excluded-settled inventory printed from the ledger (10 rows: 2 hit-rate-era NBA, 4 cover-era NBA/NFL, 3 legacy, 1 legacy NHL); panel basis line `4 devigged legs testable · 9 legacy direct legs excluded`.
**Observed vs expected:** fail-closed by design — the correct behavior is exclusion, not a vig-biased number. The consequence for the evidence clock deserves stating plainly: **cover-era testable evidence begins when the 10 pending derived (margin-free) soccer legs settle; direct legs only become testable from post-merge freezes onward** (`implied_devig` stamping is live from merge). The four settled cover-era legs' evidence is lost to the tests, permanently, by design. No fix.

### F-4 — NIT (PR-description accuracy): "the repo enforces `ruff check` only" — CI enforces nothing but pytest

**Where:** PR #67 body, "Graft fixes" section.
**Mechanism:** `.github/workflows/321-automation.yml` runs `python -m pytest -q tests/unit tests/contract` (line 91) and nothing else — no ruff, no mypy, no format step. Ruff is a dev dependency and a convention, not an enforcement.
**Reproduction:** `grep -n "run:" .github/workflows/321-automation.yml` → the only test/lint invocation is the pytest line.
**Fix:** wording only — "the repo's CI runs pytest only; ruff is a dev-local convention" would be exact. No diff needed for a PR body.

### F-5 — NIT (PR-description accuracy): "two graft fixes" understates the textual delta — harmlessly

**Where:** PR #67 body.
**Mechanism:** the merged files differ from the delivered text by formatting normalization (multi-line reflows in `lifecycle.py`, `test_lifecycle.py`, the script), `from typing import Iterable` → `from collections.abc import Iterable`, and one implicit-string-concatenation cleanup in the script, in addition to the two stated fixes. **Semantics: AST-identical at every layer** (verified; the only AST-level changes anywhere are the import module and the script's label constant), so this is precision, not a concern. The PR's claim "No `ruff format` pass … formatting the touched legacy files would have rewrote unrelated lines" is accurate for the legacy files — `presentation.py` is byte-identical to the delivery and `runner.py` differs only by import position. No fix.

### F-6 — recorded delivery defect (mine), fixed correctly by the graft, with one flagged limitation

**Where:** the delivered calibration script (`321-phase0-tier-panel.md`), line `print(f"{'margin\\n_min':>14s} " …)`.
**Mechanism:** a backslash inside an f-string *expression* is a SyntaxError under the pre-3.12 grammar; the repo's floor is 3.11. The graft's fix (`margin_min`) is correct and minimal.
**Verification:** the merged script contains no backslash inside any f-string expression (regex over all lines: none; the two remaining f-string backslashes are `\n` in literal text — always legal). The merged script parses and runs to completion on 3.12.16. **Limitation, flagged:** no 3.11 interpreter exists in this audit environment (3.12.16/3.13 only), and `ast.parse(..., feature_version=(3, 11))` does not emulate pre-3.12 f-string tokenization (it accepted the delivered script, proving the flag can't arbitrate this). The 3.11 claim is therefore verified by grammar analysis, not execution. If the owner wants execution proof, one CI run on a 3.11 matrix or a local 3.11 venv invocation of `scripts/lifecycle_calibration.py --trials 20` settles it in seconds.

---

## 3. Audit areas cleared — explicit no-issue statements

- **`tier_of` across every stamp shape in the wild: no issue.** Cover flag present (flag wins — frozen at freeze, correct), absent + legacy hit-rate qualified (anchor — matches the pre-merge `_ticket_anchor` resolution), absent + EV-rule (never anchor), non-qualified, empty/None stamps. The flag-vs-legacy disagreement case resolves to the flag by design and test. Most importantly, `presentation._ticket_anchor` delegates to the same function, so panel and derivation **cannot** disagree — and the derivation A/B of claim 2 is the behavioral proof that the delegation changed nothing.
- **`devigged_implied` arity and refusal paths: no issue.** 1x2 missing draw → refuse (regression-tested); winner requires both sides; 1x2 requires all three; book sum ≤ 1.0 → refuse; no counterpart → refuse; derived legs use 1/decimal without touching the moneyline (correct — margin-free by construction); non-numeric/bool/≤1.0 decimals guarded. Theoretical edge examined and dismissed: a winner leg with a stray captured draw side would normalize over all captured sides — conservative for false-sunsets, and unreachable in practice (winner fixtures parse to home/away only). `implied_devig` can never contradict 1/decimal on derived legs: that is exactly what it stamps.
- **Freeze stamping vs late capture: no issue.** Both paths call the same function on the same odds-snapshot shape; `_PRICE_CAPTURE_KEYS` still guards capture fail-closed (`set(updates) <= keys` unchanged, now including `implied_devig`); capture on a stamp that pre-dates the field adds it additively, exactly per the stamp policy; regression-tested both paths.
- **`_issued_ticket_evidence` vs `_ticket_aggregate`: no issue, no divergence.** Derivation filters pools to qualified+priced legs internally (caps and `min_anchors` are read from pool legs only), so the priced-only pre-grouping in the evidence helper and the unfiltered grouping in the aggregate converge to identical pools. Empirically: both count 5 issued tickets on the live ledger. Missing/malformed `issued_at` falls back to the kickoff day; ties in max freeze date are harmless; a zero-priced pool produces no day in either path. Cost: `_metrics` (including the panel and the evidence pass) measures **44 ms/call at 118 fixtures** — the double derivation is trivial at hourly cadence, including the extra `_metrics` call behind `_ticket_suspended`.
- **`_metrics`/panel robustness: no issue.** Empty ledger → fail-closed panel (tested); metrics dicts without a `tier_panel` key render nothing (`metrics.get`, `render_tier_panel(None) → []`); stamps missing `rule`/`decimal` are filtered or bucketed `unknown`; `_ticket_performance` has exactly one caller.
- **Render-only guarantee: proven.** Consumer map is complete: `implied_devig` is written only by the stamp paths and read only by the panel; `tier_panel`/`render_tier_panel`/`sunset_statistic` have no consumers outside metrics/render; nothing in qualification, suspension, pricing or derivation reads any lifecycle symbol (grep over `src/`); the panel path writes nothing — the only file it affects is `auto_tickets_performance.txt` through the existing writer. The one deliberate non-render-only element is the `implied_devig` **stamp** itself (additive, evidence-only, declared in the design document §6.1) — that is the evidence clock starting, not a side effect.
- **Sunset statistic vs the design document §3.2, line by line: identical.** `w = 0.5^(age/90)`; `n_eff = (Σw)²/Σw²`; `d̄ = Σwd/Σw`; `s²_w = Σw(d−d̄)²/Σw`; `SE = √(s²_w·1.5/n_eff)`; fire iff `n_eff ≥ 60 ∧ (d̄+0.02)/SE < −1.645`. Degenerate variance (se ≤ 0, including n=1 and identical deviations) and n=0 return non-firing states. Clock skew: negative ages are clamped to 0 at the production caller (`max(age, 0)`); naive datetimes are treated as UTC. All fail-closed.
- **Calibration script fidelity: no issue.** The simulated statistic matches `lifecycle.sunset_statistic` term for term (same decay, DEFF, n_min gate, margin, z-critical, daily peek cadence). The variance is computed in its algebraic form (`E[d²]−E[d]²`) rather than the centered sum — mathematically identical, guarded fail-closed the same way (`var ≤ 0` skips). Seeded determinism verified by double run (byte-identical); runtime measured (default ≈ 33 s, 500-trial ≈ 57 s); no further version-specific syntax remains (tokenizer check: no backslash inside any f-string expression). The arrival/implied distributions are planning assumptions, disclosed in the script header — not a quiet difference.

---

## 4. PR #67 description accuracy notes

| PR statement | Audit result |
|---|---|
| "355 tests pass locally (331 existing + 24 new); 353 in CI dirs; Ruff check clean" | Accurate (355 = 351 unit + 2 contract + 2 integration; 353 = the two CI dirs; ruff clean confirmed). See F-4 for the "enforces" phrasing. |
| "Derivation byte-identical before/after (dump diff over live ledger): 12-30 ×2, 12-31 ×0, 01-01 ×3, identical JSON" | Accurate as stated (code-vs-code on the same ledger — reproduced here with a stronger 4-way isolation). Not to be confused with the 01-01 ticket *set* being frozen: it re-derives until kickoff and changed once more 41 minutes before the merge for data reasons (F-2). |
| "Live panel … 4 devigged legs testable, 9 legacy direct excluded, 15 cover legs awaiting settlement, Dec-30 pool attributed to `ticket-hitrate`, cover feasibility advisory armed at 3 tickets/14d" | Every number reproduced exactly on the audited HEAD. |
| "Block B margin 2pp/n60 false-sunset 7.0% (design doc: 6.8%)"; "Block C detection medians match"; "Block D … 5.3% in this rerun (design doc cites 10.4% under its configuration)" | All reproduced; the D pair adjudicated to ~8.8% at 1,200 trials (F-1) — both quoted values are honest draws of the same statistic, and the PR correctly flagged the configuration dependence. |
| "two graft fixes were needed" | True in substance; the textual delta was larger and AST-identical (F-5). |
| "implied_devig stamping is live from merge" | Verified: the post-merge Al Nassr freeze is the first... no — that leg froze at 05:18Z, pre-merge; it carries no `implied_devig`, consistent with stamping starting at merge. No post-merge freeze exists yet in the audited ledger, so the first `implied_devig`-bearing stamp is still pending its first occurrence — nothing to contradict the claim. |

---

## 5. Verification log (all commands run for this audit)

- `git fetch origin && git checkout -f cb7c64e` — merge confirmed (`git log --merges -1`).
- AST comparison, delivered-vs-merged, all five files: `presentation.py` byte-identical; `lifecycle.py`, `runner.py`, `test_lifecycle.py`, calibration script — differences isolated to import modernization, one label constant, one string-literal merge, formatting (AST dumps diffed; derivation A/B closes the loop behaviorally).
- `python -m pytest -q` → 355 passed; `tests/unit` 351; `tests/contract` 2; `tests/integration` 2.
- `ruff check` on the five touched files → clean (repo CI runs pytest only).
- 4-way derivation isolation (worktrees at `28b1199` pristine and patched; current and pre-merge ledgers) → code-neutral on both ledgers; drift isolated to the Al Nassr freeze (F-2).
- Panel render via `runner._metrics` on the cb7c64e ledger → documented cells; basis 4/9/15; Dec-30 → `ticket-hitrate`; arithmetic closed against the ledger by hand.
- Calibration: default ×2 (determinism, byte-identical; ~33 s), 500-trial (reproduces every design-document number), 1,200-trial Block D adjudication (8.83% at n_min=60, 12.67% at n_min=30).
- Consumer greps for the render-only guarantee; `_metrics` timing (44 ms); tokenizer check for f-string backslashes.

**Bottom line:** the merge is exactly what it claims to be — the delivered Phase 0 implementation, grafted cleanly onto `main`, with every load-bearing claim independently reproduced. The three documentation corrections (F-1's corrected sentences, F-4's wording, and the record of F-2/F-3 so future readers don't misattribute data drift or by-design exclusions) are everything this audit has to hand back. No code changes are proposed, because none are needed.

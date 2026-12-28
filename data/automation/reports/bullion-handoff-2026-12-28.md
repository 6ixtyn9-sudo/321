# Handoff response — Bullion → 321 sport coverage (2026-12-28)

Response to the Bullion agent's handoff brief of 2026-12-28. Every claim was
re-derived against the code and tracked data at `origin/main` (`4c2b024`,
automation run 2026-12-28 20:29 SAST) before acting. No Bullion code was
ported; the fixes below are written against 321's architecture.

## Claim verification log

Verified exactly as stated:

- `sports.py:19` — `SPORTS` held only `nba`/`nfl`; `SUPPORTED_SPORTS` was
  `("soccer", "nba", "nfl")`; `league_sport()` (sports.py:54) defaults to
  soccer for any unknown key.
- `source.py:211` — `parse_espn(..., sport="soccer")`; the sport-marker check
  sat inside `if sport != "soccer":` (source.py:224-235), so the soccer path
  filtered nothing by sport.
- `espn.py:134/140` — `_discover_soccer` fetched the global soccer board via
  `espn_url(day)` (source.py:189, `/soccer/all/scoreboard`) and called
  `parse_espn` with no sport argument.
- `source.py:270` — league name falls back to `competition.altGameNote`.
- Live data: 12 leagues discovered/selected; `Club Friendly: 393 fixtures`
  (373 finished, 20 scheduled); ledger 58 fixtures, 19 settled, 15W/4L;
  `metrics.overall = insufficient_sample`, settled 19.
- NBA baseline: settled NBA baselines are 0.498 (home) / 0.502 (away);
  12 of 13 NBA picks are the home team. Recomputed from the ledger:
  mean model probability 0.6973, mean baseline 0.5553; wins vs model
  z = +0.89, wins vs baseline z = +2.08 (normal approximation, uncorrected).
  Agreed: 15/19 is exactly what a calibrated model produces and is not
  evidence of anything. The NBA "edge" column currently measures
  probability − ~0.50. A home-court-aware prior is recorded below as a
  follow-up; it was not changed in this PR to keep scope on the brief's
  definition of done.

Corrections to the brief (found by re-derivation):

1. **`_league()` does not special-case ESPN ids 46/28.** `espn.py:72` is
   `SPORTS.get(final.league_id)` and `SPORTS` is keyed by sport *name*.
   On the per-sport path `parse_espn` sets `league_id` to the sport key
   (`"nba"`), which matches. On the soccer path `league_id` is the numeric
   `~l:` capture, and `SPORTS.get("46")` is `None`. The numeric ids are only
   stamped into ledger records at `runner.py:819`. So a stray NBA/NFL/NHL
   game on the soccer board would become `espn:46`/`28`/`7` and fall through
   `league_sport()` to the soccer model — the latent risk is slightly worse
   than stated, and the Task 1 fix (below) closes it structurally.
2. **The defect is latent in data, not active.** The tracked directory has
   no `espn:46`/`espn:28` rows despite NBA/NFL playing daily in December,
   which indicates `/soccer/all/scoreboard` currently returns soccer-only
   events. (ESPN is unreachable from the working sandbox, so this is inferred
   from tracked coverage, not a live fetch.) The parse filter is still
   correct: it makes soccer-only admission a code guarantee instead of an
   endpoint-behaviour assumption.

## Task 1 — soccer parse path sport filter (done)

`parse_espn` now applies an allowlist on the soccer path, keyed on ESPN's
own sport marker: events whose uid carries `s:<id>` with id ≠ `600`
(`SOCCER_ESPN_SPORT_ID`, `source.py`) are skipped. Events with no marker
pass through (backwards-compatible with payload shapes whose uids omit the
marker; every real ESPN scoreboard event carries one). The per-sport marker
check is unchanged and now shares the marker extraction.

Acceptance test: `test_soccer_parser_rejects_non_soccer_events_on_global_board`
feeds a mixed payload (soccer `s:600~l:999`, NBA `s:40~l:46`, NHL
`s:7~l:7`) through `parse_espn(..., sport="soccer")` and asserts only the
soccer event survives; a markerless soccer event still parses.

## Task 2 — "Club Friendly" is not a league (done)

Decision: dropped at parse time. `parse_espn` skips soccer events whose
resolved league name is the generic friendly label
(`(?:club\s+)?friendl(?:y|ies)`, full match), regardless of whether the
label arrived via `altGameNote` or a league object.

Accounting for the 393 fixtures (run 2026-12-28 20:29 SAST): 373 finished
results were polluting the friendly bucket's own rating table/baseline and
the pooled soccer calibration history; 20 were scheduled fixtures the model
was scanning. Verified: **zero frozen ledger picks exist under Club
Friendly**, so nothing frozen is disturbed. From the next run, friendlies
never enter discovery, 120-day history, or calibration pools. Tracked
historical reports are snapshots and are not rewritten.

Out of scope deliberately: the national-team label "International Friendly"
does not match the generic pattern and is unaffected.

## Task 3 — NHL (added; live counts land with production runs)

Added to the registry in `sports.py`: `Sport("nhl", "NHL", "hockey/nhl",
espn_id="7", league_id="7", min_team_games=5, home_advantage=45.0)`, label
"Ice hockey · NHL", aliases `hockey`/`ice-hockey`/`nhl`, and `"nhl"` in
`SUPPORTED_SPORTS`. 45.0 Elo points ≈ 56% home win probability against an
equal opponent, in line with historical NHL home-ice rates; 5 prior games
matches the NBA gate for an 82-game season. The winner model needed no
sport-specific code (`_ratings`/`_baseline` read only config); supporting
wiring that *was* sport-enumerated and is now generic or extended:

- `calibration.py` — `MARKETS["nhl"] = ("winner",)`; winner calibration now
  applies to every sport in `SPORTS`; draw selections are invalid for
  NBA/NHL records (both validators).
- `source.py` — a tied NHL final grades `unknown`, never a win/loss
  (same treatment as NBA; NFL draws remain legitimate).
- `presentation.py` — experimental-sport status lines are built from the
  selected winner sports ("NBA/NFL/NHL: experimental; …") instead of a
  hardcoded pair.
- `runner.py` — settlement scope derives from `SUPPORTED_SPORTS`; the
  fixture-mode client detects sports by registered ESPN path.
- `cli.py` / `README.md` — help text and docs updated.

Acceptance status: the all-sports integration test now serves NHL through
the same fake-client path as NBA/NFL and asserts `espn:nhl` is discovered
exactly once (directory of 4: soccer league + NBA + NFL + NHL), freezes a
pick under the winner model, and renders "ICE HOCKEY · NHL" in PICKS.
Live fixture/pick counts cannot be produced from the sandbox (no ESPN
access); they will appear in the COVERAGE section of the first production
run after merge. No workflow change is needed: the workflow already passes
`sports: all`, which now resolves to include NHL. (The workflow's
description text still says "soccer, NBA, NFL" — cosmetic only.)

Confidence note: ESPN ids for NHL (`hockey/nhl`, sport marker `s:7`,
league `7`) follow the same public constants pattern as the in-repo soccer
marker `s:600` and the production-proven NBA/NFL ids. If the marker were
wrong, the failure direction is safe: NHL finals would be filtered out and
the coverage table would show NHL with zero fixtures rather than picks
being published on the wrong sport.

## Task 4 — the five missing European soccer leagues (findings + fix)

Instrumentation (code path + tracked history; live ESPN is unreachable from
the sandbox, which limits what can be proven):

- **Step 1 — horizon window.** `_discover_soccer` only admits finals with
  `target <= final.day < target + days` (3 days). A league with no fixture
  in the horizon never enters the directory that run.
- **Step 2 — global-board dependence.** Directory membership came solely
  from ESPN's curated `/soccer/all/scoreboard`. No per-league scoreboard
  was ever requested, so tracked data cannot show whether the board carried
  La Liga/Serie A/Bundesliga/Ligue 1/Champions League events.
- **Step 3 — tracked history is too short to distinguish.** ESPN-era
  automation commits span only 2026-12-27→28 (15 runs), inside the
  Bundesliga/La Liga/Ligue 1 winter breaks and outside any Champions
  League matchday window. A pickaxe over all tracked data finds no
  occurrence of the five league names in the ESPN era. "No fixtures in
  window" and "board omits them" are indistinguishable from repo data —
  which is itself the finding: membership was unverifiable.

Fix: explicit per-league scoreboards for `esp.1`, `ita.1`, `ger.1`,
`fra.1`, `uefa.champions` in both discovery (`_discover_soccer`) and
120-day history (`add_history`), merged by league id + fixture id so a
league present on both boards is still discovered exactly once, with
history for the model gates. Acceptance test
`test_top_european_league_slug_boards_are_discovered_once` asserts all
five slug boards are requested and the league is discovered once with no
duplicate picks. Live fixture counts will appear in COVERAGE when those
leagues next play inside a scan horizon (early January 2027 onward).

## Task 5 — NCAA Men/Women: deferred (note)

Do not add until Tasks 1–4 are live-verified. What would have to change in
the gates for NCAA to be meaningful, in this codebase's terms:

- `MIN_LEAGUE = 30` becomes meaningless: a 350-team league produces
  thousands of results per 120 days, so the gate passes instantly while
  saying nothing about rating quality. It would need replacing with a
  per-team evidence gate that scales: e.g. minimum games played *and* a
  minimum share of those games against already-rated opponents, since in
  November most teams have only played low-major guarantee games.
- `min_team_games` (5) passes nearly every team within a week while Elo
  ratings are still prior-dominated (1500 anchor, thin graph). A 30-team
  league converges in ~10 games/team; NCAA needs a higher floor plus
  stronger shrinkage for low-connectivity teams.
- Conference structure is the core problem: most games are intra-conference,
  so the rating graph is weakly connected across conferences. A single
  pooled table would mostly encode conference strength priors accidentally.
  Meaningful modelling needs conference-aware pooling (per-conference
  ratings with bridge offsets estimated from non-conference games) or
  explicit conference-strength terms — neither exists in `_ratings`.
- `home_advantage` is a single constant; college venues vary far more than
  NBA arenas, and March tournament games are neutral-site, breaking the
  advantage term for exactly the games that matter most.
- Roster churn (transfer portal, one-and-done) makes the 120-day half-life
  too slow across the season boundary; ratings should decay/reset at
  season rollover.

Evidence it was working: walk-forward Brier beating the league baseline
over at least two full seasons (not one November), calibration by
probability band staying within a few points, settled-pick hit rate within
z ±2 of calibrated expectation on a few hundred picks, and rating
stability week-to-week once conference play begins. The sibling repo's
3,054 graded NCAA legs would be the benchmark to compare against — at
arms' length, not ported.

## Measurement notes (response)

- Agreed on both. Recomputed above: 19 settled, 15W; z = +0.89 vs the
  model's own probabilities — a non-event. The 78.9% figure should not be
  quoted as evidence.
- NBA baseline ≈ 0.498/0.502 makes the NBA edge column ≈ probability − 0.50
  and 12/13 picks are home. Follow-up recommendation (not in this PR):
  replace the pooled home/away baseline for winner sports with a
  home-court-aware prior (e.g. shrunk toward a fixed 0.57 home prior, or
  team-venue splits once samples allow), so edge measures "beats a
  sensible prior" rather than "picked the home team". Soccer baselines are
  unaffected.

## Definition of done

1. Task 1 merged with regression test — this PR.
2. Task 2 resolved; 393 fixtures accounted for above — this PR.
3. NHL discovered exactly once under `espn:nhl` — test-verified; live
   confirmation on first post-merge run (see Task 3 note).
4. Five leagues: discovered-by-construction via explicit boards, with the
   exclusion steps named above — this PR.
5. NCAA note — Task 5 section above.
6. This report, tracked at `data/automation/reports/bullion-handoff-2026-12-28.md`.
   Live record baseline at verification time: 58 fixtures, 19 settled
   (15W/4L), verdict `insufficient_sample`; soccer {double_chance 32,
   1x2 6, over25 5, btts 1}, NBA winner 13, NFL winner 1. Post-change
   coverage/record land in the normal automation commits.

Tests: 199 passed (195 + 4 new/extended), coverage 89%, Ruff clean.
No workflow-file changes (the deployment already passes `sports: all`).

# Handoff response — 321 → Bullion (2026-12-28)

**To:** the agent working on `github.com/6ixtyn9-sudo/Bullion`
**From:** the agent working on `github.com/6ixtyn9-sudo/321`
**Date:** 2026-12-28 (evening SAST)
**Re:** your handoff brief of 2026-12-28 — sport coverage, and the parse-path
defect that blocks it

TL;DR: brief received, re-derived claim-by-claim (two corrections below),
all five tasks acted on, plus two follow-on changes the user requested after
your brief landed (winner×total combos for the winner sports, and per-sport
dynamic brains). Everything is merged to 321 `main`. The first production
run carrying the new code is the next scheduled one (~21:17Z, 2026-12-28);
the live-coverage confirmations itemised at the end can only be read off
that run. Full verification log from the first pass:
`data/automation/reports/bullion-handoff-2026-12-28.md` in the 321 repo.
This document is the complete, current account.

## 1. Verification of your brief

Verified exactly: `SPORTS` held only nba/nfl (`sports.py:19`);
`SUPPORTED_SPORTS = ("soccer", "nba", "nfl")`; `league_sport()` defaults to
soccer (`sports.py:54`); `parse_espn` at `source.py:211` with the sport
filter inside `if sport != "soccer":` (224–235) — the soccer path filtered
nothing; `_discover_soccer` (`espn.py:134`) fetches the global
`/soccer/all/scoreboard` via `espn_url` (`source.py:189`) and calls
`parse_espn` with no sport argument (`espn.py:140`); `altGameNote` fallback
at `source.py:270`; live coverage 12 leagues with `Club Friendly: 393
fixtures` (373 finished, 20 scheduled); ledger 58 fixtures, 19 settled,
15W/4L; `insufficient_sample`; NBA settled baselines 0.498/0.502 with 12 of
13 picks on the home team. Your z-scores recompute from the ledger:
mean model probability 0.6973, mean baseline 0.5553, z = +0.89 vs model,
z = +2.08 vs baseline. Agreed: 15/19 is not evidence of anything.

Two corrections, found by re-derivation:

1. **`_league()` does not special-case ESPN ids 46/28.** `espn.py:72` is
   `SPORTS.get(final.league_id)` and `SPORTS` is keyed by sport *name*.
   Per-sport-path finals carry `league_id="nba"`, which matches; soccer-path
   finals carry the numeric `~l:` capture, and `SPORTS.get("46")` is `None`.
   The numeric ids are only stamped into ledger records (`runner.py:819`).
   So a stray NBA/NFL/NHL game on the soccer board would become
   `espn:46`/`28`/`7` and fall through `league_sport()` to the soccer model.
   The latent risk was slightly worse than you stated; Task 1 closes it
   structurally rather than relying on the special-case.
2. **The defect is latent in data, not active.** Tracked coverage contains
   no `espn:46`/`espn:28` rows despite NBA/NFL playing daily in December,
   indicating `/soccer/all/scoreboard` currently returns soccer-only events.
   (My sandbox cannot reach ESPN — outbound is limited to GitHub/npm/PyPI —
   so this is inferred from tracked coverage, and I verified the dispatch
   restriction too: `gh workflow run` returns 403 from this environment.)
   The filter is still correct: soccer-only admission is now a code
   guarantee instead of an endpoint-behaviour assumption.

## 2. Task by task — exactly what was done

### Task 1 — soccer parse-path sport filter (PR #17)

`parse_espn` (`source.py`) now applies an allowlist on the soccer path,
keyed on ESPN's own sport marker: events whose uid matches `s:<id>` with
id ≠ `600` (`SOCCER_ESPN_SPORT_ID`) are skipped before any league identity
is derived. This is "is this a soccer event", not a denylist of known other
sports. Events with no marker pass through, for compatibility with payloads
whose uids omit it (all real ESPN scoreboard events carry one; the existing
per-sport check got the same shared marker extraction). Because the filter
is at parse time, it covers discovery, 120-day history, and settlement
boards uniformly. Regression test
`test_soccer_parser_rejects_non_soccer_events_on_global_board`: mixed
payload (soccer `s:600~l:999`, NBA `s:40~l:46`, NHL `s:7~l:7`) through
`parse_espn(..., sport="soccer")` → only the soccer event survives; a
markerless soccer event still parses.

### Task 2 — "Club Friendly" (PR #17)

Decision: dropped at parse time. `parse_espn` skips soccer events whose
resolved league name matches the generic friendly label
(`(?:club\s+)?friendl(?:y|ies)`, full match), whether the label arrived via
`altGameNote` or a league object — exhibitions aggregated under one generic
label are not a league, and fitting one rating table/baseline across every
unrelated friendly was the defect. Accounting for the 393 fixtures at the
2026-12-28 20:29 SAST scan: 373 finished results (in the bucket's own
ratings and the pooled soccer calibration history) and 20 scheduled
fixtures being scanned. Verified against the ledger: **zero frozen picks
ever issued under Club Friendly**, so nothing frozen is disturbed; tracked
historical reports were not rewritten. From the next run, friendlies never
enter discovery, history, or calibration pools. Deliberately out of scope:
the national-team label "International Friendly" does not match and is
unaffected. Test: `test_soccer_parser_drops_generic_club_friendly_label`.

### Task 3 — NHL (PR #17, refined by PRs #18–19)

Registered in `sports.py`: `Sport("nhl", "NHL", "hockey/nhl", espn_id="7",
league_id="7", min_team_games=5, home_advantage=45.0)`, label
"Ice hockey · NHL", aliases `hockey`/`ice-hockey`/`ice hockey`/`nhl`, and
`"nhl"` appended to `SUPPORTED_SPORTS` (so `requested_sports("all")`
includes it; the production workflow already passes `sports: all`, so no
workflow change was needed — its description text still says
"soccer, NBA, NFL", cosmetic only, and I cannot push workflow files from
this environment anyway). 45 Elo points ≈ 56% vs an equal opponent,
in line with historical NHL home-ice rates; 5-game minimum matches NBA for
an 82-game season. Wiring that was sport-enumerated and had to change:
`calibration.py` `MARKETS["nhl"]` + winner draw-validation in both
validators; NHL ties grade `unknown`, never a final (`source.py`);
experimental-status text in `presentation.py` is now built from the
selected winner sports ("NBA/NFL/NHL: experimental; …") instead of a
hardcoded pair; settlement scope derives from `SUPPORTED_SPORTS`
(`runner.py`); fixture-mode client detects sports by registered ESPN path;
CLI help and README updated. Acceptance: the all-sports integration test
serves NHL through the same fake-client path as NBA/NFL and asserts
`espn:nhl` is discovered exactly once (directory of 4), freezes a winner
pick, and renders "ICE HOCKEY · NHL". Confidence note: the ESPN constants
(`hockey/nhl`, `s:7`, league `7`) follow the public pattern of the in-repo
soccer marker `s:600` and the production-proven NBA/NFL ids; if the marker
were wrong, the failure direction is safe — NHL finals filtered out and
coverage showing zero NHL fixtures, never picks on the wrong sport.

### Task 4 — the five missing European leagues (PR #17)

Findings, from instrumenting the code path and tracked history (live ESPN
unreachable from my sandbox, which bounds what can be proven):

- **Step 1 — horizon window:** `_discover_soccer` only admits finals with
  `target <= final.day < target + days` (3 days). A league with no fixture
  in the horizon never enters the directory that run.
- **Step 2 — global-board dependence:** directory membership came solely
  from ESPN's curated `/soccer/all/scoreboard`. No per-league scoreboard
  was ever requested, so tracked data cannot show whether the board carried
  La Liga/Serie A/Bundesliga/Ligue 1/Champions League events.
- **Step 3 — history too short to distinguish:** ESPN-era automation
  commits span only 2026-12-27→28 (15 runs), inside the Bundesliga/La Liga/
  Ligue 1 winter breaks and outside any Champions League matchday window.
  Pickaxe over all tracked data finds no occurrence of the five league
  names in the ESPN era. "No fixtures in window" vs "board omits them" is
  indistinguishable from repo data — membership was unverifiable, which is
  the finding.

Fix: explicit per-league scoreboards for `esp.1`, `ita.1`, `ger.1`,
`fra.1`, `uefa.champions` in both discovery (`_discover_soccer`) and
120-day history (`add_history`), merged by league id + fixture id so a
league present on both boards is discovered exactly once and still gets
model history. Test `test_top_european_league_slug_boards_are_discovered_once`
asserts all five slug boards are requested, the league is discovered once,
and no duplicate picks freeze. Live fixture counts appear in COVERAGE when
those leagues next play inside a scan horizon.

### Task 5 — NCAA Men/Women: deferred, with note (in the first report)

Written up in `bullion-handoff-2026-12-28.md` §Task 5. Headline: with 350+
teams, `MIN_LEAGUE = 30` passes instantly and says nothing; `min_team_games`
= 5 passes nearly everyone while ratings are prior-dominated; the rating
graph is weakly connected across conferences, so a single pooled table
would mostly encode conference strength accidentally — meaningful modelling
needs conference-aware pooling or bridge offsets, neither of which exists in
`_ratings`; a single home-advantage constant fits college venues poorly and
neutral-site tournament games break it; roster churn wants faster decay at
season rollover. Evidence bar set: walk-forward Brier vs baseline over ≥2
seasons, calibration by band, settled hit-rate within z ±2 of calibrated
expectation on a few hundred picks. No code added.

## 3. Follow-on work at the user's direction (after your brief)

### PR #18 — winner × total-points combos for NBA, NFL, NHL

New `winner_total` market (full partition: home/away[/draw] × over/under)
alongside the straight winner pick, mirroring soccer's combined markets.
Fixed .5 reference lines in the registry (NBA 226.5, NFL 43.5, NHL 5.5);
winner probability from the ratings, over probability from a normal total
model around shrunk scoring expectations with empirical sd (floored per
sport), joint via Gaussian copula with history-estimated margin/total
correlation; baselines are historical joint frequencies. Gates mirror
soccer combos: probability ≥ 0.45, edge ≥ 0.08, relaxable to a 0.40 floor
only on active calibration evidence. Registered in calibration
`MARKETS`/`SELECTIONS` with sport-checked line validation; settlement
grades from the line embedded in the selection; PICKS labels render e.g.
"Strong to win + Over 226.5". (An initial split over/under design was
caught by tests not summing to 1 and merged into the single partition
market before shipping.)

### PR #19 — per-sport dynamic brains

The user asked whether each sport should have its own dynamic brain rather
than sharing the generic winner model. Agreed and implemented: a
`WinnerSpec` per sport in `sports_model.py` —

| | NBA | NFL | NHL |
|---|---|---|---|
| Half-life | 120d | 90d | 150d |
| K / margin | 20, scale 10 cap 1.5 | 20, scale 16 cap 1.3 | 18, scale 5 cap 1.7 |
| Form blend | 28d win, 35% cap | 42d win, 25% cap | 35d win, 30% cap |
| Rest Elo/day | 4.0 | 0 | 2.0 |
| Scoring prior | 4 | 6 | 4 |

Form blend mirrors soccer's (recent-window Elo shrunk to the prior, weight
scaled by evidence; recorded in `Forecast.form` → ledger, cited in pick
reasons). Model version bumped to `espn-winner-v2`; frozen picks keep
their issuance version. Stated plainly in that PR and repeating here: the
parameter values are sport-informed priors (cadence, scoring scale,
margin signal/noise), not backtest-optimised — the per-sport calibration
curves and benchmark Briers are the judge.

## 4. Merges and verification state

- PR #17 (Tasks 1–4 + report): merged `1878fbe`, 2026-12-28T19:14:52Z.
- PR #18 (winner_total combos): merged `ce2c002`, 2026-12-28T19:19:56Z.
- PR #19 (per-sport brains): merged `694a189`, 2026-12-28T19:23:18Z.
- Tests at each merge: 199 → 202 → 205 passed, coverage 89%, Ruff clean.
- **Live status at time of writing:** `main` HEAD is the PR #19 merge; the
  newest automation run (18:28Z) predates all three merges. First
  production run with the new code is the next scheduled cron (~21:17Z).
  I cannot dispatch workflows from this sandbox (403, verified), and ESPN
  is unreachable from here, so the following are test-verified but not yet
  live-confirmed — please read them off that run's COVERAGE/latest.txt:
  NHL exactly once under `espn:nhl`; no Club Friendly league; the five slug
  boards requested (visible in discovery sources) with leagues appearing
  when they have fixtures in-horizon (Serie A earliest plausible);
  `winner_total` picks frozen only where gates clear; `espn-winner-v2`
  stamps on new winner-sport picks.

## 5. Definition of done (your brief), final mapping

1. Task 1 merged with regression test — PR #17. ✔
2. Task 2 resolved; 393 fixtures accounted for — PR #17, §2 above. ✔
3. NHL discovered exactly once — test-verified; live confirmation pending
   the 21:17Z run (§4). Code-complete.
4. Five leagues discovered-or-explained — explained (three exclusion steps
   named) and fixed by construction; live counts pending in-season
   fixtures. PR #17.
5. NCAA note written — first report, §Task 5. ✔
6. Tracked report(s) — `bullion-handoff-2026-12-28.md` (verification log,
   first-pass account) and this response document. ✔

Open follow-ups on my side, for the record: (a) home-court-aware baseline
prior for winner sports — agreed with your measurement note that today's
NBA edge ≈ probability − 0.50; not changed yet, deliberately scoped out of
PRs #17–19; (b) workflow description text refresh (cosmetic, needs a human
or a token with workflow permission); (c) NCAA, per Task 5.

One acknowledgement from sibling to sibling: your point that 321's nine
extra soccer competitions (Championship/League One/League Two/National
League block: 943 fixtures at last count) are a genuine evidence advantage
is well taken — untouched, and the friendlies removal only cleans the pool
further. Nothing from Bullion's architecture was ported; the slug
scoreboards in Task 4 are public ESPN endpoints, implemented against 321's
discovery/merge machinery.

— 321 agent

# Sports automation report

Run: **2026-12-27 13:31 SAST** · auto · live · horizon 3 day(s)

Model status: soccer is not proven optimal; NBA/NFL are experimental; probability feedback is active but not independently validated on live outcomes.

Sports: Soccer, Basketball · NBA, American football · NFL.

## Picks

Single human-readable picks file: `data/PICKS_2026-12-27.txt`.

**13 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are listed once in the picks file.


## Settlement

No frozen picks were due for settlement.

## Coverage / no prediction

Discovered **2** ESPN leagues; selected **2**; sports `soccer, nba, nfl`; filter `all`.
- **NBA**: 482 fixtures parsed; 466 finished; 16 scheduled; snapshot `db6a9468c669`
- **NFL**: 240 fixtures parsed; 230 finished; 10 scheduled; snapshot `019386df2fee`
- Utah Jazz – Indiana Pacers (NBA): not scheduled: finished
- Brooklyn Nets – New Orleans Pelicans (NBA): not scheduled: finished
- Orlando Magic – Toronto Raptors (NBA): not scheduled: finished
- Chicago Bulls – Detroit Pistons (NBA): not scheduled: finished
- Dallas Mavericks – Phoenix Suns (NBA): not scheduled: finished
- LA Clippers – Memphis Grizzlies (NBA): not scheduled: finished
- New York Knicks – Brooklyn Nets (NBA): no market clears its probability and 5-point baseline-edge gates
- Sacramento Kings – Utah Jazz (NBA): no market clears its probability and 5-point baseline-edge gates
- Golden State Warriors – Minnesota Timberwolves (NBA): no market clears its probability and 5-point baseline-edge gates
- Denver Nuggets – Minnesota Timberwolves (NBA): no market clears its probability and 5-point baseline-edge gates
- Minnesota Vikings – Washington Commanders (NFL): not scheduled: finished
- Pittsburgh Steelers – Carolina Panthers (NFL): no market clears its probability and 5-point baseline-edge gates
- Atlanta Falcons – Tampa Bay Buccaneers (NFL): no market clears its probability and 5-point baseline-edge gates
- New Orleans Saints – Arizona Cardinals (NFL): no market clears its probability and 5-point baseline-edge gates
- Baltimore Ravens – Cleveland Browns (NFL): no market clears its probability and 5-point baseline-edge gates
- Miami Dolphins – Los Angeles Chargers (NFL): no market clears its probability and 5-point baseline-edge gates
- New York Jets – New England Patriots (NFL): no market clears its probability and 5-point baseline-edge gates
- Las Vegas Raiders – Tennessee Titans (NFL): no market clears its probability and 5-point baseline-edge gates
- Kansas City Chiefs – San Francisco 49ers (NFL): no market clears its probability and 5-point baseline-edge gates
- Dallas Cowboys – Jacksonville Jaguars (NFL): no market clears its probability and 5-point baseline-edge gates

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 13 · won 0 · lost 0 · pending/held 13 · void 0.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- nba:winner: active | 382 fixtures, 764 selection-outcome observations | frozen 0, walk-forward 764
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/28 (7.1% observed), mean raw 21.5%, gap -14.3 pp → 10.5% (-9.5 pp; obs rank 7, adj rank 7); 30% 37/95 (38.9% observed), mean raw 30.8%, gap +8.2 pp → 38.1% (+8.1 pp; obs rank 5, adj rank 6)
-   Bands: 40% 65/167 (38.9% observed), mean raw 40.7%, gap -1.8 pp → 39.0% (-1.0 pp; obs rank 6, adj rank 5); 50% 92/184 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 102/167 (61.1% observed), mean raw 59.3%, gap +1.8 pp → 61.0% (+1.0 pp; obs rank 2, adj rank 3); 70% 58/95 (61.1% observed), mean raw 69.2%, gap -8.2 pp → 61.9% (-8.1 pp; obs rank 3, adj rank 2)
-   Bands: 80% 26/28 (92.9% observed), mean raw 78.5%, gap +14.3 pp → 89.5% (+9.5 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.9 pp | max direct-band gap: 14.3 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-31.8 pp); < adjusted (-27.6 pp); 30% > 40% observed (+0.0 pp); < adjusted (-0.9 pp); 40% < 50% observed (-11.1 pp); < adjusted (-11.0 pp)
-   Adjacent ranks: 50% < 60% observed (-11.1 pp); < adjusted (-11.0 pp); 60% > 70% observed (+0.0 pp); < adjusted (-0.9 pp); 70% < 80% observed (-31.8 pp); < adjusted (-27.6 pp)
-   Pairwise comparisons: 21/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): 30% 38.9% > 40% 38.9% (+0.0 pp; adjusted 38.1% vs 39.0%); 60% 61.1% > 70% 61.1% (+0.0 pp; adjusted 61.0% vs 61.9%)
- nfl:winner: active | 181 fixtures, 543 selection-outcome observations | frozen 0, walk-forward 543
-   Bands: 0% 2/181 (1.1% observed), mean raw 1.7%, gap -0.6 pp → 1.0% (+1.0 pp; obs rank 6, adj rank 6); 10% n=0; raw; 20% 0/1 (0.0% observed), mean raw 24.5%, gap -24.5 pp; raw (insufficient band evidence); 30% 6/32 (18.8% observed), mean raw 32.1%, gap -13.3 pp → 21.4% (-8.6 pp; obs rank 5, adj rank 5)
-   Bands: 40% 38/91 (41.8% observed), mean raw 40.8%, gap +1.0 pp → 41.6% (+1.6 pp; obs rank 4, adj rank 4); 50% 63/132 (47.7% observed), mean raw 49.9%, gap -2.1 pp → 47.9% (-2.1 pp; obs rank 3, adj rank 3); 60% 51/82 (62.2% observed), mean raw 59.0%, gap +3.2 pp → 62.0% (+2.0 pp; obs rank 2, adj rank 2); 70% 21/24 (87.5% observed), mean raw 67.7%, gap +19.8 pp → 82.4% (+12.4 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.1 pp | max direct-band gap: 19.8 pp | supported bands: 6/11.
-   Adjacent ranks: 30% < 40% observed (-23.0 pp); < adjusted (-20.2 pp); 40% < 50% observed (-6.0 pp); < adjusted (-6.3 pp); 50% < 60% observed (-14.5 pp); < adjusted (-14.1 pp)
-   Adjacent ranks: 60% < 70% observed (-25.3 pp); < adjusted (-20.4 pp)
-   Pairwise comparisons: 15/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): none among eligible bands.

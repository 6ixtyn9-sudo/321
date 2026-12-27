# Sports automation report

Run: **2026-12-27 18:19 SAST** · auto · live · horizon 3 day(s)

Model status: soccer is not proven optimal; NBA/NFL are experimental; probability feedback is active but not independently validated on live outcomes.

Sports: Soccer, Basketball · NBA, American football · NFL.

## Picks

One human-readable file per SAST kickoff date:
- `data/PICKS_2026-12-27.txt`
- `data/PICKS_2026-12-28.txt`
- `data/PICKS_2026-12-29.txt`

New picks freeze at least 60 minutes before kickoff; existing decisions never rotate.

**50 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are listed once in their kickoff-date file.


## Settlement

No frozen picks were due for settlement.

## Coverage / no prediction

Discovered **17** ESPN leagues; selected **17**; sports `soccer, nba, nfl`; filter `all`.
- **A-League Women**: 42 fixtures parsed; 40 finished; 1 scheduled; snapshot `88af5d0086ed`
- **Liga FPD**: 69 fixtures parsed; 69 finished; 0 scheduled; snapshot `761be11010e3`
- **English Premier League**: 162 fixtures parsed; 157 finished; 5 scheduled; snapshot `f4623be5b39e`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 0 scheduled; snapshot `014d6b062ae5`
- **SPFL Premiership**: 104 fixtures parsed; 104 finished; 0 scheduled; snapshot `561854262700`
- **A-League Men**: 51 fixtures parsed; 49 finished; 2 scheduled; snapshot `f78d81f04ca9`
- **Liga Portugal**: 115 fixtures parsed; 109 finished; 5 scheduled; snapshot `38ec4b5c6777`
- **AFC Champions League Elite**: 96 fixtures parsed; 95 finished; 0 scheduled; snapshot `45c5d0ffec3f`
- **Belgian Pro League**: 119 fixtures parsed; 116 finished; 2 scheduled; snapshot `0e471f24a972`
- **Italian Serie B**: 179 fixtures parsed; 177 finished; 1 scheduled; snapshot `7778a4b44c3f`
- **Club Friendly**: 401 fixtures parsed; 396 finished; 5 scheduled; snapshot `262084661d80`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `b02a53cd6090`
- **EFL Championship**: 263 fixtures parsed; 251 finished; 12 scheduled; snapshot `4e6d9503b4da`
- **EFL League One**: 232 fixtures parsed; 220 finished; 12 scheduled; snapshot `6152718ca320`
- **EFL League Two**: 238 fixtures parsed; 226 finished; 12 scheduled; snapshot `9f74569a6ce4`
- **NBA**: 482 fixtures parsed; 466 finished; 16 scheduled; snapshot `be54bf42f9c9`
- **NFL**: 240 fixtures parsed; 230 finished; 10 scheduled; snapshot `b8af2b603dbd`
- Melbourne City – Sydney FC  (A-League Women): not scheduled: finished
- Adelaide United  – Central Coast Mariners (A-League Women): not scheduled: finished
- Melbourne Victory  – Wellington Phoenix (A-League Women): not scheduled: postponed
- Cartaginés – Alajuelense (Liga FPD): not scheduled: finished
- Coventry City – Chelsea (English Premier League): not scheduled: finished
- Manchester United – Nottingham Forest (English Premier League): no market clears its probability, baseline-edge and evidence gates
- Hull City – Leeds United (English Premier League): no market clears its probability, baseline-edge and evidence gates
- Saudi Arabia – Qatar (Men's International Friendly): not scheduled: cancelled
- Heart of Midlothian – Hibernian (SPFL Premiership): not scheduled: finished
- Melbourne City FC – Auckland FC (A-League Men): not scheduled: finished
- Adelaide United FC – Central Coast Mariners FC (A-League Men): not scheduled: finished
- Sydney FC – Macarthur FC (A-League Men): no market clears its probability, baseline-edge and evidence gates
- Santa Clara – Estrela (Liga Portugal): not scheduled: live
- Gil Vicente – Arouca (Liga Portugal): no market clears its probability, baseline-edge and evidence gates
- Al Nassr – Al Wasl (AFC Champions League Elite): not scheduled: live
- Anderlecht – Sint-Truidense (Belgian Pro League): not scheduled: finished
- Racing Genk – Lommel SK (Belgian Pro League): not scheduled: live
- KV Mechelen – Zulte-Waregem (Belgian Pro League): no market clears its probability, baseline-edge and evidence gates
- Modena – Palermo (Italian Serie B): not scheduled: finished
- Virtus Entella – Benevento (Italian Serie B): not scheduled: finished
- Sudtirol – Carrarese (Italian Serie B): not scheduled: finished
- Mantova – Padova (Italian Serie B): not scheduled: finished
- Cremonese – Ascoli (Italian Serie B): not scheduled: finished
- Catanzaro – Empoli (Italian Serie B): not scheduled: finished
- Arezzo – Vicenza (Italian Serie B): not scheduled: finished
- Cesena – Pisa (Italian Serie B): not scheduled: live
- Sampdoria – Hellas Verona (Italian Serie B): no market clears its probability, baseline-edge and evidence gates
- Necaxa – Club Atlético Morelia (Club Friendly): insufficient prior league or venue samples (30 league, 3 per venue)
- Tijuana – Puebla (Club Friendly): insufficient prior league or venue samples (30 league, 3 per venue)
- Londrina – Operário MS (Club Friendly): insufficient prior league or venue samples (30 league, 3 per venue)
- Tropezón – Rayo Cantabria (Club Friendly): insufficient prior league or venue samples (30 league, 3 per venue)
- Tigres UANL – Club Jaiba Brava (Club Friendly): insufficient prior league or venue samples (30 league, 3 per venue)
- Woking – Yeovil Town (National League): no market clears its probability, baseline-edge and evidence gates
- Tamworth – Kidderminster Harriers (National League): no market clears its probability, baseline-edge and evidence gates
- Altrincham – Barrow (National League): no market clears its probability, baseline-edge and evidence gates
- Swansea City – Queens Park Rangers (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Millwall – Portsmouth (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Burnley – Lincoln City (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Southampton – West Ham United (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Wycombe Wanderers – Stevenage (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Stockport County – Huddersfield Town (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Plymouth Argyle – Milton Keynes Dons (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Leyton Orient – Leicester City (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Cambridge United – Doncaster Rovers (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Barnsley – Burton Albion (EFL League One): no market clears its probability, baseline-edge and evidence gates
- York City – Fleetwood Town (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Walsall – Chesterfield (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Swindon Town – Exeter City (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Northampton Town – Cheltenham Town (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Grimsby Town – Oldham Athletic (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- … 23 additional no-prediction entries are in `latest.json`.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 50 · won 0 · lost 0 · pending/held 50 · void 0.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- soccer:1x2: active | 1037 fixtures, 3111 selection-outcome observations | frozen 0, walk-forward 3111
-   Bands: 0% 0/2 (0.0% observed), mean raw 4.6%, gap -4.6 pp; raw (insufficient band evidence); 10% 33/185 (17.8% observed), mean raw 11.7%, gap +6.1 pp → 17.4% (+7.4 pp; obs rank 8, adj rank 8); 20% 229/927 (24.7% observed), mean raw 20.9%, gap +3.8 pp → 24.7% (+4.7 pp; obs rank 7, adj rank 7); 30% 235/857 (27.4% observed), mean raw 29.2%, gap -1.8 pp → 27.5% (-2.5 pp; obs rank 6, adj rank 6)
-   Bands: 40% 188/469 (40.1% observed), mean raw 39.6%, gap +0.4 pp → 40.1% (+0.1 pp; obs rank 5, adj rank 5); 50% 163/322 (50.6% observed), mean raw 49.7%, gap +0.9 pp → 50.6% (+0.6 pp; obs rank 4, adj rank 4); 60% 111/211 (52.6% observed), mean raw 59.5%, gap -6.9 pp → 52.9% (-7.1 pp; obs rank 3, adj rank 3); 70% 53/99 (53.5% observed), mean raw 69.4%, gap -15.8 pp → 55.0% (-15.0 pp; obs rank 2, adj rank 2)
-   Bands: 80% 23/37 (62.2% observed), mean raw 78.6%, gap -16.5 pp → 66.0% (-14.0 pp; obs rank 1, adj rank 1); 90% 2/2 (100.0% observed), mean raw 88.8%, gap +11.2 pp; raw (insufficient band evidence); 100% n=0; raw
-   Full-band ECE (descriptive): 3.3 pp | max direct-band gap: 16.5 pp | supported bands: 8/11.
-   Adjacent ranks: 10% < 20% observed (-6.9 pp); < adjusted (-7.2 pp); 20% < 30% observed (-2.7 pp); < adjusted (-2.8 pp); 30% < 40% observed (-12.7 pp); < adjusted (-12.6 pp)
-   Adjacent ranks: 40% < 50% observed (-10.5 pp); < adjusted (-10.5 pp); 50% < 60% observed (-2.0 pp); < adjusted (-2.3 pp); 60% < 70% observed (-0.9 pp); < adjusted (-2.1 pp)
-   Adjacent ranks: 70% < 80% observed (-8.6 pp); < adjusted (-10.9 pp)
-   Pairwise comparisons: 28/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1037 fixtures, 3111 selection-outcome observations | frozen 0, walk-forward 3111
-   Bands: 0% n=0; raw; 10% 0/2 (0.0% observed), mean raw 11.2%, gap -11.2 pp; raw (insufficient band evidence); 20% 14/37 (37.8% observed), mean raw 21.4%, gap +16.5 pp → 34.0% (+14.0 pp; obs rank 8, adj rank 8); 30% 46/99 (46.5% observed), mean raw 30.6%, gap +15.8 pp → 45.0% (+15.0 pp; obs rank 7, adj rank 7)
-   Bands: 40% 100/211 (47.4% observed), mean raw 40.5%, gap +6.9 pp → 47.1% (+7.1 pp; obs rank 6, adj rank 6); 50% 159/322 (49.4% observed), mean raw 50.3%, gap -0.9 pp → 49.4% (-0.6 pp; obs rank 5, adj rank 5); 60% 281/469 (59.9% observed), mean raw 60.4%, gap -0.4 pp → 59.9% (-0.1 pp; obs rank 4, adj rank 4); 70% 622/857 (72.6% observed), mean raw 70.8%, gap +1.8 pp → 72.5% (+2.5 pp; obs rank 3, adj rank 3)
-   Bands: 80% 698/927 (75.3% observed), mean raw 79.1%, gap -3.8 pp → 75.3% (-4.7 pp; obs rank 2, adj rank 2); 90% 152/185 (82.2% observed), mean raw 88.3%, gap -6.1 pp → 82.6% (-7.4 pp; obs rank 1, adj rank 1); 100% 2/2 (100.0% observed), mean raw 95.4%, gap +4.6 pp; raw (insufficient band evidence)
-   Full-band ECE (descriptive): 3.3 pp | max direct-band gap: 16.5 pp | supported bands: 8/11.
-   Adjacent ranks: 20% < 30% observed (-8.6 pp); < adjusted (-10.9 pp); 30% < 40% observed (-0.9 pp); < adjusted (-2.1 pp); 40% < 50% observed (-2.0 pp); < adjusted (-2.3 pp)
-   Adjacent ranks: 50% < 60% observed (-10.5 pp); < adjusted (-10.5 pp); 60% < 70% observed (-12.7 pp); < adjusted (-12.6 pp); 70% < 80% observed (-2.7 pp); < adjusted (-2.8 pp)
-   Adjacent ranks: 80% < 90% observed (-6.9 pp); < adjusted (-7.2 pp)
-   Pairwise comparisons: 28/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1037 fixtures, 2074 selection-outcome observations | frozen 0, walk-forward 2074
-   Bands: 0% n=0; raw; 10% 3/8 (37.5% observed), mean raw 13.6%, gap +23.9 pp; raw (insufficient band evidence); 20% 28/72 (38.9% observed), mean raw 21.5%, gap +17.4 pp → 36.6% (+16.6 pp; obs rank 7, adj rank 7); 30% 96/218 (44.0% observed), mean raw 30.6%, gap +13.4 pp → 43.4% (+13.4 pp; obs rank 5, adj rank 6)
-   Bands: 40% 205/466 (44.0% observed), mean raw 40.3%, gap +3.7 pp → 43.9% (+3.9 pp; obs rank 6, adj rank 5); 50% 273/546 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 261/466 (56.0% observed), mean raw 59.7%, gap -3.7 pp → 56.1% (-3.9 pp; obs rank 2, adj rank 3); 70% 122/218 (56.0% observed), mean raw 69.4%, gap -13.4 pp → 56.6% (-13.4 pp; obs rank 3, adj rank 2)
-   Bands: 80% 44/72 (61.1% observed), mean raw 78.5%, gap -17.4 pp → 63.4% (-16.6 pp; obs rank 1, adj rank 1); 90% 5/8 (62.5% observed), mean raw 86.4%, gap -23.9 pp; raw (insufficient band evidence); 100% n=0; raw
-   Full-band ECE (descriptive): 5.9 pp | max direct-band gap: 17.4 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-5.1 pp); < adjusted (-6.8 pp); 30% > 40% observed (+0.0 pp); < adjusted (-0.5 pp); 40% < 50% observed (-6.0 pp); < adjusted (-6.1 pp)
-   Adjacent ranks: 50% < 60% observed (-6.0 pp); < adjusted (-6.1 pp); 60% > 70% observed (+0.0 pp); < adjusted (-0.5 pp); 70% < 80% observed (-5.1 pp); < adjusted (-6.8 pp)
-   Pairwise comparisons: 21/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): 30% 44.0% > 40% 44.0% (+0.0 pp; adjusted 43.4% vs 43.9%); 60% 56.0% > 70% 56.0% (+0.0 pp; adjusted 56.1% vs 56.6%)
- soccer:btts: active | 1037 fixtures, 2074 selection-outcome observations | frozen 0, walk-forward 2074
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 9/20 (45.0% observed), mean raw 22.8%, gap +22.2 pp → 36.7% (+16.7 pp; obs rank 7, adj rank 7); 30% 75/164 (45.7% observed), mean raw 31.2%, gap +14.6 pp → 44.8% (+14.8 pp; obs rank 5, adj rank 6)
-   Bands: 40% 212/467 (45.4% observed), mean raw 40.8%, gap +4.6 pp → 45.3% (+5.3 pp; obs rank 6, adj rank 5); 50% 386/772 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 255/467 (54.6% observed), mean raw 59.2%, gap -4.6 pp → 54.7% (-5.3 pp; obs rank 2, adj rank 3); 70% 89/164 (54.3% observed), mean raw 68.8%, gap -14.6 pp → 55.2% (-14.8 pp; obs rank 3, adj rank 2)
-   Bands: 80% 11/20 (55.0% observed), mean raw 77.2%, gap -22.2 pp → 63.3% (-16.7 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 4.8 pp | max direct-band gap: 22.2 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-0.7 pp); < adjusted (-8.2 pp); 30% > 40% observed (+0.3 pp); < adjusted (-0.5 pp); 40% < 50% observed (-4.6 pp); < adjusted (-4.7 pp)
-   Adjacent ranks: 50% < 60% observed (-4.6 pp); < adjusted (-4.7 pp); 60% > 70% observed (+0.3 pp); < adjusted (-0.5 pp); 70% < 80% observed (-0.7 pp); < adjusted (-8.2 pp)
-   Pairwise comparisons: 21/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): 30% 45.7% > 40% 45.4% (+0.3 pp; adjusted 44.8% vs 45.3%); 60% 54.6% > 70% 54.3% (+0.3 pp; adjusted 54.7% vs 55.2%)
- soccer:1x2_over25: active | 1037 fixtures, 6222 selection-outcome observations | frozen 0, walk-forward 6222
-   Bands: 0% 35/484 (7.2% observed), mean raw 3.8%, gap +3.4 pp → 7.1% (+7.1 pp; obs rank 8, adj rank 8); 10% 335/2729 (12.3% observed), mean raw 9.9%, gap +2.4 pp → 12.3% (+2.3 pp; obs rank 7, adj rank 7); 20% 344/1979 (17.4% observed), mean raw 19.6%, gap -2.2 pp → 17.4% (-2.6 pp; obs rank 6, adj rank 6); 30% 156/626 (24.9% observed), mean raw 28.8%, gap -3.9 pp → 25.0% (-5.0 pp; obs rank 5, adj rank 5)
-   Bands: 40% 100/244 (41.0% observed), mean raw 39.2%, gap +1.8 pp → 40.9% (+0.9 pp; obs rank 2, adj rank 3); 50% 42/105 (40.0% observed), mean raw 49.4%, gap -9.4 pp → 40.9% (-9.1 pp; obs rank 3, adj rank 4); 60% 20/42 (47.6% observed), mean raw 59.0%, gap -11.4 pp → 50.0% (-10.0 pp; obs rank 1, adj rank 1); 70% 3/11 (27.3% observed), mean raw 68.0%, gap -40.7 pp → 47.6% (-22.4 pp; obs rank 4, adj rank 2)
-   Bands: 80% 2/2 (100.0% observed), mean raw 76.0%, gap +24.0 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.8 pp | max direct-band gap: 40.7 pp | supported bands: 8/11.
-   Adjacent ranks: 0% < 10% observed (-5.0 pp); < adjusted (-5.2 pp); 10% < 20% observed (-5.1 pp); < adjusted (-5.1 pp); 20% < 30% observed (-7.5 pp); < adjusted (-7.6 pp)
-   Adjacent ranks: 30% < 40% observed (-16.1 pp); < adjusted (-15.9 pp); 40% > 50% observed (+1.0 pp); > adjusted (+0.1 pp); 50% < 60% observed (-7.6 pp); < adjusted (-9.1 pp)
-   Adjacent ranks: 60% > 70% observed (+20.3 pp); > adjusted (+2.4 pp)
-   Pairwise comparisons: 28/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): 40% 41.0% > 50% 40.0% (+1.0 pp; adjusted 40.9% vs 40.9%); 40% 41.0% > 70% 27.3% (+13.7 pp; adjusted 40.9% vs 47.6%); 50% 40.0% > 70% 27.3% (+12.7 pp; adjusted 40.9% vs 47.6%)
-   Observed rank inversions (all pairs): 60% 47.6% > 70% 27.3% (+20.3 pp; adjusted 50.0% vs 47.6%)
- soccer:1x2_btts: active | 1037 fixtures, 6222 selection-outcome observations | frozen 0, walk-forward 6222
-   Bands: 0% 22/538 (4.1% observed), mean raw 3.3%, gap +0.8 pp → 4.0% (+4.0 pp; obs rank 6, adj rank 6); 10% 248/2236 (11.1% observed), mean raw 10.1%, gap +1.0 pp → 11.1% (+1.1 pp; obs rank 5, adj rank 5); 20% 510/2422 (21.1% observed), mean raw 19.1%, gap +1.9 pp → 21.1% (+1.1 pp; obs rank 4, adj rank 4); 30% 179/750 (23.9% observed), mean raw 29.2%, gap -5.4 pp → 23.9% (-6.1 pp; obs rank 3, adj rank 3)
-   Bands: 40% 70/246 (28.5% observed), mean raw 38.9%, gap -10.4 pp → 28.9% (-11.1 pp; obs rank 1, adj rank 2); 50% 7/29 (24.1% observed), mean raw 48.7%, gap -24.5 pp → 30.8% (-19.2 pp; obs rank 2, adj rank 1); 60% 1/1 (100.0% observed), mean raw 58.0%, gap +42.0 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.3 pp | max direct-band gap: 24.5 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-7.0 pp); < adjusted (-7.1 pp); 10% < 20% observed (-10.0 pp); < adjusted (-10.0 pp); 20% < 30% observed (-2.8 pp); < adjusted (-2.9 pp)
-   Adjacent ranks: 30% < 40% observed (-4.6 pp); < adjusted (-5.0 pp); 40% > 50% observed (+4.3 pp); < adjusted (-1.9 pp)
-   Pairwise comparisons: 15/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): 40% 28.5% > 50% 24.1% (+4.3 pp; adjusted 28.9% vs 30.8%)
- soccer:all: active | 1037 fixtures, 10370 selection-outcome observations | frozen 0, walk-forward 10370 | markets: 1x2 3111, double_chance 3111, over25 2074, btts 2074
-   Bands: 0% 0/2 (0.0% observed), mean raw 4.6%, gap -4.6 pp; raw (insufficient band evidence); 10% 36/195 (18.5% observed), mean raw 11.8%, gap +6.7 pp → 18.0% (+8.0 pp; obs rank 9, adj rank 9); 20% 280/1056 (26.5% observed), mean raw 21.0%, gap +5.5 pp → 26.5% (+6.5 pp; obs rank 8, adj rank 8); 30% 452/1338 (33.8% observed), mean raw 29.8%, gap +4.0 pp → 33.8% (+3.8 pp; obs rank 7, adj rank 7)
-   Bands: 40% 705/1613 (43.7% observed), mean raw 40.3%, gap +3.4 pp → 43.7% (+3.7 pp; obs rank 6, adj rank 6); 50% 981/1962 (50.0% observed), mean raw 50.0%, gap -0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 908/1613 (56.3% observed), mean raw 59.7%, gap -3.4 pp → 56.3% (-3.7 pp; obs rank 4, adj rank 4); 70% 886/1338 (66.2% observed), mean raw 70.2%, gap -4.0 pp → 66.2% (-3.8 pp; obs rank 3, adj rank 3)
-   Bands: 80% 776/1056 (73.5% observed), mean raw 79.0%, gap -5.5 pp → 73.5% (-6.5 pp; obs rank 2, adj rank 2); 90% 159/195 (81.5% observed), mean raw 88.2%, gap -6.7 pp → 82.0% (-8.0 pp; obs rank 1, adj rank 1); 100% 2/2 (100.0% observed), mean raw 95.4%, gap +4.6 pp; raw (insufficient band evidence)
-   Full-band ECE (descriptive): 3.5 pp | max direct-band gap: 6.7 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-8.1 pp); < adjusted (-8.4 pp); 20% < 30% observed (-7.3 pp); < adjusted (-7.3 pp); 30% < 40% observed (-9.9 pp); < adjusted (-9.9 pp)
-   Adjacent ranks: 40% < 50% observed (-6.3 pp); < adjusted (-6.3 pp); 50% < 60% observed (-6.3 pp); < adjusted (-6.3 pp); 60% < 70% observed (-9.9 pp); < adjusted (-9.9 pp)
-   Adjacent ranks: 70% < 80% observed (-7.3 pp); < adjusted (-7.3 pp); 80% < 90% observed (-8.1 pp); < adjusted (-8.4 pp)
-   Pairwise comparisons: 36/55 eligible; full list in latest.json.
-   Observed rank inversions (all pairs): none among eligible bands.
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

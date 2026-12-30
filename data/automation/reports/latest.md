# Sports automation report

Run: **2026-12-30 21:18 SAST** · auto · live · horizon 3 day(s)

Model status: 321 is not proven optimal; NBA/NFL/NHL are experimental; probability feedback is active but not independently validated on live outcomes.

Sports: 321, Basketball · NBA, American football · NFL, Ice hockey · NHL.

## Picks

One human-readable file per SAST kickoff date:
- `data/PICKS_2026-12-27.txt`
- `data/PICKS_2026-12-28.txt`
- `data/PICKS_2026-12-29.txt`
- `data/PICKS_2026-12-30.txt`
- `data/PICKS_2026-12-31.txt`
- `data/PICKS_2027-01-01.txt`
- `data/PICKS_2026-12-27_TICKET.txt`
- `data/PICKS_2026-12-28_TICKET.txt`
- `data/PICKS_2026-12-29_TICKET.txt`
- `data/PICKS_2026-12-30_TICKET.txt`
- `data/PICKS_2026-12-31_TICKET.txt`
- `data/PICKS_2027-01-01_TICKET.txt`

New picks freeze between 12 hours and 60 minutes before kickoff; existing decisions never rotate.

**13 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2026-12-30 21:30 | English Premier League | Coventry City – Brentford | Brentford or draw | 77.3% | 59.2% | +18.2 pp | **⚪ PENDING** |
| 2026-12-30 21:30 | English Premier League | Crystal Palace – AFC Bournemouth | Both teams to score: yes | 59.1% | 51.8% | +7.3 pp | **⚪ PENDING** |
| 2026-12-30 21:30 | English Premier League | Fulham – Arsenal | Arsenal or draw | 81.5% | 59.2% | +22.4 pp | **⚪ PENDING** |
| 2026-12-30 21:45 | SPFL Premiership | Dundee United – Celtic | Celtic or draw | 78.1% | 57.2% | +21.0 pp | **⚪ PENDING** |
| 2026-12-30 21:45 | SPFL Premiership | Kilmarnock – Falkirk | Falkirk or draw | 73.7% | 57.2% | +16.5 pp | **⚪ PENDING** |
| 2026-12-30 21:45 | SPFL Premiership | Rangers – Dundee | Rangers to win + Over 2.5 goals | 47.1% | 31.0% | +16.2 pp | **⚪ PENDING** |
| 2026-12-30 21:45 | SPFL Premiership | St Johnstone – Heart of Midlothian | Heart of Midlothian to win + Over 2.5 goals | 53.1% | 26.2% | +26.8 pp | **⚪ PENDING** |
| 2026-12-30 22:15 | English Premier League | Ipswich Town – Chelsea | Chelsea or draw | 77.1% | 59.2% | +17.9 pp | **⚪ PENDING** |
| 2026-12-30 22:15 | Liga Portugal | Estoril – Alverca | Alverca or draw | 76.6% | 60.5% | +16.1 pp | **⚪ PENDING** |
| 2026-12-31 02:00 | NBA | Detroit Pistons – New Orleans Pelicans | Match winner: Detroit Pistons | 77.8% | 50.5% | +27.3 pp | **⚪ PENDING** |
| 2026-12-31 02:30 | NBA | Toronto Raptors – Washington Wizards | Match winner: Toronto Raptors | 61.5% | 50.5% | +11.0 pp | **⚪ PENDING** |
| 2026-12-31 04:00 | Liga FPD | Cartaginés – Saprissa | Cartaginés or draw | 76.9% | 69.0% | +8.0 pp | **⚪ PENDING** |
| 2026-12-31 05:00 | NHL | Los Angeles Kings – Toronto Maple Leafs | Match winner: Los Angeles Kings | 60.7% | 52.7% | +7.9 pp | **⚪ PENDING** |


## Settlement

No frozen picks were due for settlement.

## Factor census (settled picks)

```
Sport:
  soccer: n=47 W34/L13 win 72.3% vs model 71.9% (delta +0.5pp)
  nba: n=20 W17/L3 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=3 W1/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  btts: n=2 W1/L1 (collecting — delta hidden until n≥30)
  double_chance: n=34 W28/L6 win 82.3% vs model 76.4% (delta +5.9pp)
  over25: n=5 W3/L2 (collecting — delta hidden until n≥30)
  winner: n=24 W19/L5 (collecting — delta hidden until n≥30)
Model probability:
  model <60%: n=9 W3/L6 (collecting — delta hidden until n≥30)
  model 60-70%: n=23 W17/L6 (collecting — delta hidden until n≥30)
  model 70-80%: n=35 W30/L5 win 85.7% vs model 75.7% (delta +10.0pp)
  model 80%+: n=4 W3/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=41 W29/L12 win 70.7% vs model 68.2% (delta +2.5pp)
  away: n=21 W20/L1 (collecting — delta hidden until n≥30)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=19 W10/L9 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=41 W34/L7 win 82.9% vs model 67.1% (delta +15.8pp)
  edge 20pp+: n=11 W9/L2 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=42 W28/L14 win 66.7% vs model 68.3% (delta -1.6pp)
  calibration -2..+2pp: n=21 W17/L4 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=8 W8/L0 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=5 W5/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=1 W0/L1 (collecting — delta hidden until n≥30)
  model >10pp above price: n=2 W2/L0 (collecting — delta hidden until n≥30)
  unpriced: n=63 W46/L17 win 73.0% vs model 70.0% (delta +3.1pp)
Opponent table position (window):
  no context stamp: n=71 W53/L18 win 74.7% vs model 69.5% (delta +5.2pp)
Backed table position (window):
  no context stamp: n=71 W53/L18 win 74.7% vs model 69.5% (delta +5.2pp)
Table-position gap:
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=9 W4/L5 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=23 W10/L13 (collecting (n=23))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=0 W0/L0 (collecting (n=0))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=0 W0/L0 (collecting (n=0))
Rest stamp coverage: 0/71 settled picks carry rest_days (0%)
```


## Coverage / no prediction

Discovered **14** ESPN leagues; selected **14**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **English Premier League**: 161 fixtures parsed; 153 finished; 8 scheduled; snapshot `0e49e643bc9d`
- **SPFL Premiership**: 104 fixtures parsed; 98 finished; 6 scheduled; snapshot `8c1b8f4ca380`
- **A-League Men**: 55 fixtures parsed; 52 finished; 3 scheduled; snapshot `ac8a4fd8ffab`
- **A-League Women**: 44 fixtures parsed; 42 finished; 2 scheduled; snapshot `80addbaf8015`
- **Liga Portugal**: 108 fixtures parsed; 107 finished; 1 scheduled; snapshot `a4ccdacbba84`
- **Liga FPD**: 65 fixtures parsed; 64 finished; 1 scheduled; snapshot `9738dd576a10`
- **Saudi Pro League**: 115 fixtures parsed; 109 finished; 6 scheduled; snapshot `5d45ad3aaa17`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `b2489ccb92d3`
- **EFL Championship**: 264 fixtures parsed; 252 finished; 12 scheduled; snapshot `16627408f000`
- **EFL League One**: 230 fixtures parsed; 221 finished; 9 scheduled; snapshot `472f91d64720`
- **EFL League Two**: 236 fixtures parsed; 226 finished; 10 scheduled; snapshot `7a111b554fae`
- **NBA**: 506 fixtures parsed; 491 finished; 15 scheduled; snapshot `395b69d49a6e`
- **NFL**: 241 fixtures parsed; 240 finished; 1 scheduled; snapshot `e5c02922bbd7`
- **NHL**: 653 fixtures parsed; 636 finished; 17 scheduled; snapshot `9ee55aa3908d`
- Newcastle United – Nottingham Forest (English Premier League): freeze cutoff passed (60 minutes before kickoff); no new pick
- Manchester United – Sunderland (English Premier League): freeze cutoff passed (60 minutes before kickoff); no new pick
- Aston Villa – Liverpool (English Premier League): freeze cutoff passed (60 minutes before kickoff); no new pick
- Leeds United – Everton (English Premier League): freeze opens 12 hours before kickoff (2027-01-01 10:00 SAST); not frozen yet
- Hibernian – St Mirren (SPFL Premiership): freeze cutoff passed (60 minutes before kickoff); no new pick
- Aberdeen – Motherwell (SPFL Premiership): freeze cutoff passed (60 minutes before kickoff); no new pick
- Central Coast Mariners FC – Melbourne City FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-30 22:00 SAST); not frozen yet
- Auckland FC – Adelaide United FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 18:00 SAST); not frozen yet
- Western Sydney Wanderers FC – Macarthur FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 22:00 SAST); not frozen yet
- Central Coast Mariners – Melbourne City (A-League Women): no market clears its probability, baseline-edge and evidence gates
- Newcastle Jets  – Wellington Phoenix (A-League Women): freeze opens 12 hours before kickoff (2026-12-31 20:00 SAST); not frozen yet
- Al Ettifaq – Al Fayha (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 03:10 SAST); not frozen yet
- Al Kholood – Al Hazem (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 05:10 SAST); not frozen yet
- Al Ittihad – Al Taawoun (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 07:00 SAST); not frozen yet
- Abha – Al Fateh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 02:50 SAST); not frozen yet
- Neom SC – Al Ahli (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 04:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Felgueiras 1932 – Estrela (Taca de Portugal): freeze opens 12 hours before kickoff (2026-12-31 01:00 SAST); not frozen yet
- Millwall – Wolverhampton Wanderers (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 02:30 SAST); not frozen yet
- Swansea City – Charlton Athletic (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Southampton – Cardiff City (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Norwich City – Lincoln City (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Middlesbrough – Preston North End (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Derby County – Blackburn Rovers (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Bristol City – West Ham United (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Birmingham City – Portsmouth (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Watford – Queens Park Rangers (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- West Bromwich Albion – Stoke City (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Wrexham – Bolton Wanderers (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Burnley – Sheffield United (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 07:30 SAST); not frozen yet
- Wycombe Wanderers – Leicester City (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Wigan Athletic – Bradford City (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Sheffield Wednesday – Huddersfield Town (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Reading – Milton Keynes Dons (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Leyton Orient – Oxford United (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Bromley – Stevenage (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Blackpool – Doncaster Rovers (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Barnsley – Notts County (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- AFC Wimbledon – Peterborough United (EFL League One): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- York City – Salford City (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Walsall – Cheltenham Town (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Swindon Town – Crawley Town (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Rochdale – Chesterfield (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Port Vale – Fleetwood Town (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Newport County – Barnet (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Grimsby Town – Tranmere Rovers (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Crewe Alexandra – Oldham Athletic (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Colchester United – Rotherham United (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Accrington Stanley – Shrewsbury Town (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Charlotte Hornets – Orlando Magic (NBA): not scheduled: finished
- … 41 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 84 · won 53 · lost 18 · pending/held 13 · void 0.
Live accuracy basis: settled frozen picks only (71 settled, 20 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- soccer:1x2: active | 751 fixtures, 2253 selection-outcome observations | frozen 0, walk-forward 2253 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 5/42 (11.9% observed), mean raw 13.9%, gap -2.0 pp → 11.5% (+1.5 pp; obs rank 7, adj rank 7); 20% 174/739 (23.5% observed), mean raw 20.7%, gap +2.8 pp → 23.5% (+3.5 pp; obs rank 6, adj rank 6); 30% 179/660 (27.1% observed), mean raw 29.2%, gap -2.1 pp → 27.2% (-2.8 pp; obs rank 5, adj rank 5)
-   Bands: 40% 137/332 (41.3% observed), mean raw 39.6%, gap +1.7 pp → 41.2% (+1.2 pp; obs rank 4, adj rank 4); 50% 119/234 (50.9% observed), mean raw 50.0%, gap +0.9 pp → 50.8% (+0.8 pp; obs rank 3, adj rank 3); 60% 117/210 (55.7% observed), mean raw 60.5%, gap -4.8 pp → 55.9% (-4.1 pp; obs rank 1, adj rank 2); 70% 20/36 (55.6% observed), mean raw 65.8%, gap -10.3 pp → 58.7% (-11.3 pp; obs rank 2, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 10.3 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-11.6 pp); < adjusted (-12.0 pp); 20% < 30% observed (-3.6 pp); < adjusted (-3.7 pp); 30% < 40% observed (-14.1 pp); < adjusted (-14.1 pp)
-   Adjacent ranks: 40% < 50% observed (-9.6 pp); < adjusted (-9.6 pp); 50% < 60% observed (-4.9 pp); < adjusted (-5.1 pp); 60% > 70% observed (+0.2 pp); < adjusted (-2.8 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 60% 55.7% > 70% 55.6% (+0.2 pp; adjusted 55.9% vs 58.7%)
- soccer:double_chance: active | 752 fixtures, 2254 selection-outcome observations | frozen 3, walk-forward 2251
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 16/36 (44.4% observed), mean raw 34.2%, gap +10.3 pp → 41.3% (+11.3 pp; obs rank 6, adj rank 7)
-   Bands: 40% 93/210 (44.3% observed), mean raw 39.5%, gap +4.8 pp → 44.1% (+4.1 pp; obs rank 7, adj rank 6); 50% 115/234 (49.1% observed), mean raw 50.0%, gap -0.9 pp → 49.2% (-0.8 pp; obs rank 5, adj rank 5); 60% 195/332 (58.7% observed), mean raw 60.4%, gap -1.7 pp → 58.8% (-1.2 pp; obs rank 4, adj rank 4); 70% 481/660 (72.9% observed), mean raw 70.8%, gap +2.1 pp → 72.8% (+2.8 pp; obs rank 3, adj rank 3)
-   Bands: 80% 567/741 (76.5% observed), mean raw 79.3%, gap -2.8 pp → 76.6% (-3.4 pp; obs rank 2, adj rank 2); 90% 36/41 (87.8% observed), mean raw 86.1%, gap +1.7 pp → 88.2% (-1.8 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 10.3 pp | supported bands: 7/11.
-   Adjacent ranks: 30% > 40% observed (+0.2 pp); < adjusted (-2.8 pp); 40% < 50% observed (-4.9 pp); < adjusted (-5.1 pp); 50% < 60% observed (-9.6 pp); < adjusted (-9.6 pp)
-   Adjacent ranks: 60% < 70% observed (-14.1 pp); < adjusted (-14.1 pp); 70% < 80% observed (-3.6 pp); < adjusted (-3.7 pp); 80% < 90% observed (-11.3 pp); < adjusted (-11.7 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 30% 44.4% > 40% 44.3% (+0.2 pp; adjusted 41.3% vs 44.1%)
- soccer:over25: active | 752 fixtures, 1503 selection-outcome observations | frozen 5, walk-forward 1498
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/6 (16.7% observed), mean raw 23.3%, gap -6.6 pp; raw (insufficient band evidence); 30% 65/170 (38.2% observed), mean raw 32.2%, gap +6.0 pp → 37.8% (+7.8 pp; obs rank 5, adj rank 5)
-   Bands: 40% 180/371 (48.5% observed), mean raw 40.3%, gap +8.3 pp → 48.3% (+8.3 pp; obs rank 4, adj rank 4); 50% 204/408 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 191/372 (51.3% observed), mean raw 59.8%, gap -8.4 pp → 51.6% (-8.4 pp; obs rank 2, adj rank 2); 70% 106/170 (62.4% observed), mean raw 67.8%, gap -5.5 pp → 62.8% (-7.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% 5/6 (83.3% observed), mean raw 76.7%, gap +6.6 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.5 pp | max direct-band gap: 8.4 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-10.3 pp); < adjusted (-10.5 pp); 40% < 50% observed (-1.5 pp); < adjusted (-1.7 pp); 50% < 60% observed (-1.3 pp); < adjusted (-1.6 pp)
-   Adjacent ranks: 60% < 70% observed (-11.0 pp); < adjusted (-11.2 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 752 fixtures, 1503 selection-outcome observations | frozen 2, walk-forward 1501
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 32/88 (36.4% observed), mean raw 32.5%, gap +3.8 pp → 35.7% (+5.7 pp; obs rank 5, adj rank 5)
-   Bands: 40% 180/384 (46.9% observed), mean raw 40.5%, gap +6.4 pp → 46.7% (+6.7 pp; obs rank 4, adj rank 4); 50% 279/558 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 204/385 (53.0% observed), mean raw 59.5%, gap -6.5 pp → 53.2% (-6.8 pp; obs rank 2, adj rank 2); 70% 56/88 (63.6% observed), mean raw 67.5%, gap -3.8 pp → 64.3% (-5.7 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.7 pp | max direct-band gap: 6.5 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-10.5 pp); < adjusted (-11.0 pp); 40% < 50% observed (-3.1 pp); < adjusted (-3.3 pp); 50% < 60% observed (-3.0 pp); < adjusted (-3.2 pp)
-   Adjacent ranks: 60% < 70% observed (-10.6 pp); < adjusted (-11.1 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 751 fixtures, 4506 selection-outcome observations | frozen 0, walk-forward 4506 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 21/259 (8.1% observed), mean raw 4.1%, gap +4.0 pp → 7.8% (+7.8 pp; obs rank 6, adj rank 6); 10% 212/1979 (10.7% observed), mean raw 9.9%, gap +0.8 pp → 10.7% (+0.7 pp; obs rank 5, adj rank 5); 20% 286/1526 (18.7% observed), mean raw 19.4%, gap -0.6 pp → 18.8% (-1.2 pp; obs rank 4, adj rank 4); 30% 124/475 (26.1% observed), mean raw 28.6%, gap -2.5 pp → 26.2% (-3.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 70/183 (38.3% observed), mean raw 39.2%, gap -0.9 pp → 38.3% (-1.7 pp; obs rank 2, adj rank 2); 50% 36/82 (43.9% observed), mean raw 48.4%, gap -4.5 pp → 44.6% (-5.4 pp; obs rank 1, adj rank 1); 60% 2/2 (100.0% observed), mean raw 55.7%, gap +44.3 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 4.5 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.6 pp); < adjusted (-2.9 pp); 10% < 20% observed (-8.0 pp); < adjusted (-8.0 pp); 20% < 30% observed (-7.4 pp); < adjusted (-7.4 pp)
-   Adjacent ranks: 30% < 40% observed (-12.1 pp); < adjusted (-12.2 pp); 40% < 50% observed (-5.7 pp); < adjusted (-6.2 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 751 fixtures, 4506 selection-outcome observations | frozen 0, walk-forward 4506 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 13/244 (5.3% observed), mean raw 3.4%, gap +1.9 pp → 5.1% (+5.1 pp; obs rank 5, adj rank 5); 10% 165/1728 (9.5% observed), mean raw 10.1%, gap -0.5 pp → 9.6% (-0.4 pp; obs rank 4, adj rank 4); 20% 385/1825 (21.1% observed), mean raw 19.0%, gap +2.1 pp → 21.1% (+1.1 pp; obs rank 3, adj rank 3); 30% 138/564 (24.5% observed), mean raw 29.3%, gap -4.9 pp → 24.6% (-5.4 pp; obs rank 2, adj rank 2)
-   Bands: 40% 50/143 (35.0% observed), mean raw 38.4%, gap -3.5 pp → 35.3% (-4.7 pp; obs rank 1, adj rank 1); 50% 0/2 (0.0% observed), mean raw 45.8%, gap -45.8 pp; raw (insufficient band evidence); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.9 pp | max direct-band gap: 4.9 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-4.2 pp); < adjusted (-4.4 pp); 10% < 20% observed (-11.5 pp); < adjusted (-11.5 pp); 20% < 30% observed (-3.4 pp); < adjusted (-3.5 pp)
-   Adjacent ranks: 30% < 40% observed (-10.5 pp); < adjusted (-10.7 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 754 fixtures, 7513 selection-outcome observations | frozen 10, walk-forward 7503 | markets: 1x2 2253, over25 1503, btts 1503, double_chance 2254
-   Bands: 0% n=0; raw; 10% 5/42 (11.9% observed), mean raw 13.9%, gap -2.0 pp → 11.5% (+1.5 pp; obs rank 9, adj rank 9); 20% 175/745 (23.5% observed), mean raw 20.7%, gap +2.8 pp → 23.4% (+3.4 pp; obs rank 8, adj rank 8); 30% 292/954 (30.6% observed), mean raw 30.3%, gap +0.3 pp → 30.6% (+0.6 pp; obs rank 7, adj rank 7)
-   Bands: 40% 590/1297 (45.5% observed), mean raw 40.0%, gap +5.5 pp → 45.4% (+5.4 pp; obs rank 6, adj rank 6); 50% 717/1434 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 707/1299 (54.4% observed), mean raw 60.0%, gap -5.6 pp → 54.5% (-5.5 pp; obs rank 4, adj rank 4); 70% 663/954 (69.5% observed), mean raw 69.7%, gap -0.2 pp → 69.5% (-0.5 pp; obs rank 3, adj rank 3)
-   Bands: 80% 572/747 (76.6% observed), mean raw 79.3%, gap -2.7 pp → 76.6% (-3.4 pp; obs rank 2, adj rank 2); 90% 36/41 (87.8% observed), mean raw 86.1%, gap +1.7 pp → 88.2% (-1.8 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 5.6 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-11.6 pp); < adjusted (-11.9 pp); 20% < 30% observed (-7.1 pp); < adjusted (-7.2 pp); 30% < 40% observed (-14.9 pp); < adjusted (-14.8 pp)
-   Adjacent ranks: 40% < 50% observed (-4.5 pp); < adjusted (-4.6 pp); 50% < 60% observed (-4.4 pp); < adjusted (-4.5 pp); 60% < 70% observed (-15.1 pp); < adjusted (-15.0 pp)
-   Adjacent ranks: 70% < 80% observed (-7.1 pp); < adjusted (-7.1 pp); 80% < 90% observed (-11.2 pp); < adjusted (-11.6 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 411 fixtures, 815 selection-outcome observations | frozen 20, walk-forward 795
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/10 (10.0% observed), mean raw 23.1%, gap -13.1 pp → 15.0% (-5.0 pp; obs rank 7, adj rank 7); 30% 29/89 (32.6% observed), mean raw 30.9%, gap +1.6 pp → 32.3% (+2.3 pp; obs rank 6, adj rank 6)
-   Bands: 40% 69/184 (37.5% observed), mean raw 40.3%, gap -2.8 pp → 37.6% (-2.4 pp; obs rank 5, adj rank 5); 50% 121/242 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 120/188 (63.8% observed), mean raw 59.7%, gap +4.1 pp → 63.6% (+3.6 pp; obs rank 3, adj rank 3); 70% 59/89 (66.3% observed), mean raw 69.1%, gap -2.8 pp → 66.7% (-3.3 pp; obs rank 2, adj rank 2)
-   Bands: 80% 12/13 (92.3% observed), mean raw 76.9%, gap +15.4 pp → 87.0% (+7.0 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 15.4 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-22.6 pp); < adjusted (-17.3 pp); 30% < 40% observed (-4.9 pp); < adjusted (-5.3 pp); 40% < 50% observed (-12.5 pp); < adjusted (-12.4 pp)
-   Adjacent ranks: 50% < 60% observed (-13.8 pp); < adjusted (-13.6 pp); 60% < 70% observed (-2.5 pp); < adjusted (-3.0 pp); 70% < 80% observed (-26.0 pp); < adjusted (-20.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 404 fixtures, 1616 selection-outcome observations | frozen 0, walk-forward 1616 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 21/116 (18.1% observed), mean raw 1.0%, gap +17.1 pp → 16.7% (+16.7 pp; obs rank 6, adj rank 6); 10% 29/132 (22.0% observed), mean raw 10.0%, gap +11.9 pp → 21.1% (+11.1 pp; obs rank 4, adj rank 5); 20% 117/451 (25.9% observed), mean raw 20.9%, gap +5.0 pp → 25.8% (+5.8 pp; obs rank 2, adj rank 3); 30% 159/666 (23.9% observed), mean raw 29.6%, gap -5.8 pp → 24.0% (-6.0 pp; obs rank 3, adj rank 4)
-   Bands: 40% 75/235 (31.9% observed), mean raw 38.4%, gap -6.4 pp → 32.2% (-7.8 pp; obs rank 1, adj rank 1); 50% 3/16 (18.8% observed), mean raw 47.6%, gap -28.9 pp → 30.8% (-19.2 pp; obs rank 5, adj rank 2); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 7.2 pp | max direct-band gap: 28.9 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.9 pp); < adjusted (-4.5 pp); 10% < 20% observed (-4.0 pp); < adjusted (-4.7 pp); 20% > 30% observed (+2.1 pp); > adjusted (+1.8 pp)
-   Adjacent ranks: 30% < 40% observed (-8.0 pp); < adjusted (-8.3 pp); 40% > 50% observed (+13.2 pp); > adjusted (+1.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 10% 22.0% > 50% 18.8% (+3.2 pp; adjusted 21.1% vs 30.8%); 20% 25.9% > 30% 23.9% (+2.1 pp; adjusted 25.8% vs 24.0%); 20% 25.9% > 50% 18.8% (+7.2 pp; adjusted 25.8% vs 30.8%)
-   Observed rank inversions (all pairs): 30% 23.9% > 50% 18.8% (+5.1 pp; adjusted 24.0% vs 30.8%); 40% 31.9% > 50% 18.8% (+13.2 pp; adjusted 32.2% vs 30.8%)
- nfl:winner: active | 192 fixtures, 576 selection-outcome observations | frozen 1, walk-forward 575
-   Bands: 0% 2/192 (1.0% observed), mean raw 1.7%, gap -0.7 pp → 1.0% (+1.0 pp; obs rank 4, adj rank 4); 10% n=0; raw; 20% n=0; raw; 30% 0/6 (0.0% observed), mean raw 32.8%, gap -32.8 pp; raw (insufficient band evidence)
-   Bands: 40% 51/124 (41.1% observed), mean raw 40.8%, gap +0.4 pp → 41.0% (+1.0 pp; obs rank 3, adj rank 3); 50% 72/152 (47.4% observed), mean raw 50.0%, gap -2.7 pp → 47.5% (-2.5 pp; obs rank 2, adj rank 2); 60% 63/98 (64.3% observed), mean raw 58.7%, gap +5.6 pp → 63.9% (+3.9 pp; obs rank 1, adj rank 1); 70% 4/4 (100.0% observed), mean raw 66.3%, gap +33.7 pp; raw (insufficient band evidence)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 5.6 pp | supported bands: 4/11.
-   Adjacent ranks: 40% < 50% observed (-6.2 pp); < adjusted (-6.5 pp); 50% < 60% observed (-16.9 pp); < adjusted (-16.4 pp)
-   Pairwise comparisons: 6/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nfl:winner_total: active | 192 fixtures, 1152 selection-outcome observations | frozen 0, walk-forward 1152 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 5/434 (1.2% observed), mean raw 0.9%, gap +0.2 pp → 1.1% (+1.1 pp; obs rank 5, adj rank 5); 10% 17/86 (19.8% observed), mean raw 9.7%, gap +10.1 pp → 18.8% (+8.8 pp; obs rank 4, adj rank 4); 20% 53/189 (28.0% observed), mean raw 21.0%, gap +7.0 pp → 27.6% (+7.6 pp; obs rank 2, adj rank 2); 30% 88/350 (25.1% observed), mean raw 30.0%, gap -4.9 pp → 25.3% (-4.7 pp; obs rank 3, adj rank 3)
-   Bands: 40% 29/93 (31.2% observed), mean raw 37.5%, gap -6.3 pp → 32.0% (-8.0 pp; obs rank 1, adj rank 1); 50% n=0; raw; 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 4.0 pp | max direct-band gap: 10.1 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-18.6 pp); < adjusted (-17.6 pp); 10% < 20% observed (-8.3 pp); < adjusted (-8.9 pp); 20% > 30% observed (+2.9 pp); > adjusted (+2.4 pp)
-   Adjacent ranks: 30% < 40% observed (-6.0 pp); < adjusted (-6.8 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 20% 28.0% > 30% 25.1% (+2.9 pp; adjusted 27.6% vs 25.3%)
- nhl:winner: active | 541 fixtures, 1081 selection-outcome observations | frozen 3, walk-forward 1078
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 27/68 (39.7% observed), mean raw 32.0%, gap +7.7 pp → 38.5% (+8.5 pp; obs rank 5, adj rank 5)
-   Bands: 40% 122/292 (41.8% observed), mean raw 41.0%, gap +0.8 pp → 41.7% (+1.7 pp; obs rank 4, adj rank 4); 50% 178/356 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 170/292 (58.2% observed), mean raw 59.0%, gap -0.8 pp → 58.3% (-1.7 pp; obs rank 2, adj rank 2); 70% 41/69 (59.4% observed), mean raw 68.0%, gap -8.6 pp → 60.8% (-9.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 8.6 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-2.1 pp); < adjusted (-3.3 pp); 40% < 50% observed (-8.2 pp); < adjusted (-8.3 pp); 50% < 60% observed (-8.2 pp); < adjusted (-8.3 pp)
-   Adjacent ranks: 60% < 70% observed (-1.2 pp); < adjusted (-2.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 540 fixtures, 2160 selection-outcome observations | frozen 0, walk-forward 2160 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 38/216 (17.6% observed), mean raw 0.8%, gap +16.8 pp → 16.8% (+16.8 pp; obs rank 6, adj rank 6); 10% 53/265 (20.0% observed), mean raw 10.7%, gap +9.3 pp → 19.6% (+9.6 pp; obs rank 5, adj rank 5); 20% 105/492 (21.3% observed), mean raw 20.0%, gap +1.3 pp → 21.3% (+1.3 pp; obs rank 4, adj rank 4); 30% 178/655 (27.2% observed), mean raw 30.4%, gap -3.3 pp → 27.2% (-2.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 145/472 (30.7% observed), mean raw 38.7%, gap -8.0 pp → 30.9% (-9.1 pp; obs rank 2, adj rank 2); 50% 20/58 (34.5% observed), mean raw 48.5%, gap -14.0 pp → 36.8% (-13.2 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.5%, gap -5.5 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.2 pp | max direct-band gap: 16.8 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.4 pp); < adjusted (-2.8 pp); 10% < 20% observed (-1.3 pp); < adjusted (-1.7 pp); 20% < 30% observed (-5.8 pp); < adjusted (-5.9 pp)
-   Adjacent ranks: 30% < 40% observed (-3.5 pp); < adjusted (-3.7 pp); 40% < 50% observed (-3.8 pp); < adjusted (-5.9 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.

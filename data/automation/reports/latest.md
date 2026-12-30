# Sports automation report

Run: **2026-12-31 00:18 SAST** · auto · live · horizon 3 day(s)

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
- `data/PICKS_2027-01-02.txt`
- `data/PICKS_2026-12-27_TICKET.txt`
- `data/PICKS_2026-12-28_TICKET.txt`
- `data/PICKS_2026-12-29_TICKET.txt`
- `data/PICKS_2026-12-30_TICKET.txt`
- `data/PICKS_2026-12-31_TICKET.txt`
- `data/PICKS_2027-01-01_TICKET.txt`
- `data/PICKS_2027-01-02_TICKET.txt`

New picks freeze between 12 hours and 60 minutes before kickoff; existing decisions never rotate.

**6 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2026-12-31 02:00 | NBA | Detroit Pistons – New Orleans Pelicans | Match winner: Detroit Pistons | 77.8% | 50.5% | +27.3 pp | **⚪ PENDING** |
| 2026-12-31 02:30 | NBA | Toronto Raptors – Washington Wizards | Match winner: Toronto Raptors | 61.5% | 50.5% | +11.0 pp | **⚪ PENDING** |
| 2026-12-31 03:00 | NBA | Chicago Bulls – Boston Celtics | Match winner: Boston Celtics | 63.4% | 48.9% | +14.5 pp | **⚪ PENDING** |
| 2026-12-31 04:00 | Liga FPD | Cartaginés – Saprissa | Cartaginés or draw | 76.9% | 69.0% | +8.0 pp | **⚪ PENDING** |
| 2026-12-31 05:00 | NHL | Los Angeles Kings – Toronto Maple Leafs | Match winner: Los Angeles Kings | 60.7% | 52.7% | +7.9 pp | **⚪ PENDING** |
| 2026-12-31 10:00 | A-League Men | Central Coast Mariners FC – Melbourne City FC | Melbourne City FC or draw | 75.9% | 60.5% | +15.4 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| Coventry City – Brentford | **🟢 WON** | 1–3 | espn |
| Ipswich Town – Chelsea | **🟢 WON** | 0–4 | espn |
| Fulham – Arsenal | **🟢 WON** | 1–2 | espn |
| Crystal Palace – AFC Bournemouth | **🔴 LOST** | 0–2 | espn |
| Estoril – Alverca | **🟢 WON** | 1–1 | espn |
| St Johnstone – Heart of Midlothian | **🔴 LOST** | 0–0 | espn |
| Rangers – Dundee | **🟢 WON** | 3–0 | espn |
| Kilmarnock – Falkirk | **🔴 LOST** | 2–1 | espn |
| Dundee United – Celtic | **🟢 WON** | 1–2 | espn |

## Factor census (settled picks)

```
Sport:
  soccer: n=56 W40/L16 win 71.4% vs model 71.5% (delta -0.0pp)
  nba: n=20 W17/L3 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=3 W1/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=40 W33/L7 win 82.5% vs model 76.6% (delta +5.9pp)
  over25: n=5 W3/L2 (collecting — delta hidden until n≥30)
  winner: n=24 W19/L5 (collecting — delta hidden until n≥30)
Model probability:
  model <60%: n=12 W4/L8 (collecting — delta hidden until n≥30)
  model 60-70%: n=23 W17/L6 (collecting — delta hidden until n≥30)
  model 70-80%: n=40 W34/L6 win 85.0% vs model 75.8% (delta +9.2pp)
  model 80%+: n=5 W4/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=41 W29/L12 win 70.7% vs model 68.2% (delta +2.5pp)
  away: n=27 W25/L2 (collecting — delta hidden until n≥30)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=20 W10/L10 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=46 W38/L8 win 82.6% vs model 67.5% (delta +15.1pp)
  edge 20pp+: n=14 W11/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=48 W33/L15 win 68.8% vs model 68.5% (delta +0.3pp)
  calibration -2..+2pp: n=24 W18/L6 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=8 W8/L0 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=9 W9/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=1 W0/L1 (collecting — delta hidden until n≥30)
  model >10pp above price: n=4 W3/L1 (collecting — delta hidden until n≥30)
  unpriced: n=66 W47/L19 win 71.2% vs model 69.2% (delta +2.0pp)
Opponent table position (window):
  middle half: n=3 W2/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=3 W3/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Backed table position (window):
  top quartile: n=2 W2/L0 (collecting — delta hidden until n≥30)
  middle half: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Table-position gap:
  backed 5+ places higher: n=4 W4/L0 (collecting — delta hidden until n≥30)
  within 4 places: n=2 W1/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=3 W3/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=3 W2/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  -2..2: n=5 W4/L1 (collecting — delta hidden until n≥30)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=4 W3/L1 (collecting — delta hidden until n≥30)
  over 3: n=2 W2/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=5 W4/L1 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=1 W0/L1 (collecting — delta hidden until n≥30)
  last meeting drawn: n=1 W1/L0 (collecting — delta hidden until n≥30)
  never met in window: n=4 W4/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=25 W11/L14 (collecting (n=25))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=0 W0/L0 (collecting (n=0))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=0 W0/L0 (collecting (n=0))
Rest stamp coverage: 0/80 settled picks carry rest_days (0%)
```


## Coverage / no prediction

Discovered **23** ESPN leagues; selected **23**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **Liga FPD**: 65 fixtures parsed; 64 finished; 1 scheduled; snapshot `2d74e50ab286`
- **A-League Men**: 57 fixtures parsed; 52 finished; 5 scheduled; snapshot `bfe5c53d383a`
- **A-League Women**: 47 fixtures parsed; 42 finished; 5 scheduled; snapshot `6d2d521edb12`
- **Saudi Pro League**: 117 fixtures parsed; 108 finished; 9 scheduled; snapshot `f3c466980bee`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `5ae8f961eac7`
- **English Premier League**: 168 fixtures parsed; 160 finished; 8 scheduled; snapshot `97e2bc90a06d`
- **EFL Championship**: 256 fixtures parsed; 244 finished; 12 scheduled; snapshot `d27f59025a9c`
- **EFL League One**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `4ea78b02a68c`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `0bc5b0023df5`
- **LALIGA**: 146 fixtures parsed; 142 finished; 4 scheduled; snapshot `f5301da34225`
- **Serie A**: 145 fixtures parsed; 140 finished; 5 scheduled; snapshot `91e188072c99`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `0fe36a624b41`
- **Ligue 1**: 113 fixtures parsed; 108 finished; 5 scheduled; snapshot `5deccd31158a`
- **SPFL Premiership**: 108 fixtures parsed; 104 finished; 4 scheduled; snapshot `eb94142c7e95`
- **Liga Portugal**: 109 fixtures parsed; 108 finished; 1 scheduled; snapshot `16e6b3f6ab28`
- **LALIGA 2**: 180 fixtures parsed; 176 finished; 4 scheduled; snapshot `09bbb055e3bb`
- **Ligue 2**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `a7ce09a4bbc8`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `ab3fa44fce22`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `5a907629390b`
- **Indian Football League**: 42 fixtures parsed; 41 finished; 1 scheduled; snapshot `40deb8bac2e6`
- **NBA**: 513 fixtures parsed; 491 finished; 22 scheduled; snapshot `67d399472d91`
- **NFL**: 242 fixtures parsed; 240 finished; 2 scheduled; snapshot `9d47cda2f1b2`
- **NHL**: 655 fixtures parsed; 636 finished; 19 scheduled; snapshot `2f99f37b4122`
- Auckland FC – Adelaide United FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 18:00 SAST); not frozen yet
- Western Sydney Wanderers FC – Macarthur FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 22:00 SAST); not frozen yet
- Wellington Phoenix – Newcastle Jets (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 18:00 SAST); not frozen yet
- Sydney FC – Brisbane Roar FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 22:40 SAST); not frozen yet
- Central Coast Mariners – Melbourne City (A-League Women): no market clears its probability, baseline-edge and evidence gates
- Newcastle Jets  – Wellington Phoenix (A-League Women): freeze opens 12 hours before kickoff (2026-12-31 20:00 SAST); not frozen yet
- Sydney FC  – Brisbane Roar (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 19:50 SAST); not frozen yet
- Canberra United  – Melbourne Victory  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 20:00 SAST); not frozen yet
- Western Sydney  – Adelaide United  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 21:00 SAST); not frozen yet
- Al Ettifaq – Al Fayha (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 03:10 SAST); not frozen yet
- Al Kholood – Al Hazem (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 05:10 SAST); not frozen yet
- Al Ittihad – Al Taawoun (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 07:00 SAST); not frozen yet
- Abha – Al Fateh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 02:50 SAST); not frozen yet
- Neom SC – Al Ahli (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 04:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Al Faisaly – Al Riyadh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 03:30 SAST); not frozen yet
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
- Felgueiras 1932 – Estrela (Taca de Portugal): freeze opens 12 hours before kickoff (2026-12-31 01:00 SAST); not frozen yet
- Leeds United – Everton (English Premier League): freeze opens 12 hours before kickoff (2027-01-01 10:00 SAST); not frozen yet
- Brighton & Hove Albion – Manchester United (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 02:30 SAST); not frozen yet
- Sunderland – Hull City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Nottingham Forest – Fulham (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Liverpool – Coventry City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Brentford – Crystal Palace (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Arsenal – Ipswich Town (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- AFC Bournemouth – Aston Villa (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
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
- Stockport County – Burton Albion (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Plymouth Argyle – Luton Town (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- … 100 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 86 · won 59 · lost 21 · pending/held 6 · void 0.
Live accuracy basis: settled frozen picks only (80 settled, 29 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections.
- soccer:1x2: active | 1294 fixtures, 3882 selection-outcome observations | frozen 0, walk-forward 3882 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 12/68 (17.6% observed), mean raw 14.1%, gap +3.6 pp → 16.7% (+6.7 pp; obs rank 7, adj rank 7); 20% 293/1379 (21.2% observed), mean raw 20.5%, gap +0.7 pp → 21.2% (+1.2 pp; obs rank 6, adj rank 6); 30% 287/1015 (28.3% observed), mean raw 29.2%, gap -0.9 pp → 28.3% (-1.7 pp; obs rank 5, adj rank 5)
-   Bands: 40% 222/552 (40.2% observed), mean raw 39.6%, gap +0.6 pp → 40.2% (+0.2 pp; obs rank 4, adj rank 4); 50% 204/395 (51.6% observed), mean raw 49.7%, gap +1.9 pp → 51.6% (+1.6 pp; obs rank 3, adj rank 3); 60% 225/391 (57.5% observed), mean raw 60.3%, gap -2.7 pp → 57.6% (-2.4 pp; obs rank 2, adj rank 2); 70% 51/82 (62.2% observed), mean raw 66.3%, gap -4.1 pp → 63.0% (-7.0 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 4.1 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-3.6 pp); < adjusted (-4.6 pp); 20% < 30% observed (-7.0 pp); < adjusted (-7.1 pp); 30% < 40% observed (-11.9 pp); < adjusted (-11.9 pp)
-   Adjacent ranks: 40% < 50% observed (-11.4 pp); < adjusted (-11.4 pp); 50% < 60% observed (-5.9 pp); < adjusted (-6.0 pp); 60% < 70% observed (-4.7 pp); < adjusted (-5.4 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1300 fixtures, 3888 selection-outcome observations | frozen 9, walk-forward 3879
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 31/82 (37.8% observed), mean raw 33.7%, gap +4.1 pp → 37.0% (+7.0 pp; obs rank 7, adj rank 7)
-   Bands: 40% 166/391 (42.5% observed), mean raw 39.7%, gap +2.7 pp → 42.4% (+2.4 pp; obs rank 6, adj rank 6); 50% 191/395 (48.4% observed), mean raw 50.3%, gap -1.9 pp → 48.4% (-1.6 pp; obs rank 5, adj rank 5); 60% 330/552 (59.8% observed), mean raw 60.4%, gap -0.6 pp → 59.8% (-0.2 pp; obs rank 4, adj rank 4); 70% 728/1016 (71.7% observed), mean raw 70.8%, gap +0.8 pp → 71.6% (+1.6 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1092/1385 (78.8% observed), mean raw 79.5%, gap -0.6 pp → 78.9% (-1.1 pp; obs rank 2, adj rank 2); 90% 55/67 (82.1% observed), mean raw 85.9%, gap -3.8 pp → 83.1% (-6.9 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 4.1 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-4.7 pp); < adjusted (-5.4 pp); 40% < 50% observed (-5.9 pp); < adjusted (-6.0 pp); 50% < 60% observed (-11.4 pp); < adjusted (-11.4 pp)
-   Adjacent ranks: 60% < 70% observed (-11.9 pp); < adjusted (-11.9 pp); 70% < 80% observed (-7.2 pp); < adjusted (-7.2 pp); 80% < 90% observed (-3.2 pp); < adjusted (-4.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1294 fixtures, 2588 selection-outcome observations | frozen 5, walk-forward 2583
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 6/20 (30.0% observed), mean raw 23.5%, gap +6.5 pp → 26.7% (+6.7 pp; obs rank 7, adj rank 7); 30% 103/303 (34.0% observed), mean raw 31.6%, gap +2.4 pp → 33.9% (+3.9 pp; obs rank 6, adj rank 6)
-   Bands: 40% 309/644 (48.0% observed), mean raw 40.0%, gap +7.9 pp → 47.9% (+7.9 pp; obs rank 5, adj rank 5); 50% 327/654 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 335/645 (51.9% observed), mean raw 60.0%, gap -8.0 pp → 52.1% (-7.9 pp; obs rank 3, adj rank 3); 70% 201/303 (66.3% observed), mean raw 68.4%, gap -2.1 pp → 66.5% (-3.5 pp; obs rank 2, adj rank 2)
-   Bands: 80% 13/19 (68.4% observed), mean raw 76.6%, gap -8.2 pp → 72.4% (-7.6 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 4.6 pp | max direct-band gap: 8.2 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-4.0 pp); < adjusted (-7.2 pp); 30% < 40% observed (-14.0 pp); < adjusted (-14.0 pp); 40% < 50% observed (-2.0 pp); < adjusted (-2.1 pp)
-   Adjacent ranks: 50% < 60% observed (-1.9 pp); < adjusted (-2.1 pp); 60% < 70% observed (-14.4 pp); < adjusted (-14.4 pp); 70% < 80% observed (-2.1 pp); < adjusted (-6.0 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 1295 fixtures, 2589 selection-outcome observations | frozen 3, walk-forward 2586
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 75/195 (38.5% observed), mean raw 32.2%, gap +6.3 pp → 38.0% (+8.0 pp; obs rank 5, adj rank 5)
-   Bands: 40% 292/650 (44.9% observed), mean raw 40.4%, gap +4.5 pp → 44.8% (+4.8 pp; obs rank 4, adj rank 4); 50% 449/898 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 358/650 (55.1% observed), mean raw 59.6%, gap -4.5 pp → 55.2% (-4.8 pp; obs rank 2, adj rank 2); 70% 120/196 (61.2% observed), mean raw 67.8%, gap -6.6 pp → 61.7% (-8.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.2 pp | max direct-band gap: 6.6 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-6.5 pp); < adjusted (-6.8 pp); 40% < 50% observed (-5.1 pp); < adjusted (-5.2 pp); 50% < 60% observed (-5.1 pp); < adjusted (-5.2 pp)
-   Adjacent ranks: 60% < 70% observed (-6.1 pp); < adjusted (-6.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1296 fixtures, 7766 selection-outcome observations | frozen 2, walk-forward 7764
-   Bands: 0% 29/431 (6.7% observed), mean raw 4.0%, gap +2.7 pp → 6.6% (+6.6 pp; obs rank 7, adj rank 7); 10% 381/3569 (10.7% observed), mean raw 10.0%, gap +0.7 pp → 10.7% (+0.7 pp; obs rank 6, adj rank 6); 20% 438/2459 (17.8% observed), mean raw 19.4%, gap -1.5 pp → 17.8% (-2.2 pp; obs rank 5, adj rank 5); 30% 234/804 (29.1% observed), mean raw 28.9%, gap +0.2 pp → 29.1% (-0.9 pp; obs rank 4, adj rank 4)
-   Bands: 40% 133/338 (39.3% observed), mean raw 39.5%, gap -0.2 pp → 39.4% (-0.6 pp; obs rank 3, adj rank 3); 50% 73/155 (47.1% observed), mean raw 48.6%, gap -1.5 pp → 47.3% (-2.7 pp; obs rank 2, adj rank 2); 60% 7/10 (70.0% observed), mean raw 56.4%, gap +13.6 pp → 65.0% (+5.0 pp; obs rank 1, adj rank 1); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 13.6 pp | supported bands: 7/11.
-   Adjacent ranks: 0% < 10% observed (-3.9 pp); < adjusted (-4.1 pp); 10% < 20% observed (-7.1 pp); < adjusted (-7.1 pp); 20% < 30% observed (-11.3 pp); < adjusted (-11.3 pp)
-   Adjacent ranks: 30% < 40% observed (-10.2 pp); < adjusted (-10.3 pp); 40% < 50% observed (-7.7 pp); < adjusted (-7.9 pp); 50% < 60% observed (-22.9 pp); < adjusted (-17.7 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 1294 fixtures, 7764 selection-outcome observations | frozen 0, walk-forward 7764 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 18/530 (3.4% observed), mean raw 3.3%, gap +0.1 pp → 3.3% (+3.3 pp; obs rank 6, adj rank 6); 10% 299/2920 (10.2% observed), mean raw 10.2%, gap +0.0 pp → 10.2% (+0.2 pp; obs rank 5, adj rank 5); 20% 613/3013 (20.3% observed), mean raw 19.0%, gap +1.4 pp → 20.3% (+0.3 pp; obs rank 4, adj rank 4); 30% 266/1015 (26.2% observed), mean raw 29.2%, gap -2.9 pp → 26.2% (-3.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 92/274 (33.6% observed), mean raw 38.2%, gap -4.6 pp → 33.8% (-6.2 pp; obs rank 2, adj rank 2); 50% 6/12 (50.0% observed), mean raw 46.4%, gap +3.6 pp → 50.0% (+0.0 pp; obs rank 1, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-6.8 pp); < adjusted (-6.9 pp); 10% < 20% observed (-10.1 pp); < adjusted (-10.1 pp); 20% < 30% observed (-5.9 pp); < adjusted (-5.9 pp)
-   Adjacent ranks: 30% < 40% observed (-7.4 pp); < adjusted (-7.6 pp); 40% < 50% observed (-16.4 pp); < adjusted (-16.2 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 1301 fixtures, 12947 selection-outcome observations | frozen 17, walk-forward 12930 | markets: 1x2 3882, over25 2588, btts 2589, double_chance 3888
-   Bands: 0% n=0; raw; 10% 12/68 (17.6% observed), mean raw 14.1%, gap +3.6 pp → 16.7% (+6.7 pp; obs rank 9, adj rank 9); 20% 299/1399 (21.4% observed), mean raw 20.6%, gap +0.8 pp → 21.4% (+1.4 pp; obs rank 8, adj rank 8); 30% 496/1595 (31.1% observed), mean raw 30.3%, gap +0.8 pp → 31.1% (+1.1 pp; obs rank 7, adj rank 7)
-   Bands: 40% 989/2237 (44.2% observed), mean raw 40.0%, gap +4.2 pp → 44.2% (+4.2 pp; obs rank 6, adj rank 6); 50% 1171/2342 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1248/2238 (55.8% observed), mean raw 60.0%, gap -4.2 pp → 55.8% (-4.2 pp; obs rank 4, adj rank 4); 70% 1100/1597 (68.9% observed), mean raw 69.8%, gap -0.9 pp → 68.9% (-1.1 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1105/1404 (78.7% observed), mean raw 79.5%, gap -0.7 pp → 78.7% (-1.3 pp; obs rank 2, adj rank 2); 90% 55/67 (82.1% observed), mean raw 85.9%, gap -3.8 pp → 83.1% (-6.9 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.9 pp | max direct-band gap: 4.2 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-3.7 pp); < adjusted (-4.7 pp); 20% < 30% observed (-9.7 pp); < adjusted (-9.7 pp); 30% < 40% observed (-13.1 pp); < adjusted (-13.1 pp)
-   Adjacent ranks: 40% < 50% observed (-5.8 pp); < adjusted (-5.8 pp); 50% < 60% observed (-5.8 pp); < adjusted (-5.8 pp); 60% < 70% observed (-13.1 pp); < adjusted (-13.1 pp)
-   Adjacent ranks: 70% < 80% observed (-9.8 pp); < adjusted (-9.8 pp); 80% < 90% observed (-3.4 pp); < adjusted (-4.4 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 413 fixtures, 826 selection-outcome observations | frozen 20, walk-forward 806
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/11 (9.1% observed), mean raw 23.1%, gap -14.1 pp → 14.3% (-5.7 pp; obs rank 7, adj rank 7); 30% 29/90 (32.2% observed), mean raw 30.9%, gap +1.3 pp → 32.0% (+2.0 pp; obs rank 6, adj rank 6)
-   Bands: 40% 69/190 (36.3% observed), mean raw 40.3%, gap -4.0 pp → 36.5% (-3.5 pp; obs rank 5, adj rank 5); 50% 122/244 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 121/189 (64.0% observed), mean raw 59.7%, gap +4.3 pp → 63.8% (+3.8 pp; obs rank 3, adj rank 3); 70% 59/89 (66.3% observed), mean raw 69.1%, gap -2.8 pp → 66.7% (-3.3 pp; obs rank 2, adj rank 2)
-   Bands: 80% 12/13 (92.3% observed), mean raw 76.9%, gap +15.4 pp → 87.0% (+7.0 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.8 pp | max direct-band gap: 15.4 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-23.1 pp); < adjusted (-17.7 pp); 30% < 40% observed (-4.1 pp); < adjusted (-4.5 pp); 40% < 50% observed (-13.7 pp); < adjusted (-13.5 pp)
-   Adjacent ranks: 50% < 60% observed (-14.0 pp); < adjusted (-13.8 pp); 60% < 70% observed (-2.3 pp); < adjusted (-2.8 pp); 70% < 80% observed (-26.0 pp); < adjusted (-20.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 413 fixtures, 1652 selection-outcome observations | frozen 0, walk-forward 1652 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 21/120 (17.5% observed), mean raw 1.0%, gap +16.5 pp → 16.2% (+16.2 pp; obs rank 6, adj rank 6); 10% 29/135 (21.5% observed), mean raw 10.1%, gap +11.4 pp → 20.7% (+10.7 pp; obs rank 5, adj rank 5); 20% 119/461 (25.8% observed), mean raw 20.9%, gap +4.9 pp → 25.7% (+5.7 pp; obs rank 2, adj rank 3); 30% 162/676 (24.0% observed), mean raw 29.6%, gap -5.7 pp → 24.1% (-5.9 pp; obs rank 3, adj rank 4)
-   Bands: 40% 78/243 (32.1% observed), mean raw 38.4%, gap -6.3 pp → 32.4% (-7.6 pp; obs rank 1, adj rank 2); 50% 4/17 (23.5% observed), mean raw 47.7%, gap -24.1 pp → 33.3% (-16.7 pp; obs rank 4, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 7.0 pp | max direct-band gap: 24.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-4.0 pp); < adjusted (-4.5 pp); 10% < 20% observed (-4.3 pp); < adjusted (-5.0 pp); 20% > 30% observed (+1.8 pp); > adjusted (+1.6 pp)
-   Adjacent ranks: 30% < 40% observed (-8.1 pp); < adjusted (-8.4 pp); 40% > 50% observed (+8.6 pp); < adjusted (-0.9 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 20% 25.8% > 30% 24.0% (+1.8 pp; adjusted 25.7% vs 24.1%); 20% 25.8% > 50% 23.5% (+2.3 pp; adjusted 25.7% vs 33.3%); 30% 24.0% > 50% 23.5% (+0.4 pp; adjusted 24.1% vs 33.3%)
-   Observed rank inversions (all pairs): 40% 32.1% > 50% 23.5% (+8.6 pp; adjusted 32.4% vs 33.3%)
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
- nhl:winner: active | 551 fixtures, 1102 selection-outcome observations | frozen 3, walk-forward 1099
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 28/69 (40.6% observed), mean raw 32.0%, gap +8.6 pp → 39.2% (+9.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 123/297 (41.4% observed), mean raw 41.0%, gap +0.5 pp → 41.4% (+1.4 pp; obs rank 4, adj rank 4); 50% 183/366 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 174/297 (58.6% observed), mean raw 59.0%, gap -0.5 pp → 58.6% (-1.4 pp; obs rank 2, adj rank 2); 70% 41/69 (59.4% observed), mean raw 68.0%, gap -8.6 pp → 60.8% (-9.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.4 pp | max direct-band gap: 8.6 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-0.8 pp); < adjusted (-2.1 pp); 40% < 50% observed (-8.6 pp); < adjusted (-8.6 pp); 50% < 60% observed (-8.6 pp); < adjusted (-8.6 pp)
-   Adjacent ranks: 60% < 70% observed (-0.8 pp); < adjusted (-2.1 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 551 fixtures, 2204 selection-outcome observations | frozen 0, walk-forward 2204 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 38/218 (17.4% observed), mean raw 0.8%, gap +16.6 pp → 16.7% (+16.7 pp; obs rank 6, adj rank 6); 10% 53/273 (19.4% observed), mean raw 10.8%, gap +8.6 pp → 19.1% (+9.1 pp; obs rank 5, adj rank 5); 20% 107/503 (21.3% observed), mean raw 20.1%, gap +1.2 pp → 21.2% (+1.2 pp; obs rank 4, adj rank 4); 30% 184/671 (27.4% observed), mean raw 30.5%, gap -3.0 pp → 27.5% (-2.5 pp; obs rank 3, adj rank 3)
-   Bands: 40% 148/479 (30.9% observed), mean raw 38.7%, gap -7.8 pp → 31.1% (-8.9 pp; obs rank 2, adj rank 2); 50% 20/58 (34.5% observed), mean raw 48.5%, gap -14.0 pp → 36.8% (-13.2 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.5%, gap -5.5 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.0 pp | max direct-band gap: 16.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.0 pp); < adjusted (-2.4 pp); 10% < 20% observed (-1.9 pp); < adjusted (-2.2 pp); 20% < 30% observed (-6.1 pp); < adjusted (-6.2 pp)
-   Adjacent ranks: 30% < 40% observed (-3.5 pp); < adjusted (-3.6 pp); 40% < 50% observed (-3.6 pp); < adjusted (-5.7 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.

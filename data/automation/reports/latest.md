# Sports automation report

Run: **2026-12-31 16:17 SAST** · auto · live · horizon 3 day(s)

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

**10 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2026-12-31 17:10 | Saudi Pro League | Al Kholood – Al Hazem | Over 2.5 goals (3 or more) | 67.1% | 59.9% | +7.2 pp | **⚪ PENDING** |
| 2026-12-31 19:00 | Saudi Pro League | Al Ittihad – Al Taawoun | Al Ittihad or draw | 83.6% | 69.3% | +14.3 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Atlanta Hawks – Milwaukee Bucks | Match winner: Atlanta Hawks | 78.0% | 51.1% | +26.9 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Cleveland Cavaliers – LA Clippers | Match winner: Cleveland Cavaliers | 69.6% | 51.1% | +18.4 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Indiana Pacers – Orlando Magic | Match winner: Indiana Pacers | 61.4% | 51.1% | +10.2 pp | **⚪ PENDING** |
| 2026-12-31 23:00 | NBA | Minnesota Timberwolves – Denver Nuggets | Match winner: Minnesota Timberwolves | 60.0% | 51.1% | +8.9 pp | **⚪ PENDING** |
| 2027-01-01 03:00 | NBA | New Orleans Pelicans – Los Angeles Lakers | Match winner: Los Angeles Lakers | 66.5% | 48.9% | +17.6 pp | **⚪ PENDING** |
| 2027-01-01 03:00 | NBA | Oklahoma City Thunder – Miami Heat | Match winner: Oklahoma City Thunder | 64.1% | 51.1% | +13.0 pp | **⚪ PENDING** |
| 2027-01-01 03:15 | NFL | Cincinnati Bengals – Baltimore Ravens | Match winner: Cincinnati Bengals | 61.5% | 50.9% | +10.5 pp | **⚪ PENDING** |
| 2027-01-01 04:00 | NBA | Phoenix Suns – New York Knicks | Match winner: Phoenix Suns | 64.1% | 51.1% | +12.9 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| Al Ettifaq – Al Fayha | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=58 W42/L16 win 72.4% vs model 71.6% (delta +0.8pp)
  nba: n=23 W20/L3 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=4 W2/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=42 W35/L7 win 83.3% vs model 76.5% (delta +6.8pp)
  over25: n=5 W3/L2 (collecting — delta hidden until n≥30)
  winner: n=28 W23/L5 (collecting — delta hidden until n≥30)
Model probability:
  model <60%: n=12 W4/L8 (collecting — delta hidden until n≥30)
  model 60-70%: n=26 W20/L6 (collecting — delta hidden until n≥30)
  model 70-80%: n=43 W37/L6 win 86.1% vs model 75.9% (delta +10.1pp)
  model 80%+: n=5 W4/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=45 W33/L12 win 73.3% vs model 68.3% (delta +5.0pp)
  away: n=29 W27/L2 (collecting — delta hidden until n≥30)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=22 W12/L10 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=49 W41/L8 win 83.7% vs model 67.5% (delta +16.2pp)
  edge 20pp+: n=15 W12/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=50 W35/L15 win 70.0% vs model 68.5% (delta +1.5pp)
  calibration -2..+2pp: n=25 W19/L6 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=11 W11/L0 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=14 W14/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=1 W0/L1 (collecting — delta hidden until n≥30)
  model >10pp above price: n=4 W3/L1 (collecting — delta hidden until n≥30)
  unpriced: n=67 W48/L19 win 71.6% vs model 69.3% (delta +2.3pp)
Opponent table position (window):
  middle half: n=4 W3/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=8 W8/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Backed table position (window):
  top quartile: n=4 W4/L0 (collecting — delta hidden until n≥30)
  middle half: n=7 W6/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Table-position gap:
  backed 5+ places higher: n=8 W8/L0 (collecting — delta hidden until n≥30)
  within 4 places: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=7 W7/L0 (collecting — delta hidden until n≥30)
  both in bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  under -2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  -2..2: n=10 W9/L1 (collecting — delta hidden until n≥30)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=8 W7/L1 (collecting — delta hidden until n≥30)
  over 3: n=4 W4/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=11 W10/L1 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=5 W4/L1 (collecting — delta hidden until n≥30)
  opponent won last meeting: n=1 W1/L0 (collecting — delta hidden until n≥30)
  last meeting drawn: n=1 W1/L0 (collecting — delta hidden until n≥30)
  never met in window: n=5 W5/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=26 W12/L14 (collecting (n=26))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=0 W0/L0 (collecting (n=0))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=2 W2/L0 (collecting (n=2))
Rest stamp coverage: 2/86 settled picks carry rest_days (2%)
```


## Coverage / no prediction

Discovered **23** ESPN leagues; selected **23**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **Liga FPD**: 65 fixtures parsed; 65 finished; 0 scheduled; snapshot `45f67c39eaa1`
- **A-League Men**: 57 fixtures parsed; 53 finished; 4 scheduled; snapshot `bc62828c37e0`
- **A-League Women**: 47 fixtures parsed; 43 finished; 4 scheduled; snapshot `c42c5679eae1`
- **Saudi Pro League**: 117 fixtures parsed; 108 finished; 8 scheduled; snapshot `c6e9ad5d489e`
- **Taca de Portugal**: 79 fixtures parsed; 79 finished; 0 scheduled; snapshot `eff983ac2605`
- **English Premier League**: 168 fixtures parsed; 160 finished; 8 scheduled; snapshot `183412bddd3d`
- **EFL Championship**: 256 fixtures parsed; 244 finished; 12 scheduled; snapshot `1ccc8d871b7f`
- **EFL League One**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `58d42ec19f54`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `46a22049b81e`
- **LALIGA**: 146 fixtures parsed; 142 finished; 4 scheduled; snapshot `6f04d1d0b2d2`
- **Serie A**: 145 fixtures parsed; 140 finished; 5 scheduled; snapshot `37f1d79060df`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `dc7c0fd82dbf`
- **Ligue 1**: 113 fixtures parsed; 108 finished; 5 scheduled; snapshot `2ef23b4c22cc`
- **SPFL Premiership**: 108 fixtures parsed; 104 finished; 4 scheduled; snapshot `7eaf4fce33a5`
- **Liga Portugal**: 109 fixtures parsed; 108 finished; 1 scheduled; snapshot `d2bdcda25921`
- **LALIGA 2**: 180 fixtures parsed; 176 finished; 4 scheduled; snapshot `82dfadc00f05`
- **Ligue 2**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `e941197ef0b1`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `29e57d78d91b`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `0247d480c3d5`
- **Indian Football League**: 42 fixtures parsed; 41 finished; 1 scheduled; snapshot `8eef8e7abffd`
- **NBA**: 513 fixtures parsed; 497 finished; 16 scheduled; snapshot `2885fafbcf70`
- **NFL**: 242 fixtures parsed; 240 finished; 2 scheduled; snapshot `1c86c8b16437`
- **NHL**: 656 fixtures parsed; 641 finished; 15 scheduled; snapshot `a3d6ab75997d`
- Auckland FC – Adelaide United FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 18:00 SAST); not frozen yet
- Western Sydney Wanderers FC – Macarthur FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 22:00 SAST); not frozen yet
- Wellington Phoenix – Newcastle Jets (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 18:00 SAST); not frozen yet
- Sydney FC – Brisbane Roar FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 22:40 SAST); not frozen yet
- Central Coast Mariners – Melbourne City (A-League Women): not scheduled: finished
- Newcastle Jets  – Wellington Phoenix (A-League Women): freeze opens 12 hours before kickoff (2026-12-31 20:00 SAST); not frozen yet
- Sydney FC  – Brisbane Roar (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 19:50 SAST); not frozen yet
- Canberra United  – Melbourne Victory  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 20:00 SAST); not frozen yet
- Western Sydney  – Adelaide United  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 21:00 SAST); not frozen yet
- Abha – Al Fateh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 02:50 SAST); not frozen yet
- Neom SC – Al Ahli (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 04:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Al Faisaly – Al Riyadh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 03:30 SAST); not frozen yet
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
- Felgueiras 1932 – Estrela (Taca de Portugal): not scheduled: finished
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
- Cambridge United – Mansfield Town (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- York City – Salford City (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- Walsall – Cheltenham Town (EFL League Two): freeze opens 12 hours before kickoff (2027-01-01 05:00 SAST); not frozen yet
- … 89 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 97 · won 65 · lost 21 · pending/held 11 · void 0.
Live accuracy basis: settled frozen picks only (86 settled, 35 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections.
- soccer:1x2: active | 1308 fixtures, 3924 selection-outcome observations | frozen 0, walk-forward 3924 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 13/70 (18.6% observed), mean raw 14.0%, gap +4.5 pp → 17.5% (+7.5 pp; obs rank 7, adj rank 7); 20% 294/1393 (21.1% observed), mean raw 20.5%, gap +0.6 pp → 21.1% (+1.1 pp; obs rank 6, adj rank 6); 30% 291/1025 (28.4% observed), mean raw 29.2%, gap -0.8 pp → 28.4% (-1.6 pp; obs rank 5, adj rank 5)
-   Bands: 40% 225/560 (40.2% observed), mean raw 39.6%, gap +0.6 pp → 40.2% (+0.2 pp; obs rank 4, adj rank 4); 50% 205/397 (51.6% observed), mean raw 49.8%, gap +1.9 pp → 51.6% (+1.6 pp; obs rank 3, adj rank 3); 60% 228/396 (57.6% observed), mean raw 60.3%, gap -2.7 pp → 57.6% (-2.4 pp; obs rank 2, adj rank 2); 70% 52/83 (62.7% observed), mean raw 66.3%, gap -3.6 pp → 63.4% (-6.6 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.5 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-2.5 pp); < adjusted (-3.6 pp); 20% < 30% observed (-7.3 pp); < adjusted (-7.3 pp); 30% < 40% observed (-11.8 pp); < adjusted (-11.8 pp)
-   Adjacent ranks: 40% < 50% observed (-11.5 pp); < adjusted (-11.4 pp); 50% < 60% observed (-5.9 pp); < adjusted (-6.0 pp); 60% < 70% observed (-5.1 pp); < adjusted (-5.8 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1310 fixtures, 3926 selection-outcome observations | frozen 11, walk-forward 3915
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 31/83 (37.3% observed), mean raw 33.7%, gap +3.6 pp → 36.6% (+6.6 pp; obs rank 7, adj rank 7)
-   Bands: 40% 168/396 (42.4% observed), mean raw 39.7%, gap +2.7 pp → 42.4% (+2.4 pp; obs rank 6, adj rank 6); 50% 192/397 (48.4% observed), mean raw 50.2%, gap -1.9 pp → 48.4% (-1.6 pp; obs rank 5, adj rank 5); 60% 335/560 (59.8% observed), mean raw 60.4%, gap -0.6 pp → 59.8% (-0.2 pp; obs rank 4, adj rank 4); 70% 734/1025 (71.6% observed), mean raw 70.8%, gap +0.8 pp → 71.6% (+1.6 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1102/1396 (78.9% observed), mean raw 79.5%, gap -0.5 pp → 78.9% (-1.1 pp; obs rank 2, adj rank 2); 90% 56/69 (81.2% observed), mean raw 86.0%, gap -4.8 pp → 82.3% (-7.7 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.8 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-5.1 pp); < adjusted (-5.8 pp); 40% < 50% observed (-5.9 pp); < adjusted (-6.0 pp); 50% < 60% observed (-11.5 pp); < adjusted (-11.4 pp)
-   Adjacent ranks: 60% < 70% observed (-11.8 pp); < adjusted (-11.8 pp); 70% < 80% observed (-7.3 pp); < adjusted (-7.4 pp); 80% < 90% observed (-2.2 pp); < adjusted (-3.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1308 fixtures, 2617 selection-outcome observations | frozen 5, walk-forward 2612
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/16 (12.5% observed), mean raw 23.0%, gap -10.5 pp → 15.4% (-4.6 pp; obs rank 7, adj rank 7); 30% 115/331 (34.7% observed), mean raw 31.4%, gap +3.3 pp → 34.6% (+4.6 pp; obs rank 6, adj rank 6)
-   Bands: 40% 317/649 (48.8% observed), mean raw 40.0%, gap +8.9 pp → 48.7% (+8.7 pp; obs rank 5, adj rank 5); 50% 312/624 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 332/650 (51.1% observed), mean raw 60.0%, gap -8.9 pp → 51.2% (-8.8 pp; obs rank 3, adj rank 3); 70% 217/331 (65.6% observed), mean raw 68.6%, gap -3.1 pp → 65.7% (-4.3 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/16 (87.5% observed), mean raw 77.0%, gap +10.5 pp → 84.6% (+4.6 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.4 pp | max direct-band gap: 10.5 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-22.2 pp); < adjusted (-19.2 pp); 30% < 40% observed (-14.1 pp); < adjusted (-14.1 pp); 40% < 50% observed (-1.2 pp); < adjusted (-1.3 pp)
-   Adjacent ranks: 50% < 60% observed (-1.1 pp); < adjusted (-1.2 pp); 60% < 70% observed (-14.5 pp); < adjusted (-14.5 pp); 70% < 80% observed (-21.9 pp); < adjusted (-18.9 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 1308 fixtures, 2616 selection-outcome observations | frozen 3, walk-forward 2613
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 77/197 (39.1% observed), mean raw 32.2%, gap +6.9 pp → 38.6% (+8.6 pp; obs rank 5, adj rank 5)
-   Bands: 40% 297/656 (45.3% observed), mean raw 40.5%, gap +4.8 pp → 45.2% (+5.2 pp; obs rank 4, adj rank 4); 50% 455/910 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 359/656 (54.7% observed), mean raw 59.5%, gap -4.8 pp → 54.8% (-5.2 pp; obs rank 2, adj rank 2); 70% 120/197 (60.9% observed), mean raw 67.8%, gap -6.9 pp → 61.4% (-8.6 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.5 pp | max direct-band gap: 6.9 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-6.2 pp); < adjusted (-6.5 pp); 40% < 50% observed (-4.7 pp); < adjusted (-4.8 pp); 50% < 60% observed (-4.7 pp); < adjusted (-4.8 pp)
-   Adjacent ranks: 60% < 70% observed (-6.2 pp); < adjusted (-6.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1308 fixtures, 7850 selection-outcome observations | frozen 2, walk-forward 7848
-   Bands: 0% 29/440 (6.6% observed), mean raw 4.0%, gap +2.6 pp → 6.4% (+6.4 pp; obs rank 6, adj rank 6); 10% 361/3478 (10.4% observed), mean raw 9.9%, gap +0.5 pp → 10.4% (+0.4 pp; obs rank 5, adj rank 5); 20% 484/2542 (19.0% observed), mean raw 19.4%, gap -0.4 pp → 19.0% (-1.0 pp; obs rank 4, adj rank 4); 30% 278/964 (28.8% observed), mean raw 28.9%, gap -0.1 pp → 28.9% (-1.1 pp; obs rank 3, adj rank 3)
-   Bands: 40% 112/331 (33.8% observed), mean raw 39.1%, gap -5.2 pp → 34.0% (-6.0 pp; obs rank 2, adj rank 2); 50% 44/93 (47.3% observed), mean raw 48.0%, gap -0.7 pp → 47.6% (-2.4 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.6%, gap -5.6 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 0.7 pp | max direct-band gap: 5.2 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.8 pp); < adjusted (-3.9 pp); 10% < 20% observed (-8.7 pp); < adjusted (-8.7 pp); 20% < 30% observed (-9.8 pp); < adjusted (-9.8 pp)
-   Adjacent ranks: 30% < 40% observed (-5.0 pp); < adjusted (-5.2 pp); 40% < 50% observed (-13.5 pp); < adjusted (-13.6 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 1308 fixtures, 7848 selection-outcome observations | frozen 0, walk-forward 7848 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 19/535 (3.6% observed), mean raw 3.3%, gap +0.2 pp → 3.5% (+3.5 pp; obs rank 6, adj rank 6); 10% 302/2954 (10.2% observed), mean raw 10.2%, gap +0.0 pp → 10.2% (+0.2 pp; obs rank 5, adj rank 5); 20% 619/3042 (20.3% observed), mean raw 19.0%, gap +1.4 pp → 20.3% (+0.3 pp; obs rank 4, adj rank 4); 30% 269/1028 (26.2% observed), mean raw 29.1%, gap -3.0 pp → 26.2% (-3.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 93/277 (33.6% observed), mean raw 38.2%, gap -4.6 pp → 33.8% (-6.2 pp; obs rank 2, adj rank 2); 50% 6/12 (50.0% observed), mean raw 46.4%, gap +3.6 pp → 50.0% (+0.0 pp; obs rank 1, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-6.7 pp); < adjusted (-6.7 pp); 10% < 20% observed (-10.1 pp); < adjusted (-10.1 pp); 20% < 30% observed (-5.8 pp); < adjusted (-5.9 pp)
-   Adjacent ranks: 30% < 40% observed (-7.4 pp); < adjusted (-7.6 pp); 40% < 50% observed (-16.4 pp); < adjusted (-16.2 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 1310 fixtures, 13083 selection-outcome observations | frozen 19, walk-forward 13064 | markets: 1x2 3924, over25 2617, btts 2616, double_chance 3926
-   Bands: 0% n=0; raw; 10% 13/70 (18.6% observed), mean raw 14.0%, gap +4.5 pp → 17.5% (+7.5 pp; obs rank 9, adj rank 9); 20% 296/1409 (21.0% observed), mean raw 20.6%, gap +0.5 pp → 21.0% (+1.0 pp; obs rank 8, adj rank 8); 30% 514/1636 (31.4% observed), mean raw 30.2%, gap +1.2 pp → 31.4% (+1.4 pp; obs rank 7, adj rank 7)
-   Bands: 40% 1007/2261 (44.5% observed), mean raw 40.0%, gap +4.5 pp → 44.5% (+4.5 pp; obs rank 6, adj rank 6); 50% 1164/2328 (50.0% observed), mean raw 50.0%, gap -0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1254/2262 (55.4% observed), mean raw 60.0%, gap -4.6 pp → 55.5% (-4.5 pp; obs rank 4, adj rank 4); 70% 1123/1636 (68.6% observed), mean raw 69.8%, gap -1.1 pp → 68.7% (-1.3 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1116/1412 (79.0% observed), mean raw 79.4%, gap -0.4 pp → 79.0% (-1.0 pp; obs rank 2, adj rank 2); 90% 56/69 (81.2% observed), mean raw 86.0%, gap -4.8 pp → 82.3% (-7.7 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.0 pp | max direct-band gap: 4.8 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-2.4 pp); < adjusted (-3.5 pp); 20% < 30% observed (-10.4 pp); < adjusted (-10.4 pp); 30% < 40% observed (-13.1 pp); < adjusted (-13.1 pp)
-   Adjacent ranks: 40% < 50% observed (-5.5 pp); < adjusted (-5.5 pp); 50% < 60% observed (-5.4 pp); < adjusted (-5.5 pp); 60% < 70% observed (-13.2 pp); < adjusted (-13.2 pp)
-   Adjacent ranks: 70% < 80% observed (-10.4 pp); < adjusted (-10.4 pp); 80% < 90% observed (-2.1 pp); < adjusted (-3.2 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 416 fixtures, 829 selection-outcome observations | frozen 23, walk-forward 806
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/11 (9.1% observed), mean raw 23.1%, gap -14.1 pp → 14.3% (-5.7 pp; obs rank 7, adj rank 7); 30% 29/90 (32.2% observed), mean raw 30.9%, gap +1.3 pp → 32.0% (+2.0 pp; obs rank 6, adj rank 6)
-   Bands: 40% 69/190 (36.3% observed), mean raw 40.3%, gap -4.0 pp → 36.5% (-3.5 pp; obs rank 5, adj rank 5); 50% 122/244 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 123/191 (64.4% observed), mean raw 59.7%, gap +4.7 pp → 64.2% (+4.2 pp; obs rank 3, adj rank 3); 70% 59/89 (66.3% observed), mean raw 69.1%, gap -2.8 pp → 66.7% (-3.3 pp; obs rank 2, adj rank 2)
-   Bands: 80% 13/14 (92.9% observed), mean raw 76.8%, gap +16.1 pp → 87.5% (+7.5 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.9 pp | max direct-band gap: 16.1 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-23.1 pp); < adjusted (-17.7 pp); 30% < 40% observed (-4.1 pp); < adjusted (-4.5 pp); 40% < 50% observed (-13.7 pp); < adjusted (-13.5 pp)
-   Adjacent ranks: 50% < 60% observed (-14.4 pp); < adjusted (-14.2 pp); 60% < 70% observed (-1.9 pp); < adjusted (-2.5 pp); 70% < 80% observed (-26.6 pp); < adjusted (-20.8 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 413 fixtures, 1652 selection-outcome observations | frozen 0, walk-forward 1652 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 24/133 (18.0% observed), mean raw 1.2%, gap +16.9 pp → 16.8% (+16.8 pp; obs rank 6, adj rank 6); 10% 26/122 (21.3% observed), mean raw 10.2%, gap +11.1 pp → 20.5% (+10.5 pp; obs rank 5, adj rank 5); 20% 110/449 (24.5% observed), mean raw 21.0%, gap +3.5 pp → 24.4% (+4.4 pp; obs rank 4, adj rank 4); 30% 173/692 (25.0% observed), mean raw 29.7%, gap -4.7 pp → 25.1% (-4.9 pp; obs rank 2, adj rank 3)
-   Bands: 40% 77/244 (31.6% observed), mean raw 38.5%, gap -6.9 pp → 31.9% (-8.1 pp; obs rank 1, adj rank 2); 50% 3/12 (25.0% observed), mean raw 47.9%, gap -22.9 pp → 36.4% (-13.6 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.3 pp | max direct-band gap: 22.9 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.3 pp); < adjusted (-3.7 pp); 10% < 20% observed (-3.2 pp); < adjusted (-3.9 pp); 20% < 30% observed (-0.5 pp); < adjusted (-0.7 pp)
-   Adjacent ranks: 30% < 40% observed (-6.6 pp); < adjusted (-6.8 pp); 40% > 50% observed (+6.6 pp); < adjusted (-4.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 31.6% > 50% 25.0% (+6.6 pp; adjusted 31.9% vs 36.4%)
- nfl:winner: active | 192 fixtures, 576 selection-outcome observations | frozen 1, walk-forward 575
-   Bands: 0% 2/192 (1.0% observed), mean raw 1.7%, gap -0.7 pp → 1.0% (+1.0 pp; obs rank 4, adj rank 4); 10% n=0; raw; 20% n=0; raw; 30% 0/6 (0.0% observed), mean raw 32.8%, gap -32.8 pp; raw (insufficient band evidence)
-   Bands: 40% 51/124 (41.1% observed), mean raw 40.8%, gap +0.4 pp → 41.0% (+1.0 pp; obs rank 3, adj rank 3); 50% 72/152 (47.4% observed), mean raw 50.0%, gap -2.7 pp → 47.5% (-2.5 pp; obs rank 2, adj rank 2); 60% 63/98 (64.3% observed), mean raw 58.7%, gap +5.6 pp → 63.9% (+3.9 pp; obs rank 1, adj rank 1); 70% 4/4 (100.0% observed), mean raw 66.3%, gap +33.7 pp; raw (insufficient band evidence)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 5.6 pp | supported bands: 4/11.
-   Adjacent ranks: 40% < 50% observed (-6.2 pp); < adjusted (-6.5 pp); 50% < 60% observed (-16.9 pp); < adjusted (-16.4 pp)
-   Pairwise comparisons: 6/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nfl:winner_total: active | 192 fixtures, 1152 selection-outcome observations | frozen 0, walk-forward 1152 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 2/407 (0.5% observed), mean raw 0.9%, gap -0.4 pp → 0.5% (+0.5 pp; obs rank 5, adj rank 5); 10% 18/84 (21.4% observed), mean raw 10.6%, gap +10.8 pp → 20.2% (+10.2 pp; obs rank 3, adj rank 4); 20% 46/226 (20.4% observed), mean raw 21.1%, gap -0.8 pp → 20.3% (+0.3 pp; obs rank 4, adj rank 3); 30% 112/380 (29.5% observed), mean raw 29.3%, gap +0.2 pp → 29.5% (-0.5 pp; obs rank 1, adj rank 1)
-   Bands: 40% 14/55 (25.5% observed), mean raw 37.4%, gap -11.9 pp → 27.7% (-12.3 pp; obs rank 2, adj rank 2); 50% n=0; raw; 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.7 pp | max direct-band gap: 11.9 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-20.9 pp); < adjusted (-19.7 pp); 10% > 20% observed (+1.1 pp); < adjusted (-0.1 pp); 20% < 30% observed (-9.1 pp); < adjusted (-9.1 pp)
-   Adjacent ranks: 30% > 40% observed (+4.0 pp); > adjusted (+1.8 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 10% 21.4% > 20% 20.4% (+1.1 pp; adjusted 20.2% vs 20.3%); 30% 29.5% > 40% 25.5% (+4.0 pp; adjusted 29.5% vs 27.7%)
- nhl:winner: active | 553 fixtures, 1105 selection-outcome observations | frozen 4, walk-forward 1101
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 28/69 (40.6% observed), mean raw 32.0%, gap +8.6 pp → 39.2% (+9.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 123/297 (41.4% observed), mean raw 41.0%, gap +0.5 pp → 41.4% (+1.4 pp; obs rank 4, adj rank 4); 50% 184/368 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 174/297 (58.6% observed), mean raw 59.0%, gap -0.5 pp → 58.6% (-1.4 pp; obs rank 2, adj rank 2); 70% 42/70 (60.0% observed), mean raw 68.0%, gap -8.0 pp → 61.3% (-8.8 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.4 pp | max direct-band gap: 8.6 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-0.8 pp); < adjusted (-2.1 pp); 40% < 50% observed (-8.6 pp); < adjusted (-8.6 pp); 50% < 60% observed (-8.6 pp); < adjusted (-8.6 pp)
-   Adjacent ranks: 60% < 70% observed (-1.4 pp); < adjusted (-2.6 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 552 fixtures, 2208 selection-outcome observations | frozen 0, walk-forward 2208 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/87 (23.0% observed), mean raw 1.4%, gap +21.6 pp → 20.6% (+20.6 pp; obs rank 6, adj rank 6); 10% 38/160 (23.8% observed), mean raw 10.9%, gap +12.8 pp → 22.9% (+12.9 pp; obs rank 5, adj rank 5); 20% 187/782 (23.9% observed), mean raw 20.9%, gap +3.0 pp → 23.9% (+3.9 pp; obs rank 4, adj rank 4); 30% 236/926 (25.5% observed), mean raw 29.4%, gap -3.9 pp → 25.5% (-4.5 pp; obs rank 3, adj rank 3)
-   Bands: 40% 68/242 (28.1% observed), mean raw 38.2%, gap -10.1 pp → 28.6% (-11.4 pp; obs rank 1, adj rank 2); 50% 3/11 (27.3% observed), mean raw 47.3%, gap -20.0 pp → 38.1% (-11.9 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.7 pp | max direct-band gap: 21.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-0.8 pp); < adjusted (-2.3 pp); 10% < 20% observed (-0.2 pp); < adjusted (-0.9 pp); 20% < 30% observed (-1.6 pp); < adjusted (-1.7 pp)
-   Adjacent ranks: 30% < 40% observed (-2.6 pp); < adjusted (-3.0 pp); 40% > 50% observed (+0.8 pp); < adjusted (-9.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 28.1% > 50% 27.3% (+0.8 pp; adjusted 28.6% vs 38.1%)

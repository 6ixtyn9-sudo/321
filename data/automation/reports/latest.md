# Sports automation report

Run: **2027-01-01 05:18 SAST** · auto · live · horizon 3 day(s)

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
- `data/PICKS_2027-01-03.txt`
- `data/PICKS_2026-12-27_TICKET.txt`
- `data/PICKS_2026-12-28_TICKET.txt`
- `data/PICKS_2026-12-29_TICKET.txt`
- `data/PICKS_2026-12-30_TICKET.txt`
- `data/PICKS_2026-12-31_TICKET.txt`
- `data/PICKS_2027-01-01_TICKET.txt`
- `data/PICKS_2027-01-02_TICKET.txt`
- `data/PICKS_2027-01-03_TICKET.txt`

New picks freeze between 12 hours and 60 minutes before kickoff; existing decisions never rotate.

**20 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2027-01-01 10:00 | A-League Men | Western Sydney Wanderers FC – Macarthur FC | Western Sydney Wanderers FC or Macarthur FC (no draw) | 77.9% | 70.3% | +7.5 pp | **⚪ PENDING** |
| 2027-01-01 14:50 | Saudi Pro League | Abha – Al Fateh | Under 3.5 goals (0–3) | 77.8% | 57.2% | +20.6 pp | **⚪ PENDING** |
| 2027-01-01 16:00 | Saudi Pro League | Neom SC – Al Ahli | Al Ahli or draw | 76.0% | 55.0% | +21.0 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Birmingham City – Portsmouth | Birmingham City to win | 57.4% | 42.4% | +15.0 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Bristol City – West Ham United | West Ham United to win | 58.2% | 28.9% | +29.3 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Norwich City – Lincoln City | Norwich City or draw | 83.8% | 71.1% | +12.7 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Southampton – Cardiff City | Over 2.5 goals (3 or more) | 62.5% | 52.3% | +10.2 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Swansea City – Charlton Athletic | Swansea City or draw | 80.4% | 71.1% | +9.3 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL Championship | Wrexham – Bolton Wanderers | Wrexham or Bolton Wanderers (no draw) | 78.8% | 71.3% | +7.5 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | AFC Wimbledon – Peterborough United | Peterborough United or draw | 76.7% | 60.9% | +15.9 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | Barnsley – Notts County | Notts County or draw | 75.3% | 60.9% | +14.4 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | Blackpool – Doncaster Rovers | Doncaster Rovers or draw | 77.8% | 60.9% | +16.9 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | Bromley – Stevenage | Under 2.5 goals (0–2) | 57.0% | 51.0% | +6.0 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | Wigan Athletic – Bradford City | Bradford City or draw | 77.3% | 60.9% | +16.5 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League One | Wycombe Wanderers – Leicester City | Over 2.5 goals (3 or more) | 58.5% | 49.0% | +9.5 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League Two | Accrington Stanley – Shrewsbury Town | Over 2.5 goals (3 or more) | 56.5% | 49.1% | +7.3 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League Two | Colchester United – Rotherham United | Colchester United to win | 55.5% | 47.3% | +8.2 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League Two | Crewe Alexandra – Oldham Athletic | Crewe Alexandra to win | 55.1% | 47.3% | +7.8 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League Two | Walsall – Cheltenham Town | Walsall to win | 58.5% | 47.3% | +11.2 pp | **⚪ PENDING** |
| 2027-01-01 17:00 | EFL League Two | York City – Salford City | Over 2.5 goals (3 or more) | 55.3% | 49.1% | +6.2 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| New Orleans Pelicans – Los Angeles Lakers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Oklahoma City Thunder – Miami Heat | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Phoenix Suns – New York Knicks | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Cincinnati Bengals – Baltimore Ravens | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=61 W45/L16 win 73.8% vs model 71.7% (delta +2.1pp)
  nba: n=27 W22/L5 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=4 W2/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=43 W36/L7 win 83.7% vs model 76.7% (delta +7.0pp)
  over25: n=7 W5/L2 (collecting — delta hidden until n≥30)
  winner: n=32 W25/L7 win 78.1% vs model 65.2% (delta +12.9pp)
Model probability:
  model <60%: n=12 W4/L8 (collecting — delta hidden until n≥30)
  model 60-70%: n=31 W23/L8 win 74.2% vs model 62.8% (delta +11.4pp)
  model 70-80%: n=44 W38/L6 win 86.4% vs model 76.0% (delta +10.4pp)
  model 80%+: n=6 W5/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=50 W36/L14 win 72.0% vs model 68.5% (delta +3.5pp)
  away: n=29 W27/L2 (collecting — delta hidden until n≥30)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=25 W14/L11 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=52 W43/L9 win 82.7% vs model 67.7% (delta +15.0pp)
  edge 20pp+: n=16 W13/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=53 W38/L15 win 71.7% vs model 68.7% (delta +3.0pp)
  calibration -2..+2pp: n=26 W20/L6 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=14 W12/L2 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=16 W16/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=3 W1/L2 (collecting — delta hidden until n≥30)
  model >10pp above price: n=5 W3/L2 (collecting — delta hidden until n≥30)
  unpriced: n=69 W50/L19 win 72.5% vs model 69.2% (delta +3.2pp)
Opponent table position (window):
  middle half: n=6 W3/L3 (collecting — delta hidden until n≥30)
  bottom quartile: n=11 W11/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=76 W56/L20 win 73.7% vs model 68.8% (delta +4.9pp)
Backed table position (window):
  top quartile: n=5 W4/L1 (collecting — delta hidden until n≥30)
  middle half: n=11 W9/L2 (collecting — delta hidden until n≥30)
  bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=76 W56/L20 win 73.7% vs model 68.8% (delta +4.9pp)
Table-position gap:
  backed 5+ places higher: n=12 W11/L1 (collecting — delta hidden until n≥30)
  within 4 places: n=5 W3/L2 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=10 W10/L0 (collecting — delta hidden until n≥30)
  both in bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=6 W3/L3 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  under -2: n=2 W2/L0 (collecting — delta hidden until n≥30)
  -2..2: n=14 W11/L3 (collecting — delta hidden until n≥30)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=13 W10/L3 (collecting — delta hidden until n≥30)
  over 3: n=4 W4/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=16 W13/L3 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=7 W5/L2 (collecting — delta hidden until n≥30)
  opponent won last meeting: n=1 W1/L0 (collecting — delta hidden until n≥30)
  last meeting drawn: n=1 W1/L0 (collecting — delta hidden until n≥30)
  never met in window: n=8 W7/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=26 W12/L14 (collecting (n=26))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=1 W1/L0 (collecting (n=1))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=3 W3/L0 (collecting (n=3))
Rest stamp coverage: 9/93 settled picks carry rest_days (10%)
```


## Coverage / no prediction

Discovered **23** ESPN leagues; selected **23**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **A-League Men**: 58 fixtures parsed; 53 finished; 5 scheduled; snapshot `08bf66d2f3d3`
- **English Premier League**: 170 fixtures parsed; 160 finished; 10 scheduled; snapshot `7f38c958f373`
- **EFL Championship**: 252 fixtures parsed; 240 finished; 12 scheduled; snapshot `158cc5be5cbf`
- **A-League Women**: 47 fixtures parsed; 43 finished; 4 scheduled; snapshot `ea40a799ae37`
- **Saudi Pro League**: 117 fixtures parsed; 111 finished; 6 scheduled; snapshot `7c99185b92a9`
- **EFL League One**: 221 fixtures parsed; 209 finished; 12 scheduled; snapshot `8cd76fd67c48`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `8b4b69e32883`
- **LALIGA**: 151 fixtures parsed; 142 finished; 9 scheduled; snapshot `549a500931a6`
- **Serie A**: 150 fixtures parsed; 140 finished; 10 scheduled; snapshot `37e20aaf649f`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `41ef5d1e67ab`
- **Ligue 1**: 117 fixtures parsed; 108 finished; 9 scheduled; snapshot `289f7df8f799`
- **SPFL Premiership**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `ad3f6329c42f`
- **Liga Portugal**: 111 fixtures parsed; 108 finished; 3 scheduled; snapshot `1226852df698`
- **LALIGA 2**: 185 fixtures parsed; 176 finished; 9 scheduled; snapshot `62011574ce83`
- **Ligue 2**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `ef2dcb48fb6a`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `77e29dc146b4`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `691430814a73`
- **Indian Football League**: 44 fixtures parsed; 41 finished; 3 scheduled; snapshot `497225b8cc38`
- **Taca de Portugal**: 81 fixtures parsed; 79 finished; 2 scheduled; snapshot `71cad228d21d`
- **Indian Super League**: 64 fixtures parsed; 62 finished; 2 scheduled; snapshot `7c3b8a642cb1`
- **NBA**: 522 fixtures parsed; 503 finished; 16 scheduled; snapshot `146e8146faed`
- **NFL**: 254 fixtures parsed; 240 finished; 13 scheduled; snapshot `36f23bd1e2f0`
- **NHL**: 669 fixtures parsed; 647 finished; 20 scheduled; snapshot `83b08266358b`
- Auckland FC – Adelaide United FC (A-League Men): freeze cutoff passed (60 minutes before kickoff); no new pick
- Wellington Phoenix – Newcastle Jets (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 18:00 SAST); not frozen yet
- Sydney FC – Brisbane Roar FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 22:40 SAST); not frozen yet
- Melbourne Victory – Perth Glory FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-02 20:00 SAST); not frozen yet
- Leeds United – Everton (English Premier League): freeze opens 12 hours before kickoff (2027-01-01 10:00 SAST); not frozen yet
- Brighton & Hove Albion – Manchester United (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 02:30 SAST); not frozen yet
- Sunderland – Hull City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Nottingham Forest – Fulham (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Liverpool – Coventry City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Brentford – Crystal Palace (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Arsenal – Ipswich Town (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- AFC Bournemouth – Aston Villa (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
- Chelsea – Newcastle United (English Premier League): freeze opens 12 hours before kickoff (2027-01-03 04:00 SAST); not frozen yet
- Manchester City – Tottenham Hotspur (English Premier League): freeze opens 12 hours before kickoff (2027-01-03 06:30 SAST); not frozen yet
- Millwall – Wolverhampton Wanderers (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Middlesbrough – Preston North End (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Derby County – Blackburn Rovers (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Watford – Queens Park Rangers (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- West Bromwich Albion – Stoke City (EFL Championship): no market clears its probability, baseline-edge and evidence gates
- Burnley – Sheffield United (EFL Championship): freeze opens 12 hours before kickoff (2027-01-01 07:30 SAST); not frozen yet
- Newcastle Jets  – Wellington Phoenix (A-League Women): insufficient prior league or venue samples (30 league, 3 per venue)
- Sydney FC  – Brisbane Roar (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 19:50 SAST); not frozen yet
- Canberra United  – Melbourne Victory  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 20:00 SAST); not frozen yet
- Western Sydney  – Adelaide United  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 21:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Al Faisaly – Al Riyadh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 03:30 SAST); not frozen yet
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
- Sheffield Wednesday – Huddersfield Town (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Reading – Milton Keynes Dons (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Leyton Orient – Oxford United (EFL League One): no market clears its probability, baseline-edge and evidence gates
- Stockport County – Burton Albion (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Plymouth Argyle – Luton Town (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Cambridge United – Mansfield Town (EFL League One): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Swindon Town – Crawley Town (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Rochdale – Chesterfield (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Port Vale – Fleetwood Town (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Newport County – Barnet (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Grimsby Town – Tranmere Rovers (EFL League Two): no market clears its probability, baseline-edge and evidence gates
- Northampton Town – Bristol Rovers (EFL League Two): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Gillingham – Exeter City (EFL League Two): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Rayo Vallecano – Atlético Madrid (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 03:00 SAST); not frozen yet
- Levante – Valencia (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 05:15 SAST); not frozen yet
- Real Sociedad – Osasuna (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
- Espanyol – Barcelona (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- Villarreal – Sevilla (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 03:00 SAST); not frozen yet
- Real Madrid – Getafe (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 05:15 SAST); not frozen yet
- Racing Santander – Athletic Club (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 07:30 SAST); not frozen yet
- Málaga – Elche (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 07:30 SAST); not frozen yet
- Celta Vigo – Deportivo (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 10:00 SAST); not frozen yet
- … 121 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 117 · won 70 · lost 23 · pending/held 24 · void 0.
Live accuracy basis: settled frozen picks only (93 settled, 42 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections.
- soccer:1x2: active | 1290 fixtures, 3870 selection-outcome observations | frozen 0, walk-forward 3870 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 11/68 (16.2% observed), mean raw 14.0%, gap +2.2 pp → 15.4% (+5.4 pp; obs rank 7, adj rank 7); 20% 300/1389 (21.6% observed), mean raw 20.5%, gap +1.1 pp → 21.6% (+1.6 pp; obs rank 6, adj rank 6); 30% 281/993 (28.3% observed), mean raw 29.2%, gap -0.9 pp → 28.3% (-1.7 pp; obs rank 5, adj rank 5)
-   Bands: 40% 227/560 (40.5% observed), mean raw 39.6%, gap +1.0 pp → 40.5% (+0.5 pp; obs rank 4, adj rank 4); 50% 202/386 (52.3% observed), mean raw 50.0%, gap +2.3 pp → 52.3% (+2.3 pp; obs rank 3, adj rank 3); 60% 221/397 (55.7% observed), mean raw 60.3%, gap -4.6 pp → 55.8% (-4.2 pp; obs rank 2, adj rank 2); 70% 48/77 (62.3% observed), mean raw 66.3%, gap -4.0 pp → 63.2% (-6.8 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 4.6 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-5.4 pp); < adjusted (-6.2 pp); 20% < 30% observed (-6.7 pp); < adjusted (-6.7 pp); 30% < 40% observed (-12.2 pp); < adjusted (-12.2 pp)
-   Adjacent ranks: 40% < 50% observed (-11.8 pp); < adjusted (-11.7 pp); 50% < 60% observed (-3.3 pp); < adjusted (-3.5 pp); 60% < 70% observed (-6.7 pp); < adjusted (-7.4 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1291 fixtures, 3871 selection-outcome observations | frozen 12, walk-forward 3859
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 29/77 (37.7% observed), mean raw 33.7%, gap +4.0 pp → 36.8% (+6.8 pp; obs rank 7, adj rank 7)
-   Bands: 40% 176/397 (44.3% observed), mean raw 39.7%, gap +4.6 pp → 44.2% (+4.2 pp; obs rank 6, adj rank 6); 50% 184/386 (47.7% observed), mean raw 50.0%, gap -2.3 pp → 47.7% (-2.3 pp; obs rank 5, adj rank 5); 60% 333/560 (59.5% observed), mean raw 60.4%, gap -1.0 pp → 59.5% (-0.5 pp; obs rank 4, adj rank 4); 70% 712/993 (71.7% observed), mean raw 70.8%, gap +0.9 pp → 71.7% (+1.7 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1091/1391 (78.4% observed), mean raw 79.5%, gap -1.0 pp → 78.4% (-1.6 pp; obs rank 2, adj rank 2); 90% 56/67 (83.6% observed), mean raw 86.0%, gap -2.4 pp → 84.4% (-5.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 4.6 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-6.7 pp); < adjusted (-7.4 pp); 40% < 50% observed (-3.3 pp); < adjusted (-3.5 pp); 50% < 60% observed (-11.8 pp); < adjusted (-11.7 pp)
-   Adjacent ranks: 60% < 70% observed (-12.2 pp); < adjusted (-12.2 pp); 70% < 80% observed (-6.7 pp); < adjusted (-6.8 pp); 80% < 90% observed (-5.1 pp); < adjusted (-6.0 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1290 fixtures, 2582 selection-outcome observations | frozen 7, walk-forward 2575
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/16 (12.5% observed), mean raw 23.0%, gap -10.5 pp → 15.4% (-4.6 pp; obs rank 7, adj rank 7); 30% 110/319 (34.5% observed), mean raw 31.4%, gap +3.0 pp → 34.3% (+4.3 pp; obs rank 6, adj rank 6)
-   Bands: 40% 322/655 (49.2% observed), mean raw 40.0%, gap +9.2 pp → 49.0% (+9.0 pp; obs rank 5, adj rank 5); 50% 300/600 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 333/656 (50.8% observed), mean raw 60.0%, gap -9.2 pp → 50.9% (-9.1 pp; obs rank 3, adj rank 3); 70% 211/320 (65.9% observed), mean raw 68.6%, gap -2.7 pp → 66.1% (-3.9 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/16 (87.5% observed), mean raw 77.0%, gap +10.5 pp → 84.6% (+4.6 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.5 pp | max direct-band gap: 10.5 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-22.0 pp); < adjusted (-19.0 pp); 30% < 40% observed (-14.7 pp); < adjusted (-14.7 pp); 40% < 50% observed (-0.8 pp); < adjusted (-1.0 pp)
-   Adjacent ranks: 50% < 60% observed (-0.8 pp); < adjusted (-0.9 pp); 60% < 70% observed (-15.2 pp); < adjusted (-15.2 pp); 70% < 80% observed (-21.6 pp); < adjusted (-18.6 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 1290 fixtures, 2580 selection-outcome observations | frozen 3, walk-forward 2577
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 73/189 (38.6% observed), mean raw 32.1%, gap +6.5 pp → 38.2% (+8.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 301/660 (45.6% observed), mean raw 40.4%, gap +5.2 pp → 45.5% (+5.5 pp; obs rank 4, adj rank 4); 50% 441/882 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 359/660 (54.4% observed), mean raw 59.6%, gap -5.2 pp → 54.5% (-5.5 pp; obs rank 2, adj rank 2); 70% 116/189 (61.4% observed), mean raw 67.9%, gap -6.5 pp → 61.8% (-8.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.6 pp | max direct-band gap: 6.5 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-7.0 pp); < adjusted (-7.3 pp); 40% < 50% observed (-4.4 pp); < adjusted (-4.5 pp); 50% < 60% observed (-4.4 pp); < adjusted (-4.5 pp)
-   Adjacent ranks: 60% < 70% observed (-7.0 pp); < adjusted (-7.3 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1290 fixtures, 7742 selection-outcome observations | frozen 2, walk-forward 7740
-   Bands: 0% 28/445 (6.3% observed), mean raw 4.0%, gap +2.3 pp → 6.2% (+6.2 pp; obs rank 6, adj rank 6); 10% 362/3427 (10.6% observed), mean raw 9.9%, gap +0.7 pp → 10.6% (+0.6 pp; obs rank 5, adj rank 5); 20% 474/2490 (19.0% observed), mean raw 19.4%, gap -0.4 pp → 19.0% (-1.0 pp; obs rank 4, adj rank 4); 30% 276/960 (28.7% observed), mean raw 28.9%, gap -0.2 pp → 28.8% (-1.2 pp; obs rank 3, adj rank 3)
-   Bands: 40% 107/329 (32.5% observed), mean raw 39.1%, gap -6.6 pp → 32.7% (-7.3 pp; obs rank 2, adj rank 2); 50% 43/89 (48.3% observed), mean raw 48.0%, gap +0.3 pp → 48.5% (-1.5 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.7%, gap -5.7 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 0.9 pp | max direct-band gap: 6.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-4.3 pp); < adjusted (-4.4 pp); 10% < 20% observed (-8.5 pp); < adjusted (-8.5 pp); 20% < 30% observed (-9.7 pp); < adjusted (-9.7 pp)
-   Adjacent ranks: 30% < 40% observed (-3.8 pp); < adjusted (-4.0 pp); 40% < 50% observed (-15.8 pp); < adjusted (-15.7 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 1290 fixtures, 7740 selection-outcome observations | frozen 0, walk-forward 7740 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 18/527 (3.4% observed), mean raw 3.3%, gap +0.1 pp → 3.4% (+3.4 pp; obs rank 6, adj rank 6); 10% 305/2904 (10.5% observed), mean raw 10.2%, gap +0.3 pp → 10.5% (+0.5 pp; obs rank 5, adj rank 5); 20% 607/3011 (20.2% observed), mean raw 19.0%, gap +1.2 pp → 20.2% (+0.2 pp; obs rank 4, adj rank 4); 30% 263/1000 (26.3% observed), mean raw 29.1%, gap -2.8 pp → 26.3% (-3.7 pp; obs rank 3, adj rank 3)
-   Bands: 40% 91/286 (31.8% observed), mean raw 38.1%, gap -6.3 pp → 32.1% (-7.9 pp; obs rank 2, adj rank 2); 50% 6/12 (50.0% observed), mean raw 46.5%, gap +3.5 pp → 50.0% (+0.0 pp; obs rank 1, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 6.3 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-7.1 pp); < adjusted (-7.1 pp); 10% < 20% observed (-9.7 pp); < adjusted (-9.7 pp); 20% < 30% observed (-6.1 pp); < adjusted (-6.2 pp)
-   Adjacent ranks: 30% < 40% observed (-5.5 pp); < adjusted (-5.8 pp); 40% < 50% observed (-18.2 pp); < adjusted (-17.9 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 1291 fixtures, 12903 selection-outcome observations | frozen 22, walk-forward 12881 | markets: 1x2 3870, over25 2582, btts 2580, double_chance 3871
-   Bands: 0% n=0; raw; 10% 11/68 (16.2% observed), mean raw 14.0%, gap +2.2 pp → 15.4% (+5.4 pp; obs rank 9, adj rank 9); 20% 302/1405 (21.5% observed), mean raw 20.6%, gap +0.9 pp → 21.5% (+1.5 pp; obs rank 8, adj rank 8); 30% 493/1578 (31.2% observed), mean raw 30.2%, gap +1.0 pp → 31.2% (+1.2 pp; obs rank 7, adj rank 7)
-   Bands: 40% 1026/2272 (45.2% observed), mean raw 40.0%, gap +5.2 pp → 45.1% (+5.1 pp; obs rank 6, adj rank 6); 50% 1127/2254 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1246/2273 (54.8% observed), mean raw 60.0%, gap -5.2 pp → 54.8% (-5.2 pp; obs rank 4, adj rank 4); 70% 1087/1579 (68.8% observed), mean raw 69.8%, gap -0.9 pp → 68.8% (-1.2 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1105/1407 (78.5% observed), mean raw 79.4%, gap -0.9 pp → 78.5% (-1.5 pp; obs rank 2, adj rank 2); 90% 56/67 (83.6% observed), mean raw 86.0%, gap -2.4 pp → 84.4% (-5.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.3 pp | max direct-band gap: 5.2 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-5.3 pp); < adjusted (-6.1 pp); 20% < 30% observed (-9.7 pp); < adjusted (-9.8 pp); 30% < 40% observed (-13.9 pp); < adjusted (-13.9 pp)
-   Adjacent ranks: 40% < 50% observed (-4.8 pp); < adjusted (-4.9 pp); 50% < 60% observed (-4.8 pp); < adjusted (-4.8 pp); 60% < 70% observed (-14.0 pp); < adjusted (-14.0 pp)
-   Adjacent ranks: 70% < 80% observed (-9.7 pp); < adjusted (-9.7 pp); 80% < 90% observed (-5.0 pp); < adjusted (-5.9 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 424 fixtures, 848 selection-outcome observations | frozen 27, walk-forward 821
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/13 (7.7% observed), mean raw 23.4%, gap -15.7 pp → 13.0% (-7.0 pp; obs rank 7, adj rank 7); 30% 29/91 (31.9% observed), mean raw 30.9%, gap +1.0 pp → 31.7% (+1.7 pp; obs rank 6, adj rank 6)
-   Bands: 40% 71/195 (36.4% observed), mean raw 40.4%, gap -4.0 pp → 36.6% (-3.4 pp; obs rank 5, adj rank 5); 50% 125/250 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 124/194 (63.9% observed), mean raw 59.7%, gap +4.3 pp → 63.7% (+3.7 pp; obs rank 3, adj rank 3); 70% 60/90 (66.7% observed), mean raw 69.1%, gap -2.4 pp → 67.0% (-3.0 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/15 (93.3% observed), mean raw 76.7%, gap +16.6 pp → 88.0% (+8.0 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.8 pp | max direct-band gap: 16.6 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-24.2 pp); < adjusted (-18.6 pp); 30% < 40% observed (-4.5 pp); < adjusted (-4.9 pp); 40% < 50% observed (-13.6 pp); < adjusted (-13.4 pp)
-   Adjacent ranks: 50% < 60% observed (-13.9 pp); < adjusted (-13.7 pp); 60% < 70% observed (-2.7 pp); < adjusted (-3.3 pp); 70% < 80% observed (-26.7 pp); < adjusted (-21.0 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 424 fixtures, 1696 selection-outcome observations | frozen 0, walk-forward 1696 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 24/136 (17.6% observed), mean raw 1.2%, gap +16.5 pp → 16.4% (+16.4 pp; obs rank 6, adj rank 6); 10% 26/123 (21.1% observed), mean raw 10.2%, gap +11.0 pp → 20.3% (+10.3 pp; obs rank 5, adj rank 5); 20% 112/467 (24.0% observed), mean raw 21.0%, gap +3.0 pp → 23.9% (+3.9 pp; obs rank 4, adj rank 4); 30% 177/706 (25.1% observed), mean raw 29.6%, gap -4.6 pp → 25.1% (-4.9 pp; obs rank 2, adj rank 3)
-   Bands: 40% 82/252 (32.5% observed), mean raw 38.4%, gap -5.9 pp → 32.8% (-7.2 pp; obs rank 1, adj rank 2); 50% 3/12 (25.0% observed), mean raw 47.9%, gap -22.9 pp → 36.4% (-13.6 pp; obs rank 3, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.9 pp | max direct-band gap: 22.9 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.5 pp); < adjusted (-3.9 pp); 10% < 20% observed (-2.8 pp); < adjusted (-3.6 pp); 20% < 30% observed (-1.1 pp); < adjusted (-1.2 pp)
-   Adjacent ranks: 30% < 40% observed (-7.5 pp); < adjusted (-7.7 pp); 40% > 50% observed (+7.5 pp); < adjusted (-3.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 30% 25.1% > 50% 25.0% (+0.1 pp; adjusted 25.1% vs 36.4%); 40% 32.5% > 50% 25.0% (+7.5 pp; adjusted 32.8% vs 36.4%)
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
- nhl:winner: active | 561 fixtures, 1122 selection-outcome observations | frozen 4, walk-forward 1118
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 28/71 (39.4% observed), mean raw 32.1%, gap +7.4 pp → 38.3% (+8.3 pp; obs rank 5, adj rank 5)
-   Bands: 40% 123/299 (41.1% observed), mean raw 40.9%, gap +0.2 pp → 41.1% (+1.1 pp; obs rank 4, adj rank 4); 50% 189/378 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 176/299 (58.9% observed), mean raw 59.1%, gap -0.2 pp → 58.9% (-1.1 pp; obs rank 2, adj rank 2); 70% 43/71 (60.6% observed), mean raw 68.0%, gap -7.4 pp → 61.7% (-8.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 7.4 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-1.7 pp); < adjusted (-2.8 pp); 40% < 50% observed (-8.9 pp); < adjusted (-8.9 pp); 50% < 60% observed (-8.9 pp); < adjusted (-8.9 pp)
-   Adjacent ranks: 60% < 70% observed (-1.7 pp); < adjusted (-2.8 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 561 fixtures, 2244 selection-outcome observations | frozen 0, walk-forward 2244 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/88 (22.7% observed), mean raw 1.4%, gap +21.3 pp → 20.4% (+20.4 pp; obs rank 6, adj rank 6); 10% 38/162 (23.5% observed), mean raw 10.9%, gap +12.6 pp → 22.7% (+12.7 pp; obs rank 5, adj rank 5); 20% 189/794 (23.8% observed), mean raw 20.9%, gap +2.9 pp → 23.8% (+3.8 pp; obs rank 4, adj rank 4); 30% 242/944 (25.6% observed), mean raw 29.4%, gap -3.7 pp → 25.7% (-4.3 pp; obs rank 3, adj rank 3)
-   Bands: 40% 69/245 (28.2% observed), mean raw 38.3%, gap -10.1 pp → 28.6% (-11.4 pp; obs rank 1, adj rank 2); 50% 3/11 (27.3% observed), mean raw 47.3%, gap -20.0 pp → 38.1% (-11.9 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.5 pp | max direct-band gap: 21.3 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-0.7 pp); < adjusted (-2.3 pp); 10% < 20% observed (-0.3 pp); < adjusted (-1.1 pp); 20% < 30% observed (-1.8 pp); < adjusted (-1.9 pp)
-   Adjacent ranks: 30% < 40% observed (-2.5 pp); < adjusted (-2.9 pp); 40% > 50% observed (+0.9 pp); < adjusted (-9.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 28.2% > 50% 27.3% (+0.9 pp; adjusted 28.6% vs 38.1%)

# Sports automation report

Run: **2027-01-01 00:18 SAST** · auto · live · horizon 3 day(s)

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

**5 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2027-01-01 03:00 | NBA | New Orleans Pelicans – Los Angeles Lakers | Match winner: Los Angeles Lakers | 66.5% | 48.9% | +17.6 pp | **⚪ PENDING** |
| 2027-01-01 03:00 | NBA | Oklahoma City Thunder – Miami Heat | Match winner: Oklahoma City Thunder | 64.1% | 51.1% | +13.0 pp | **⚪ PENDING** |
| 2027-01-01 03:15 | NFL | Cincinnati Bengals – Baltimore Ravens | Match winner: Cincinnati Bengals | 61.5% | 50.9% | +10.5 pp | **⚪ PENDING** |
| 2027-01-01 04:00 | NBA | Phoenix Suns – New York Knicks | Match winner: Phoenix Suns | 64.1% | 51.1% | +12.9 pp | **⚪ PENDING** |
| 2027-01-01 10:00 | A-League Men | Western Sydney Wanderers FC – Macarthur FC | Western Sydney Wanderers FC or Macarthur FC (no draw) | 77.9% | 70.3% | +7.5 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| Atlanta Hawks – Milwaukee Bucks | **🟢 WON** | 128–111 | espn |
| Cleveland Cavaliers – LA Clippers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Indiana Pacers – Orlando Magic | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Minnesota Timberwolves – Denver Nuggets | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=61 W45/L16 win 73.8% vs model 71.7% (delta +2.1pp)
  nba: n=24 W21/L3 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=4 W2/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=43 W36/L7 win 83.7% vs model 76.7% (delta +7.0pp)
  over25: n=7 W5/L2 (collecting — delta hidden until n≥30)
  winner: n=29 W24/L5 (collecting — delta hidden until n≥30)
Model probability:
  model <60%: n=12 W4/L8 (collecting — delta hidden until n≥30)
  model 60-70%: n=28 W22/L6 (collecting — delta hidden until n≥30)
  model 70-80%: n=44 W38/L6 win 86.4% vs model 76.0% (delta +10.4pp)
  model 80%+: n=6 W5/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=47 W35/L12 win 74.5% vs model 68.9% (delta +5.6pp)
  away: n=29 W27/L2 (collecting — delta hidden until n≥30)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=24 W14/L10 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=50 W42/L8 win 84.0% vs model 67.8% (delta +16.2pp)
  edge 20pp+: n=16 W13/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=53 W38/L15 win 71.7% vs model 68.7% (delta +3.0pp)
  calibration -2..+2pp: n=25 W19/L6 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=12 W12/L0 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=15 W15/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=2 W1/L1 (collecting — delta hidden until n≥30)
  model >10pp above price: n=4 W3/L1 (collecting — delta hidden until n≥30)
  unpriced: n=69 W50/L19 win 72.5% vs model 69.2% (delta +3.2pp)
Opponent table position (window):
  middle half: n=4 W3/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=10 W10/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=76 W56/L20 win 73.7% vs model 68.8% (delta +4.9pp)
Backed table position (window):
  top quartile: n=4 W4/L0 (collecting — delta hidden until n≥30)
  middle half: n=9 W8/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=76 W56/L20 win 73.7% vs model 68.8% (delta +4.9pp)
Table-position gap:
  backed 5+ places higher: n=10 W10/L0 (collecting — delta hidden until n≥30)
  within 4 places: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=9 W9/L0 (collecting — delta hidden until n≥30)
  both in bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  under -2: n=2 W2/L0 (collecting — delta hidden until n≥30)
  -2..2: n=11 W10/L1 (collecting — delta hidden until n≥30)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=10 W9/L1 (collecting — delta hidden until n≥30)
  over 3: n=4 W4/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=13 W12/L1 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=6 W5/L1 (collecting — delta hidden until n≥30)
  opponent won last meeting: n=1 W1/L0 (collecting — delta hidden until n≥30)
  last meeting drawn: n=1 W1/L0 (collecting — delta hidden until n≥30)
  never met in window: n=6 W6/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=14 W7/L7 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=26 W12/L14 (collecting (n=26))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=1 W1/L0 (collecting (n=1))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=2 W2/L0 (collecting (n=2))
Rest stamp coverage: 6/90 settled picks carry rest_days (7%)
```


## Coverage / no prediction

Discovered **23** ESPN leagues; selected **23**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **A-League Men**: 58 fixtures parsed; 53 finished; 5 scheduled; snapshot `3d502e41d54c`
- **English Premier League**: 170 fixtures parsed; 160 finished; 10 scheduled; snapshot `a9d949703a67`
- **EFL Championship**: 252 fixtures parsed; 240 finished; 12 scheduled; snapshot `1552acbd4c7b`
- **A-League Women**: 47 fixtures parsed; 43 finished; 4 scheduled; snapshot `e99f2d4026f2`
- **Saudi Pro League**: 117 fixtures parsed; 111 finished; 6 scheduled; snapshot `1ef87105a0a6`
- **EFL League One**: 221 fixtures parsed; 209 finished; 12 scheduled; snapshot `ff470b89c883`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `c7f1efd2a89f`
- **LALIGA**: 151 fixtures parsed; 142 finished; 9 scheduled; snapshot `b561ea0784c4`
- **Serie A**: 150 fixtures parsed; 140 finished; 10 scheduled; snapshot `cda913ea4738`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `ea57f9d3cb54`
- **Ligue 1**: 117 fixtures parsed; 108 finished; 9 scheduled; snapshot `a28561952a03`
- **SPFL Premiership**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `13cb1c106447`
- **Liga Portugal**: 111 fixtures parsed; 108 finished; 3 scheduled; snapshot `883e5dd36850`
- **LALIGA 2**: 185 fixtures parsed; 176 finished; 9 scheduled; snapshot `9e3f9ca5d9d0`
- **Ligue 2**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `23514ffd0572`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `0dafbfebed5e`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `3b148133224c`
- **Indian Football League**: 44 fixtures parsed; 41 finished; 3 scheduled; snapshot `b13450519c31`
- **Taca de Portugal**: 81 fixtures parsed; 79 finished; 2 scheduled; snapshot `21ea1fe7bd0b`
- **Indian Super League**: 64 fixtures parsed; 62 finished; 2 scheduled; snapshot `f768115c4ac3`
- **NBA**: 519 fixtures parsed; 499 finished; 20 scheduled; snapshot `0397d48cffd3`
- **NFL**: 254 fixtures parsed; 240 finished; 14 scheduled; snapshot `86410f6b37fd`
- **NHL**: 668 fixtures parsed; 645 finished; 23 scheduled; snapshot `bb6daabd2a8a`
- Auckland FC – Adelaide United FC (A-League Men): no market clears its probability, baseline-edge and evidence gates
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
- Newcastle Jets  – Wellington Phoenix (A-League Women): insufficient prior league or venue samples (30 league, 3 per venue)
- Sydney FC  – Brisbane Roar (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 19:50 SAST); not frozen yet
- Canberra United  – Melbourne Victory  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 20:00 SAST); not frozen yet
- Western Sydney  – Adelaide United  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 21:00 SAST); not frozen yet
- Abha – Al Fateh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 02:50 SAST); not frozen yet
- Neom SC – Al Ahli (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 04:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Al Faisaly – Al Riyadh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 03:30 SAST); not frozen yet
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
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
- … 140 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 98 · won 69 · lost 21 · pending/held 8 · void 0.
Live accuracy basis: settled frozen picks only (90 settled, 39 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections.
- soccer:1x2: active | 1289 fixtures, 3867 selection-outcome observations | frozen 0, walk-forward 3867 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 11/67 (16.4% observed), mean raw 14.0%, gap +2.4 pp → 15.6% (+5.6 pp; obs rank 7, adj rank 7); 20% 299/1388 (21.5% observed), mean raw 20.5%, gap +1.0 pp → 21.5% (+1.5 pp; obs rank 6, adj rank 6); 30% 281/993 (28.3% observed), mean raw 29.2%, gap -0.9 pp → 28.3% (-1.7 pp; obs rank 5, adj rank 5)
-   Bands: 40% 227/560 (40.5% observed), mean raw 39.6%, gap +1.0 pp → 40.5% (+0.5 pp; obs rank 4, adj rank 4); 50% 202/386 (52.3% observed), mean raw 50.0%, gap +2.3 pp → 52.3% (+2.3 pp; obs rank 3, adj rank 3); 60% 221/396 (55.8% observed), mean raw 60.3%, gap -4.4 pp → 55.9% (-4.1 pp; obs rank 2, adj rank 2); 70% 48/77 (62.3% observed), mean raw 66.3%, gap -4.0 pp → 63.2% (-6.8 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 4.4 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-5.1 pp); < adjusted (-5.9 pp); 20% < 30% observed (-6.8 pp); < adjusted (-6.8 pp); 30% < 40% observed (-12.2 pp); < adjusted (-12.2 pp)
-   Adjacent ranks: 40% < 50% observed (-11.8 pp); < adjusted (-11.7 pp); 50% < 60% observed (-3.5 pp); < adjusted (-3.6 pp); 60% < 70% observed (-6.5 pp); < adjusted (-7.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1291 fixtures, 3869 selection-outcome observations | frozen 12, walk-forward 3857
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 29/77 (37.7% observed), mean raw 33.7%, gap +4.0 pp → 36.8% (+6.8 pp; obs rank 7, adj rank 7)
-   Bands: 40% 175/396 (44.2% observed), mean raw 39.7%, gap +4.4 pp → 44.1% (+4.1 pp; obs rank 6, adj rank 6); 50% 184/386 (47.7% observed), mean raw 50.0%, gap -2.3 pp → 47.7% (-2.3 pp; obs rank 5, adj rank 5); 60% 333/560 (59.5% observed), mean raw 60.4%, gap -1.0 pp → 59.5% (-0.5 pp; obs rank 4, adj rank 4); 70% 712/993 (71.7% observed), mean raw 70.8%, gap +0.9 pp → 71.7% (+1.7 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1091/1390 (78.5% observed), mean raw 79.5%, gap -1.0 pp → 78.5% (-1.5 pp; obs rank 2, adj rank 2); 90% 56/67 (83.6% observed), mean raw 86.0%, gap -2.4 pp → 84.4% (-5.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.5 pp | max direct-band gap: 4.4 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-6.5 pp); < adjusted (-7.3 pp); 40% < 50% observed (-3.5 pp); < adjusted (-3.6 pp); 50% < 60% observed (-11.8 pp); < adjusted (-11.7 pp)
-   Adjacent ranks: 60% < 70% observed (-12.2 pp); < adjusted (-12.2 pp); 70% < 80% observed (-6.8 pp); < adjusted (-6.8 pp); 80% < 90% observed (-5.1 pp); < adjusted (-5.9 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1289 fixtures, 2580 selection-outcome observations | frozen 7, walk-forward 2573
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/16 (12.5% observed), mean raw 23.0%, gap -10.5 pp → 15.4% (-4.6 pp; obs rank 7, adj rank 7); 30% 109/318 (34.3% observed), mean raw 31.4%, gap +2.8 pp → 34.1% (+4.1 pp; obs rank 6, adj rank 6)
-   Bands: 40% 322/655 (49.2% observed), mean raw 40.0%, gap +9.2 pp → 49.0% (+9.0 pp; obs rank 5, adj rank 5); 50% 300/600 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 333/656 (50.8% observed), mean raw 60.0%, gap -9.2 pp → 50.9% (-9.1 pp; obs rank 3, adj rank 3); 70% 211/319 (66.1% observed), mean raw 68.6%, gap -2.5 pp → 66.3% (-3.7 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/16 (87.5% observed), mean raw 77.0%, gap +10.5 pp → 84.6% (+4.6 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.5 pp | max direct-band gap: 10.5 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-21.8 pp); < adjusted (-18.8 pp); 30% < 40% observed (-14.9 pp); < adjusted (-14.9 pp); 40% < 50% observed (-0.8 pp); < adjusted (-1.0 pp)
-   Adjacent ranks: 50% < 60% observed (-0.8 pp); < adjusted (-0.9 pp); 60% < 70% observed (-15.4 pp); < adjusted (-15.4 pp); 70% < 80% observed (-21.4 pp); < adjusted (-18.4 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 1289 fixtures, 2578 selection-outcome observations | frozen 3, walk-forward 2575
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 73/189 (38.6% observed), mean raw 32.1%, gap +6.5 pp → 38.2% (+8.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 301/660 (45.6% observed), mean raw 40.4%, gap +5.2 pp → 45.5% (+5.5 pp; obs rank 4, adj rank 4); 50% 440/880 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 359/660 (54.4% observed), mean raw 59.6%, gap -5.2 pp → 54.5% (-5.5 pp; obs rank 2, adj rank 2); 70% 116/189 (61.4% observed), mean raw 67.9%, gap -6.5 pp → 61.8% (-8.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.6 pp | max direct-band gap: 6.5 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-7.0 pp); < adjusted (-7.3 pp); 40% < 50% observed (-4.4 pp); < adjusted (-4.5 pp); 50% < 60% observed (-4.4 pp); < adjusted (-4.5 pp)
-   Adjacent ranks: 60% < 70% observed (-7.0 pp); < adjusted (-7.3 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1289 fixtures, 7736 selection-outcome observations | frozen 2, walk-forward 7734
-   Bands: 0% 28/444 (6.3% observed), mean raw 4.0%, gap +2.3 pp → 6.2% (+6.2 pp; obs rank 6, adj rank 6); 10% 361/3425 (10.5% observed), mean raw 9.9%, gap +0.6 pp → 10.5% (+0.5 pp; obs rank 5, adj rank 5); 20% 474/2488 (19.1% observed), mean raw 19.4%, gap -0.4 pp → 19.1% (-0.9 pp; obs rank 4, adj rank 4); 30% 276/960 (28.7% observed), mean raw 28.9%, gap -0.2 pp → 28.8% (-1.2 pp; obs rank 3, adj rank 3)
-   Bands: 40% 107/328 (32.6% observed), mean raw 39.1%, gap -6.5 pp → 32.8% (-7.2 pp; obs rank 2, adj rank 2); 50% 43/89 (48.3% observed), mean raw 48.0%, gap +0.3 pp → 48.5% (-1.5 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.7%, gap -5.7 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 0.8 pp | max direct-band gap: 6.5 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-4.2 pp); < adjusted (-4.4 pp); 10% < 20% observed (-8.5 pp); < adjusted (-8.5 pp); 20% < 30% observed (-9.7 pp); < adjusted (-9.7 pp)
-   Adjacent ranks: 30% < 40% observed (-3.9 pp); < adjusted (-4.1 pp); 40% < 50% observed (-15.7 pp); < adjusted (-15.6 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 1289 fixtures, 7734 selection-outcome observations | frozen 0, walk-forward 7734 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 18/527 (3.4% observed), mean raw 3.3%, gap +0.1 pp → 3.4% (+3.4 pp; obs rank 6, adj rank 6); 10% 305/2901 (10.5% observed), mean raw 10.2%, gap +0.3 pp → 10.5% (+0.5 pp; obs rank 5, adj rank 5); 20% 606/3009 (20.1% observed), mean raw 19.0%, gap +1.2 pp → 20.1% (+0.1 pp; obs rank 4, adj rank 4); 30% 263/1000 (26.3% observed), mean raw 29.1%, gap -2.8 pp → 26.3% (-3.7 pp; obs rank 3, adj rank 3)
-   Bands: 40% 91/285 (31.9% observed), mean raw 38.1%, gap -6.2 pp → 32.2% (-7.8 pp; obs rank 2, adj rank 2); 50% 6/12 (50.0% observed), mean raw 46.5%, gap +3.5 pp → 50.0% (+0.0 pp; obs rank 1, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 6.2 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-7.1 pp); < adjusted (-7.2 pp); 10% < 20% observed (-9.6 pp); < adjusted (-9.6 pp); 20% < 30% observed (-6.2 pp); < adjusted (-6.2 pp)
-   Adjacent ranks: 30% < 40% observed (-5.6 pp); < adjusted (-5.9 pp); 40% < 50% observed (-18.1 pp); < adjusted (-17.8 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 1291 fixtures, 12894 selection-outcome observations | frozen 22, walk-forward 12872 | markets: 1x2 3867, over25 2580, btts 2578, double_chance 3869
-   Bands: 0% n=0; raw; 10% 11/67 (16.4% observed), mean raw 14.0%, gap +2.4 pp → 15.6% (+5.6 pp; obs rank 9, adj rank 9); 20% 301/1404 (21.4% observed), mean raw 20.6%, gap +0.9 pp → 21.4% (+1.4 pp; obs rank 8, adj rank 8); 30% 492/1577 (31.2% observed), mean raw 30.2%, gap +1.0 pp → 31.2% (+1.2 pp; obs rank 7, adj rank 7)
-   Bands: 40% 1025/2271 (45.1% observed), mean raw 40.0%, gap +5.2 pp → 45.1% (+5.1 pp; obs rank 6, adj rank 6); 50% 1126/2252 (50.0% observed), mean raw 50.0%, gap -0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1246/2272 (54.8% observed), mean raw 60.0%, gap -5.2 pp → 54.9% (-5.1 pp; obs rank 4, adj rank 4); 70% 1087/1578 (68.9% observed), mean raw 69.8%, gap -0.9 pp → 68.9% (-1.1 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1105/1406 (78.6% observed), mean raw 79.5%, gap -0.9 pp → 78.6% (-1.4 pp; obs rank 2, adj rank 2); 90% 56/67 (83.6% observed), mean raw 86.0%, gap -2.4 pp → 84.4% (-5.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.3 pp | max direct-band gap: 5.2 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-5.0 pp); < adjusted (-5.8 pp); 20% < 30% observed (-9.8 pp); < adjusted (-9.8 pp); 30% < 40% observed (-13.9 pp); < adjusted (-13.9 pp)
-   Adjacent ranks: 40% < 50% observed (-4.9 pp); < adjusted (-4.9 pp); 50% < 60% observed (-4.8 pp); < adjusted (-4.9 pp); 60% < 70% observed (-14.0 pp); < adjusted (-14.0 pp)
-   Adjacent ranks: 70% < 80% observed (-9.7 pp); < adjusted (-9.7 pp); 80% < 90% observed (-5.0 pp); < adjusted (-5.8 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 420 fixtures, 839 selection-outcome observations | frozen 24, walk-forward 815
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/12 (8.3% observed), mean raw 23.3%, gap -14.9 pp → 13.6% (-6.4 pp; obs rank 7, adj rank 7); 30% 29/90 (32.2% observed), mean raw 30.9%, gap +1.3 pp → 32.0% (+2.0 pp; obs rank 6, adj rank 6)
-   Bands: 40% 69/192 (35.9% observed), mean raw 40.3%, gap -4.4 pp → 36.1% (-3.9 pp; obs rank 5, adj rank 5); 50% 125/250 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 123/191 (64.4% observed), mean raw 59.7%, gap +4.7 pp → 64.2% (+4.2 pp; obs rank 3, adj rank 3); 70% 59/89 (66.3% observed), mean raw 69.1%, gap -2.8 pp → 66.7% (-3.3 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/15 (93.3% observed), mean raw 76.7%, gap +16.6 pp → 88.0% (+8.0 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.0 pp | max direct-band gap: 16.6 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-23.9 pp); < adjusted (-18.4 pp); 30% < 40% observed (-3.7 pp); < adjusted (-4.1 pp); 40% < 50% observed (-14.1 pp); < adjusted (-13.9 pp)
-   Adjacent ranks: 50% < 60% observed (-14.4 pp); < adjusted (-14.2 pp); 60% < 70% observed (-1.9 pp); < adjusted (-2.5 pp); 70% < 80% observed (-27.0 pp); < adjusted (-21.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 419 fixtures, 1676 selection-outcome observations | frozen 0, walk-forward 1676 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 24/134 (17.9% observed), mean raw 1.2%, gap +16.7 pp → 16.7% (+16.7 pp; obs rank 6, adj rank 6); 10% 26/122 (21.3% observed), mean raw 10.2%, gap +11.1 pp → 20.5% (+10.5 pp; obs rank 5, adj rank 5); 20% 112/462 (24.2% observed), mean raw 21.0%, gap +3.3 pp → 24.2% (+4.2 pp; obs rank 4, adj rank 4); 30% 174/699 (24.9% observed), mean raw 29.6%, gap -4.8 pp → 25.0% (-5.0 pp; obs rank 3, adj rank 3)
-   Bands: 40% 80/247 (32.4% observed), mean raw 38.5%, gap -6.1 pp → 32.7% (-7.3 pp; obs rank 1, adj rank 2); 50% 3/12 (25.0% observed), mean raw 47.9%, gap -22.9 pp → 36.4% (-13.6 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.1 pp | max direct-band gap: 22.9 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.4 pp); < adjusted (-3.8 pp); 10% < 20% observed (-2.9 pp); < adjusted (-3.7 pp); 20% < 30% observed (-0.7 pp); < adjusted (-0.8 pp)
-   Adjacent ranks: 30% < 40% observed (-7.5 pp); < adjusted (-7.7 pp); 40% > 50% observed (+7.4 pp); < adjusted (-3.7 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 32.4% > 50% 25.0% (+7.4 pp; adjusted 32.7% vs 36.4%)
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
- nhl:winner: active | 556 fixtures, 1112 selection-outcome observations | frozen 4, walk-forward 1108
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 28/70 (40.0% observed), mean raw 32.0%, gap +8.0 pp → 38.8% (+8.8 pp; obs rank 5, adj rank 5)
-   Bands: 40% 123/298 (41.3% observed), mean raw 41.0%, gap +0.3 pp → 41.2% (+1.2 pp; obs rank 4, adj rank 4); 50% 186/372 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 175/298 (58.7% observed), mean raw 59.0%, gap -0.3 pp → 58.8% (-1.2 pp; obs rank 2, adj rank 2); 70% 42/70 (60.0% observed), mean raw 68.0%, gap -8.0 pp → 61.3% (-8.8 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.3 pp | max direct-band gap: 8.0 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-1.3 pp); < adjusted (-2.5 pp); 40% < 50% observed (-8.7 pp); < adjusted (-8.8 pp); 50% < 60% observed (-8.7 pp); < adjusted (-8.8 pp)
-   Adjacent ranks: 60% < 70% observed (-1.3 pp); < adjusted (-2.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 556 fixtures, 2224 selection-outcome observations | frozen 0, walk-forward 2224 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/87 (23.0% observed), mean raw 1.4%, gap +21.6 pp → 20.6% (+20.6 pp; obs rank 6, adj rank 6); 10% 38/162 (23.5% observed), mean raw 10.9%, gap +12.6 pp → 22.7% (+12.7 pp; obs rank 5, adj rank 5); 20% 187/785 (23.8% observed), mean raw 20.9%, gap +2.9 pp → 23.8% (+3.8 pp; obs rank 4, adj rank 4); 30% 239/935 (25.6% observed), mean raw 29.4%, gap -3.8 pp → 25.6% (-4.4 pp; obs rank 3, adj rank 3)
-   Bands: 40% 69/244 (28.3% observed), mean raw 38.2%, gap -10.0 pp → 28.7% (-11.3 pp; obs rank 1, adj rank 2); 50% 3/11 (27.3% observed), mean raw 47.3%, gap -20.0 pp → 38.1% (-11.9 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.6 pp | max direct-band gap: 21.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-0.5 pp); < adjusted (-2.1 pp); 10% < 20% observed (-0.4 pp); < adjusted (-1.1 pp); 20% < 30% observed (-1.7 pp); < adjusted (-1.8 pp)
-   Adjacent ranks: 30% < 40% observed (-2.7 pp); < adjusted (-3.1 pp); 40% > 50% observed (+1.0 pp); < adjusted (-9.4 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 28.3% > 50% 27.3% (+1.0 pp; adjusted 28.7% vs 38.1%)

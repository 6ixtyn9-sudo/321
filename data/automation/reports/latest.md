# Sports automation report

Run: **2026-12-31 11:17 SAST** · auto · live · horizon 3 day(s)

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
| 2026-12-31 17:10 | Saudi Pro League | Al Kholood – Al Hazem | Over 2.5 goals (3 or more) | 67.1% | 59.9% | +7.2 pp | **⚪ PENDING** |
| 2026-12-31 19:00 | Saudi Pro League | Al Ittihad – Al Taawoun | Al Ittihad or draw | 83.6% | 69.3% | +14.3 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Atlanta Hawks – Milwaukee Bucks | Match winner: Atlanta Hawks | 78.0% | 51.1% | +26.9 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Cleveland Cavaliers – LA Clippers | Match winner: Cleveland Cavaliers | 69.6% | 51.1% | +18.4 pp | **⚪ PENDING** |
| 2026-12-31 22:00 | NBA | Indiana Pacers – Orlando Magic | Match winner: Indiana Pacers | 61.4% | 51.1% | +10.2 pp | **⚪ PENDING** |
| 2026-12-31 23:00 | NBA | Minnesota Timberwolves – Denver Nuggets | Match winner: Minnesota Timberwolves | 60.0% | 51.1% | +8.9 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| Central Coast Mariners FC – Melbourne City FC | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=57 W41/L16 win 71.9% vs model 71.6% (delta +0.4pp)
  nba: n=23 W20/L3 (collecting — delta hidden until n≥30)
  nfl: n=1 W1/L0 (collecting — delta hidden until n≥30)
  nhl: n=4 W2/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=6 W2/L4 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=41 W34/L7 win 82.9% vs model 76.6% (delta +6.4pp)
  over25: n=5 W3/L2 (collecting — delta hidden until n≥30)
  winner: n=28 W23/L5 (collecting — delta hidden until n≥30)
Model probability:
  model <60%: n=12 W4/L8 (collecting — delta hidden until n≥30)
  model 60-70%: n=26 W20/L6 (collecting — delta hidden until n≥30)
  model 70-80%: n=42 W36/L6 win 85.7% vs model 75.9% (delta +9.8pp)
  model 80%+: n=5 W4/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=45 W33/L12 win 73.3% vs model 68.3% (delta +5.0pp)
  away: n=28 W26/L2 (collecting — delta hidden until n≥30)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=22 W12/L10 (collecting — delta hidden until n≥30)
  edge 10-20pp: n=48 W40/L8 win 83.3% vs model 67.3% (delta +16.1pp)
  edge 20pp+: n=15 W12/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=49 W34/L15 win 69.4% vs model 68.3% (delta +1.1pp)
  calibration -2..+2pp: n=25 W19/L6 (collecting — delta hidden until n≥30)
  calibration >+2pp: n=11 W11/L0 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=13 W13/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=1 W0/L1 (collecting — delta hidden until n≥30)
  model >10pp above price: n=4 W3/L1 (collecting — delta hidden until n≥30)
  unpriced: n=67 W48/L19 win 71.6% vs model 69.3% (delta +2.3pp)
Opponent table position (window):
  middle half: n=4 W3/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=7 W7/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Backed table position (window):
  top quartile: n=4 W4/L0 (collecting — delta hidden until n≥30)
  middle half: n=6 W5/L1 (collecting — delta hidden until n≥30)
  bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=74 W54/L20 win 73.0% vs model 68.8% (delta +4.2pp)
Table-position gap:
  backed 5+ places higher: n=7 W7/L0 (collecting — delta hidden until n≥30)
  within 4 places: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=6 W6/L0 (collecting — delta hidden until n≥30)
  both in bottom quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=4 W3/L1 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  under -2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  -2..2: n=9 W8/L1 (collecting — delta hidden until n≥30)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=8 W7/L1 (collecting — delta hidden until n≥30)
  over 3: n=3 W3/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=10 W9/L1 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=5 W4/L1 (collecting — delta hidden until n≥30)
  opponent won last meeting: n=1 W1/L0 (collecting — delta hidden until n≥30)
  last meeting drawn: n=1 W1/L0 (collecting — delta hidden until n≥30)
  never met in window: n=4 W4/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=12 W5/L7 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=0 W0/L0 (collecting (n=0))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=26 W12/L14 (collecting (n=26))
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=0 W0/L0 (collecting (n=0))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=1 W1/L0 (collecting (n=1))
Rest stamp coverage: 1/85 settled picks carry rest_days (1%)
```


## Coverage / no prediction

Discovered **23** ESPN leagues; selected **23**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **Liga FPD**: 65 fixtures parsed; 65 finished; 0 scheduled; snapshot `9e6eb2027b49`
- **A-League Men**: 57 fixtures parsed; 52 finished; 4 scheduled; snapshot `3ab86c86b711`
- **A-League Women**: 47 fixtures parsed; 43 finished; 4 scheduled; snapshot `73284678b449`
- **Saudi Pro League**: 117 fixtures parsed; 108 finished; 9 scheduled; snapshot `3fb8043f5d95`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `9f49abcb59a4`
- **English Premier League**: 168 fixtures parsed; 160 finished; 8 scheduled; snapshot `2a691367892f`
- **EFL Championship**: 256 fixtures parsed; 244 finished; 12 scheduled; snapshot `f4603374297e`
- **EFL League One**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `c3cbbe74bb5c`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 12 scheduled; snapshot `6fdf5e604223`
- **LALIGA**: 146 fixtures parsed; 142 finished; 4 scheduled; snapshot `cb879a7841ba`
- **Serie A**: 145 fixtures parsed; 140 finished; 5 scheduled; snapshot `46b07b0cd368`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `66fe4dee0f02`
- **Ligue 1**: 113 fixtures parsed; 108 finished; 5 scheduled; snapshot `70cd62bfe68e`
- **SPFL Premiership**: 108 fixtures parsed; 104 finished; 4 scheduled; snapshot `5b2665c42ce6`
- **Liga Portugal**: 109 fixtures parsed; 108 finished; 1 scheduled; snapshot `496f72f76955`
- **LALIGA 2**: 180 fixtures parsed; 176 finished; 4 scheduled; snapshot `efae6e7a4e45`
- **Ligue 2**: 105 fixtures parsed; 99 finished; 6 scheduled; snapshot `c10ad63145b4`
- **National League**: 242 fixtures parsed; 230 finished; 12 scheduled; snapshot `a70271a6a8ad`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `cb5b9725ebcd`
- **Indian Football League**: 42 fixtures parsed; 41 finished; 1 scheduled; snapshot `3ce6dde0e813`
- **NBA**: 513 fixtures parsed; 497 finished; 16 scheduled; snapshot `5a930723b536`
- **NFL**: 242 fixtures parsed; 240 finished; 2 scheduled; snapshot `abfb49008f55`
- **NHL**: 656 fixtures parsed; 641 finished; 15 scheduled; snapshot `8b3098593cdb`
- Auckland FC – Adelaide United FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 18:00 SAST); not frozen yet
- Western Sydney Wanderers FC – Macarthur FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 22:00 SAST); not frozen yet
- Wellington Phoenix – Newcastle Jets (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 18:00 SAST); not frozen yet
- Sydney FC – Brisbane Roar FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-01 22:40 SAST); not frozen yet
- Central Coast Mariners – Melbourne City (A-League Women): not scheduled: finished
- Newcastle Jets  – Wellington Phoenix (A-League Women): freeze opens 12 hours before kickoff (2026-12-31 20:00 SAST); not frozen yet
- Sydney FC  – Brisbane Roar (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 19:50 SAST); not frozen yet
- Canberra United  – Melbourne Victory  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 20:00 SAST); not frozen yet
- Western Sydney  – Adelaide United  (A-League Women): freeze opens 12 hours before kickoff (2027-01-01 21:00 SAST); not frozen yet
- Al Ettifaq – Al Fayha (Saudi Pro League): no market clears its probability, baseline-edge and evidence gates
- Abha – Al Fateh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 02:50 SAST); not frozen yet
- Neom SC – Al Ahli (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 04:00 SAST); not frozen yet
- Al Nassr – Al Hilal (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-01 06:30 SAST); not frozen yet
- Al Faisaly – Al Riyadh (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 03:30 SAST); not frozen yet
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
- Felgueiras 1932 – Estrela (Taca de Portugal): insufficient prior league or venue samples (30 league, 3 per venue)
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
- … 94 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 92 · won 64 · lost 21 · pending/held 7 · void 0.
Live accuracy basis: settled frozen picks only (85 settled, 34 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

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
- soccer:double_chance: active | 1309 fixtures, 3925 selection-outcome observations | frozen 10, walk-forward 3915
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 31/83 (37.3% observed), mean raw 33.7%, gap +3.6 pp → 36.6% (+6.6 pp; obs rank 7, adj rank 7)
-   Bands: 40% 168/396 (42.4% observed), mean raw 39.7%, gap +2.7 pp → 42.4% (+2.4 pp; obs rank 6, adj rank 6); 50% 192/397 (48.4% observed), mean raw 50.2%, gap -1.9 pp → 48.4% (-1.6 pp; obs rank 5, adj rank 5); 60% 335/560 (59.8% observed), mean raw 60.4%, gap -0.6 pp → 59.8% (-0.2 pp; obs rank 4, adj rank 4); 70% 734/1025 (71.6% observed), mean raw 70.8%, gap +0.8 pp → 71.6% (+1.6 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1101/1395 (78.9% observed), mean raw 79.5%, gap -0.6 pp → 78.9% (-1.1 pp; obs rank 2, adj rank 2); 90% 56/69 (81.2% observed), mean raw 86.0%, gap -4.8 pp → 82.3% (-7.7 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.8 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-5.1 pp); < adjusted (-5.8 pp); 40% < 50% observed (-5.9 pp); < adjusted (-6.0 pp); 50% < 60% observed (-11.5 pp); < adjusted (-11.4 pp)
-   Adjacent ranks: 60% < 70% observed (-11.8 pp); < adjusted (-11.8 pp); 70% < 80% observed (-7.3 pp); < adjusted (-7.3 pp); 80% < 90% observed (-2.2 pp); < adjusted (-3.3 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1308 fixtures, 2616 selection-outcome observations | frozen 5, walk-forward 2611
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 7/21 (33.3% observed), mean raw 23.3%, gap +10.1 pp → 29.0% (+9.0 pp; obs rank 7, adj rank 7); 30% 103/304 (33.9% observed), mean raw 31.6%, gap +2.3 pp → 33.8% (+3.8 pp; obs rank 6, adj rank 6)
-   Bands: 40% 315/653 (48.2% observed), mean raw 40.0%, gap +8.2 pp → 48.1% (+8.1 pp; obs rank 5, adj rank 5); 50% 330/660 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 338/654 (51.7% observed), mean raw 60.0%, gap -8.3 pp → 51.8% (-8.2 pp; obs rank 3, adj rank 3); 70% 202/304 (66.4% observed), mean raw 68.4%, gap -2.0 pp → 66.6% (-3.4 pp; obs rank 1, adj rank 2)
-   Bands: 80% 13/20 (65.0% observed), mean raw 76.8%, gap -11.8 pp → 70.0% (-10.0 pp; obs rank 2, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 4.8 pp | max direct-band gap: 11.8 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-0.5 pp); < adjusted (-4.7 pp); 30% < 40% observed (-14.4 pp); < adjusted (-14.4 pp); 40% < 50% observed (-1.8 pp); < adjusted (-1.9 pp)
-   Adjacent ranks: 50% < 60% observed (-1.7 pp); < adjusted (-1.8 pp); 60% < 70% observed (-14.8 pp); < adjusted (-14.8 pp); 70% > 80% observed (+1.4 pp); < adjusted (-3.4 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 70% 66.4% > 80% 65.0% (+1.4 pp; adjusted 66.6% vs 70.0%)
- soccer:btts: active | 1308 fixtures, 2616 selection-outcome observations | frozen 3, walk-forward 2613
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 77/197 (39.1% observed), mean raw 32.2%, gap +6.9 pp → 38.6% (+8.6 pp; obs rank 5, adj rank 5)
-   Bands: 40% 297/656 (45.3% observed), mean raw 40.5%, gap +4.8 pp → 45.2% (+5.2 pp; obs rank 4, adj rank 4); 50% 455/910 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 359/656 (54.7% observed), mean raw 59.5%, gap -4.8 pp → 54.8% (-5.2 pp; obs rank 2, adj rank 2); 70% 120/197 (60.9% observed), mean raw 67.8%, gap -6.9 pp → 61.4% (-8.6 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.5 pp | max direct-band gap: 6.9 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-6.2 pp); < adjusted (-6.5 pp); 40% < 50% observed (-4.7 pp); < adjusted (-4.8 pp); 50% < 60% observed (-4.7 pp); < adjusted (-4.8 pp)
-   Adjacent ranks: 60% < 70% observed (-6.2 pp); < adjusted (-6.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1308 fixtures, 7848 selection-outcome observations | frozen 2, walk-forward 7846
-   Bands: 0% 29/435 (6.7% observed), mean raw 4.0%, gap +2.7 pp → 6.5% (+6.5 pp; obs rank 7, adj rank 7); 10% 387/3610 (10.7% observed), mean raw 10.0%, gap +0.8 pp → 10.7% (+0.7 pp; obs rank 6, adj rank 6); 20% 441/2487 (17.7% observed), mean raw 19.4%, gap -1.6 pp → 17.7% (-2.3 pp; obs rank 5, adj rank 5); 30% 235/809 (29.0% observed), mean raw 28.9%, gap +0.2 pp → 29.1% (-0.9 pp; obs rank 4, adj rank 4)
-   Bands: 40% 136/342 (39.8% observed), mean raw 39.6%, gap +0.2 pp → 39.8% (-0.2 pp; obs rank 3, adj rank 3); 50% 73/155 (47.1% observed), mean raw 48.6%, gap -1.5 pp → 47.3% (-2.7 pp; obs rank 2, adj rank 2); 60% 7/10 (70.0% observed), mean raw 56.4%, gap +13.6 pp → 65.0% (+5.0 pp; obs rank 1, adj rank 1); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 13.6 pp | supported bands: 7/11.
-   Adjacent ranks: 0% < 10% observed (-4.1 pp); < adjusted (-4.2 pp); 10% < 20% observed (-7.0 pp); < adjusted (-7.0 pp); 20% < 30% observed (-11.3 pp); < adjusted (-11.3 pp)
-   Adjacent ranks: 30% < 40% observed (-10.7 pp); < adjusted (-10.7 pp); 40% < 50% observed (-7.3 pp); < adjusted (-7.5 pp); 50% < 60% observed (-22.9 pp); < adjusted (-17.7 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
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
- soccer:all: active | 1309 fixtures, 13081 selection-outcome observations | frozen 18, walk-forward 13063 | markets: 1x2 3924, over25 2616, btts 2616, double_chance 3925
-   Bands: 0% n=0; raw; 10% 13/70 (18.6% observed), mean raw 14.0%, gap +4.5 pp → 17.5% (+7.5 pp; obs rank 9, adj rank 9); 20% 301/1414 (21.3% observed), mean raw 20.6%, gap +0.7 pp → 21.3% (+1.3 pp; obs rank 8, adj rank 8); 30% 502/1609 (31.2% observed), mean raw 30.2%, gap +1.0 pp → 31.2% (+1.2 pp; obs rank 7, adj rank 7)
-   Bands: 40% 1005/2265 (44.4% observed), mean raw 40.0%, gap +4.4 pp → 44.4% (+4.4 pp; obs rank 6, adj rank 6); 50% 1182/2364 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1260/2266 (55.6% observed), mean raw 60.0%, gap -4.4 pp → 55.6% (-4.4 pp; obs rank 4, adj rank 4); 70% 1108/1609 (68.9% observed), mean raw 69.8%, gap -0.9 pp → 68.9% (-1.1 pp; obs rank 3, adj rank 3)
-   Bands: 80% 1114/1415 (78.7% observed), mean raw 79.4%, gap -0.7 pp → 78.7% (-1.3 pp; obs rank 2, adj rank 2); 90% 56/69 (81.2% observed), mean raw 86.0%, gap -4.8 pp → 82.3% (-7.7 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.9 pp | max direct-band gap: 4.8 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-2.7 pp); < adjusted (-3.8 pp); 20% < 30% observed (-9.9 pp); < adjusted (-9.9 pp); 30% < 40% observed (-13.2 pp); < adjusted (-13.2 pp)
-   Adjacent ranks: 40% < 50% observed (-5.6 pp); < adjusted (-5.6 pp); 50% < 60% observed (-5.6 pp); < adjusted (-5.6 pp); 60% < 70% observed (-13.3 pp); < adjusted (-13.2 pp)
-   Adjacent ranks: 70% < 80% observed (-9.9 pp); < adjusted (-9.9 pp); 80% < 90% observed (-2.4 pp); < adjusted (-3.5 pp)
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
-   Bands: 0% 38/218 (17.4% observed), mean raw 0.8%, gap +16.6 pp → 16.7% (+16.7 pp; obs rank 6, adj rank 6); 10% 53/273 (19.4% observed), mean raw 10.8%, gap +8.6 pp → 19.1% (+9.1 pp; obs rank 5, adj rank 5); 20% 107/505 (21.2% observed), mean raw 20.1%, gap +1.1 pp → 21.2% (+1.2 pp; obs rank 4, adj rank 4); 30% 185/673 (27.5% observed), mean raw 30.5%, gap -3.0 pp → 27.5% (-2.5 pp; obs rank 3, adj rank 3)
-   Bands: 40% 148/479 (30.9% observed), mean raw 38.7%, gap -7.8 pp → 31.1% (-8.9 pp; obs rank 2, adj rank 2); 50% 20/58 (34.5% observed), mean raw 48.5%, gap -14.0 pp → 36.8% (-13.2 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.5%, gap -5.5 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.9 pp | max direct-band gap: 16.6 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.0 pp); < adjusted (-2.4 pp); 10% < 20% observed (-1.8 pp); < adjusted (-2.1 pp); 20% < 30% observed (-6.3 pp); < adjusted (-6.4 pp)
-   Adjacent ranks: 30% < 40% observed (-3.4 pp); < adjusted (-3.6 pp); 40% < 50% observed (-3.6 pp); < adjusted (-5.7 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.

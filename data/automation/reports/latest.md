# Sports automation report

Run: **2026-12-29 23:17 SAST** · auto · live · horizon 3 day(s)

Model status: 321 is not proven optimal; NBA/NFL/NHL are experimental; probability feedback is active but not independently validated on live outcomes.

Sports: 321, Basketball · NBA, American football · NFL, Ice hockey · NHL.

## Picks

One human-readable file per SAST kickoff date:
- `data/PICKS_2026-12-27.txt`
- `data/PICKS_2026-12-28.txt`
- `data/PICKS_2026-12-29.txt`
- `data/PICKS_2026-12-30.txt`
- `data/PICKS_2026-12-31.txt`
- `data/PICKS_2026-12-27_TICKET.txt`
- `data/PICKS_2026-12-28_TICKET.txt`
- `data/PICKS_2026-12-29_TICKET.txt`
- `data/PICKS_2026-12-30_TICKET.txt`
- `data/PICKS_2026-12-31_TICKET.txt`

New picks freeze between 12 hours and 60 minutes before kickoff; existing decisions never rotate.

**10 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2026-12-30 02:00 | NBA | Atlanta Hawks – Chicago Bulls | Match winner: Atlanta Hawks | 62.8% | 50.3% | +12.5 pp | **⚪ PENDING** |
| 2026-12-30 02:00 | NBA | Indiana Pacers – LA Clippers | Match winner: Indiana Pacers | 71.2% | 50.3% | +21.0 pp | **⚪ PENDING** |
| 2026-12-30 03:00 | NBA | Dallas Mavericks – Miami Heat | Match winner: Dallas Mavericks | 63.4% | 50.3% | +13.2 pp | **⚪ PENDING** |
| 2026-12-30 03:00 | NBA | Oklahoma City Thunder – Milwaukee Bucks | Match winner: Oklahoma City Thunder | 79.3% | 50.3% | +29.0 pp | **⚪ PENDING** |
| 2026-12-30 05:00 | NBA | Portland Trail Blazers – Brooklyn Nets | Match winner: Portland Trail Blazers | 62.6% | 50.3% | +12.3 pp | **⚪ PENDING** |
| 2026-12-30 05:00 | NBA | Sacramento Kings – Philadelphia 76ers | Match winner: Philadelphia 76ers | 63.3% | 49.7% | +13.5 pp | **⚪ PENDING** |
| 2026-12-30 05:00 | NHL | Anaheim Ducks – Toronto Maple Leafs | Match winner: Anaheim Ducks | 60.9% | 52.8% | +8.2 pp | **⚪ PENDING** |
| 2026-12-30 05:30 | NBA | Los Angeles Lakers – Houston Rockets | Match winner: Los Angeles Lakers | 62.3% | 50.3% | +12.0 pp | **⚪ PENDING** |
| 2026-12-30 07:50 | A-League Women | Brisbane Roar – Perth Glory | Perth Glory or draw | 77.0% | 62.5% | +14.5 pp | **⚪ PENDING** |
| 2026-12-30 10:40 | A-League Men | Brisbane Roar FC – Perth Glory FC | Both teams to score: no | 58.3% | 39.9% | +18.4 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| West Bromwich Albion – Preston North End | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Watford – Wolverhampton Wanderers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Norwich City – Charlton Athletic | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Millwall – Portsmouth | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Middlesbrough – Bolton Wanderers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Derby County – Sheffield United | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Bristol City – Stoke City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Birmingham City – Cardiff City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Reading – Peterborough United | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Wigan Athletic – Notts County | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Sheffield Wednesday – Mansfield Town | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Bromley – Oxford United | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Blackpool – Bradford City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Barnsley – Burton Albion | **⚪ PENDING** | — | ESPN has no full-time result yet |
| AFC Wimbledon – Luton Town | **⚪ PENDING** | — | ESPN has no full-time result yet |
| York City – Fleetwood Town | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Swindon Town – Exeter City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Rochdale – Salford City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Port Vale – Bristol Rovers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Newport County – Shrewsbury Town | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Grimsby Town – Oldham Athletic | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Accrington Stanley – Rotherham United | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Wealdstone – Eastleigh | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Forest Green Rovers – Solihull Moors | **🟢 WON** | 6–0 | espn |
| Boston United – Harrogate Town | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Tottenham Hotspur – Brighton & Hove Albion | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Hull City – Leeds United | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Everton – Manchester City | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Benfica – Sporting CP | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Casa Pia – FC Famalicao | **🟢 WON** | 2–2 | espn |

## Factor census (settled picks)

```
Sport:
  soccer: n=17 W14/L3 win 82.3% vs model 72.4% (delta +9.9pp)
  nba: n=13 W10/L3 win 76.9% vs model 64.3% (delta +12.6pp)
  nfl: n=1 W1/L0 win 100.0% vs model 68.1% (delta +31.9pp) †
  nhl: n=2 W1/L1 win 50.0% vs model 62.1% (delta -12.0pp) †
Market:
  1x2: n=3 W1/L2 win 33.3% vs model 63.4% (delta -30.1pp) †
  double_chance: n=12 W11/L1 win 91.7% vs model 75.8% (delta +15.8pp)
  over25: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
  winner: n=16 W12/L4 win 75.0% vs model 64.3% (delta +10.7pp)
Model probability:
  model <60%: n=2 W1/L1 win 50.0% vs model 56.9% (delta -6.9pp) †
  model 60-70%: n=16 W11/L5 win 68.8% vs model 62.5% (delta +6.3pp)
  model 70-80%: n=14 W13/L1 win 92.9% vs model 76.0% (delta +16.9pp)
  model 80%+: n=1 W1/L0 win 100.0% vs model 82.7% (delta +17.4pp) †
Backed side:
  home: n=23 W16/L7 win 69.6% vs model 66.8% (delta +2.7pp)
  away: n=8 W8/L0 win 100.0% vs model 74.0% (delta +26.0pp) †
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Edge over baseline:
  edge <10pp: n=7 W5/L2 win 71.4% vs model 71.2% (delta +0.3pp) †
  edge 10-20pp: n=20 W16/L4 win 80.0% vs model 65.6% (delta +14.4pp)
  edge 20pp+: n=6 W5/L1 win 83.3% vs model 74.8% (delta +8.5pp) †
Calibration adjustment:
  calibration <-2pp: n=21 W16/L5 win 76.2% vs model 67.2% (delta +9.0pp)
  calibration -2..+2pp: n=9 W7/L2 win 77.8% vs model 68.7% (delta +9.1pp) †
  calibration >+2pp: n=3 W3/L0 win 100.0% vs model 76.8% (delta +23.2pp) †
Price vs model:
  unpriced: n=33 W26/L7 win 78.8% vs model 68.5% (delta +10.3pp)
Opponent table position (window):
  no context stamp: n=33 W26/L7 win 78.8% vs model 68.5% (delta +10.3pp)
Backed table position (window):
  no context stamp: n=33 W26/L7 win 78.8% vs model 68.5% (delta +10.3pp)
Table-position gap:
  no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Motivation mismatch (window quartile):
  no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Rest advantage (backed minus opponent):
  unknown/no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Last-5 points advantage (backed minus opponent):
  unknown/no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Season progress at freeze (backed):
  unknown/no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
Last head-to-head meeting:
  no context stamp: n=31 W24/L7 win 77.4% vs model 68.7% (delta +8.7pp)
  no single backed team: n=2 W2/L0 win 100.0% vs model 65.2% (delta +34.8pp) †
```


## Coverage / no prediction

Discovered **15** ESPN leagues; selected **15**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **English Premier League**: 161 fixtures parsed; 151 finished; 7 scheduled; snapshot `4e128c2142d7`
- **EFL Championship**: 252 fixtures parsed; 241 finished; 0 scheduled; snapshot `07a63b3c735b`
- **A-League Men**: 53 fixtures parsed; 51 finished; 2 scheduled; snapshot `d61425bb40ce`
- **A-League Women**: 44 fixtures parsed; 41 finished; 2 scheduled; snapshot `d1a5e58edc87`
- **Liga Portugal**: 110 fixtures parsed; 108 finished; 1 scheduled; snapshot `661de36c77ed`
- **EFL League One**: 221 fixtures parsed; 209 finished; 0 scheduled; snapshot `97fac1d7e433`
- **EFL League Two**: 226 fixtures parsed; 214 finished; 0 scheduled; snapshot `2dfd5c225b0c`
- **National League**: 242 fixtures parsed; 240 finished; 0 scheduled; snapshot `d47f96549226`
- **SPFL Premiership**: 104 fixtures parsed; 98 finished; 6 scheduled; snapshot `eb1119680615`
- **Liga FPD**: 67 fixtures parsed; 66 finished; 1 scheduled; snapshot `066b5ea586d2`
- **Saudi Pro League**: 112 fixtures parsed; 109 finished; 3 scheduled; snapshot `fc1f9bf52715`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `86f07b1f93d9`
- **NBA**: 502 fixtures parsed; 482 finished; 20 scheduled; snapshot `29642c653936`
- **NFL**: 1 fixtures parsed; 1 finished; 0 scheduled; snapshot `961ac2e68e24`
- **NHL**: 646 fixtures parsed; 625 finished; 21 scheduled; snapshot `14a25418d4c5`
- Coventry City – Brentford (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Newcastle United – Nottingham Forest (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Manchester United – Sunderland (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Fulham – Arsenal (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Crystal Palace – AFC Bournemouth (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Ipswich Town – Chelsea (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Aston Villa – Liverpool (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Swansea City – Queens Park Rangers (EFL Championship): not scheduled: live
- Burnley – Lincoln City (EFL Championship): not scheduled: live
- Southampton – West Ham United (EFL Championship): not scheduled: live
- Central Coast Mariners FC – Melbourne City FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-30 22:00 SAST); not frozen yet
- Melbourne Victory  – Wellington Phoenix (A-League Women): not scheduled: postponed
- Central Coast Mariners – Melbourne City (A-League Women): freeze opens 12 hours before kickoff (2026-12-30 19:15 SAST); not frozen yet
- Estoril – Alverca (Liga Portugal): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Wycombe Wanderers – Stevenage (EFL League One): not scheduled: live
- Stockport County – Huddersfield Town (EFL League One): not scheduled: live
- Plymouth Argyle – Milton Keynes Dons (EFL League One): not scheduled: live
- Leyton Orient – Leicester City (EFL League One): not scheduled: live
- Cambridge United – Doncaster Rovers (EFL League One): not scheduled: live
- Walsall – Chesterfield (EFL League Two): not scheduled: live
- Northampton Town – Cheltenham Town (EFL League Two): not scheduled: live
- Gillingham – Barnet (EFL League Two): not scheduled: live
- Crewe Alexandra – Tranmere Rovers (EFL League Two): not scheduled: live
- Colchester United – Crawley Town (EFL League Two): not scheduled: live
- St Johnstone – Heart of Midlothian (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Rangers – Dundee (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Kilmarnock – Falkirk (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Hibernian – St Mirren (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Dundee United – Celtic (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Aberdeen – Motherwell (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Cartaginés – Saprissa (Liga FPD): freeze opens 12 hours before kickoff (2026-12-30 16:00 SAST); not frozen yet
- Al Ettifaq – Al Fayha (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 03:10 SAST); not frozen yet
- Al Kholood – Al Hazem (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 05:10 SAST); not frozen yet
- Al Ittihad – Al Taawoun (Saudi Pro League): freeze opens 12 hours before kickoff (2026-12-31 07:00 SAST); not frozen yet
- Felgueiras 1932 – Estrela (Taca de Portugal): freeze opens 12 hours before kickoff (2026-12-31 01:00 SAST); not frozen yet
- Charlotte Hornets – Orlando Magic (NBA): no market clears its probability, baseline-edge and evidence gates; best winner_total home & Under 226.5 at 29.2% (gate 40.0%), edge 1.2% vs 8.0% required
- Memphis Grizzlies – San Antonio Spurs (NBA): no market clears its probability, baseline-edge and evidence gates; best winner_total home & Over 226.5 at 24.7% (gate 40.0%), edge 2.5% vs 8.0% required
- Detroit Pistons – New Orleans Pelicans (NBA): freeze opens 12 hours before kickoff (2026-12-30 14:00 SAST); not frozen yet
- Toronto Raptors – Washington Wizards (NBA): freeze opens 12 hours before kickoff (2026-12-30 14:30 SAST); not frozen yet
- Chicago Bulls – Boston Celtics (NBA): freeze opens 12 hours before kickoff (2026-12-30 15:00 SAST); not frozen yet
- Phoenix Suns – Philadelphia 76ers (NBA): freeze opens 12 hours before kickoff (2026-12-30 16:00 SAST); not frozen yet
- Utah Jazz – New York Knicks (NBA): freeze opens 12 hours before kickoff (2026-12-30 16:00 SAST); not frozen yet
- Golden State Warriors – Houston Rockets (NBA): freeze opens 12 hours before kickoff (2026-12-30 17:00 SAST); not frozen yet
- Charlotte Hornets – San Antonio Spurs (NBA): freeze opens 12 hours before kickoff (2026-12-31 08:00 SAST); not frozen yet
- Atlanta Hawks – Milwaukee Bucks (NBA): freeze opens 12 hours before kickoff (2026-12-31 10:00 SAST); not frozen yet
- Cleveland Cavaliers – LA Clippers (NBA): freeze opens 12 hours before kickoff (2026-12-31 10:00 SAST); not frozen yet
- Indiana Pacers – Orlando Magic (NBA): freeze opens 12 hours before kickoff (2026-12-31 10:00 SAST); not frozen yet
- Minnesota Timberwolves – Denver Nuggets (NBA): freeze opens 12 hours before kickoff (2026-12-31 11:00 SAST); not frozen yet
- Florida Panthers – Nashville Predators (NHL): not scheduled: finished
- Washington Capitals – Edmonton Oilers (NHL): not scheduled: finished
- … 22 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 71 · won 26 · lost 7 · pending/held 38 · void 0.
Live accuracy basis: settled frozen picks only (33 settled, 4 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- soccer:1x2: active | 872 fixtures, 2616 selection-outcome observations | frozen 0, walk-forward 2616 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 4/41 (9.8% observed), mean raw 13.7%, gap -4.0 pp → 9.8% (-0.2 pp; obs rank 7, adj rank 7); 20% 199/907 (21.9% observed), mean raw 20.5%, gap +1.4 pp → 21.9% (+1.9 pp; obs rank 6, adj rank 6); 30% 197/711 (27.7% observed), mean raw 29.2%, gap -1.5 pp → 27.7% (-2.3 pp; obs rank 5, adj rank 5)
-   Bands: 40% 157/393 (39.9% observed), mean raw 39.6%, gap +0.3 pp → 40.0% (-0.0 pp; obs rank 4, adj rank 4); 50% 136/261 (52.1% observed), mean raw 50.0%, gap +2.1 pp → 52.0% (+2.0 pp; obs rank 3, adj rank 3); 60% 151/252 (59.9% observed), mean raw 60.4%, gap -0.5 pp → 59.9% (-0.1 pp; obs rank 1, adj rank 1); 70% 28/51 (54.9% observed), mean raw 66.1%, gap -11.2 pp → 57.4% (-12.6 pp; obs rank 2, adj rank 2)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.5 pp | max direct-band gap: 11.2 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-12.2 pp); < adjusted (-12.1 pp); 20% < 30% observed (-5.8 pp); < adjusted (-5.8 pp); 30% < 40% observed (-12.2 pp); < adjusted (-12.2 pp)
-   Adjacent ranks: 40% < 50% observed (-12.2 pp); < adjusted (-12.1 pp); 50% < 60% observed (-7.8 pp); < adjusted (-7.9 pp); 60% > 70% observed (+5.0 pp); > adjusted (+2.5 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 60% 59.9% > 70% 54.9% (+5.0 pp; adjusted 59.9% vs 57.4%)
- soccer:double_chance: active | 872 fixtures, 2616 selection-outcome observations | frozen 0, walk-forward 2616 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 23/51 (45.1% observed), mean raw 33.9%, gap +11.2 pp → 42.6% (+12.6 pp; obs rank 6, adj rank 6)
-   Bands: 40% 101/252 (40.1% observed), mean raw 39.6%, gap +0.5 pp → 40.1% (+0.1 pp; obs rank 7, adj rank 7); 50% 125/261 (47.9% observed), mean raw 50.0%, gap -2.1 pp → 48.0% (-2.0 pp; obs rank 5, adj rank 5); 60% 236/393 (60.1% observed), mean raw 60.4%, gap -0.3 pp → 60.0% (+0.0 pp; obs rank 4, adj rank 4); 70% 514/711 (72.3% observed), mean raw 70.8%, gap +1.5 pp → 72.3% (+2.3 pp; obs rank 3, adj rank 3)
-   Bands: 80% 708/907 (78.1% observed), mean raw 79.5%, gap -1.4 pp → 78.1% (-1.9 pp; obs rank 2, adj rank 2); 90% 37/41 (90.2% observed), mean raw 86.3%, gap +4.0 pp → 90.2% (+0.2 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.5 pp | max direct-band gap: 11.2 pp | supported bands: 7/11.
-   Adjacent ranks: 30% > 40% observed (+5.0 pp); > adjusted (+2.5 pp); 40% < 50% observed (-7.8 pp); < adjusted (-7.9 pp); 50% < 60% observed (-12.2 pp); < adjusted (-12.1 pp)
-   Adjacent ranks: 60% < 70% observed (-12.2 pp); < adjusted (-12.2 pp); 70% < 80% observed (-5.8 pp); < adjusted (-5.8 pp); 80% < 90% observed (-12.2 pp); < adjusted (-12.1 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 30% 45.1% > 40% 40.1% (+5.0 pp; adjusted 42.6% vs 40.1%)
- soccer:over25: active | 872 fixtures, 1744 selection-outcome observations | frozen 2, walk-forward 1742
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/8 (12.5% observed), mean raw 23.7%, gap -11.2 pp; raw (insufficient band evidence); 30% 81/218 (37.2% observed), mean raw 31.8%, gap +5.4 pp → 36.8% (+6.8 pp; obs rank 5, adj rank 5)
-   Bands: 40% 193/429 (45.0% observed), mean raw 40.1%, gap +4.9 pp → 44.9% (+4.9 pp; obs rank 4, adj rank 4); 50% 217/434 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 236/429 (55.0% observed), mean raw 59.9%, gap -4.9 pp → 55.1% (-4.9 pp; obs rank 2, adj rank 2); 70% 137/218 (62.8% observed), mean raw 68.2%, gap -5.4 pp → 63.2% (-6.8 pp; obs rank 1, adj rank 1)
-   Bands: 80% 7/8 (87.5% observed), mean raw 76.3%, gap +11.2 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.9 pp | max direct-band gap: 5.4 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-7.8 pp); < adjusted (-8.0 pp); 40% < 50% observed (-5.0 pp); < adjusted (-5.1 pp); 50% < 60% observed (-5.0 pp); < adjusted (-5.1 pp)
-   Adjacent ranks: 60% < 70% observed (-7.8 pp); < adjusted (-8.0 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 872 fixtures, 1744 selection-outcome observations | frozen 0, walk-forward 1744 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 46/126 (36.5% observed), mean raw 32.2%, gap +4.3 pp → 36.0% (+6.0 pp; obs rank 5, adj rank 5)
-   Bands: 40% 200/439 (45.6% observed), mean raw 40.5%, gap +5.1 pp → 45.4% (+5.4 pp; obs rank 4, adj rank 4); 50% 307/614 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 239/439 (54.4% observed), mean raw 59.5%, gap -5.1 pp → 54.6% (-5.4 pp; obs rank 2, adj rank 2); 70% 80/126 (63.5% observed), mean raw 67.8%, gap -4.3 pp → 64.0% (-6.0 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.2 pp | max direct-band gap: 5.1 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-9.1 pp); < adjusted (-9.4 pp); 40% < 50% observed (-4.4 pp); < adjusted (-4.6 pp); 50% < 60% observed (-4.4 pp); < adjusted (-4.6 pp)
-   Adjacent ranks: 60% < 70% observed (-9.1 pp); < adjusted (-9.4 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 872 fixtures, 5232 selection-outcome observations | frozen 0, walk-forward 5232 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 23/280 (8.2% observed), mean raw 4.1%, gap +4.1 pp → 7.9% (+7.9 pp; obs rank 6, adj rank 6); 10% 248/2409 (10.3% observed), mean raw 10.0%, gap +0.3 pp → 10.3% (+0.3 pp; obs rank 5, adj rank 5); 20% 310/1681 (18.4% observed), mean raw 19.4%, gap -0.9 pp → 18.5% (-1.5 pp; obs rank 4, adj rank 4); 30% 139/518 (26.8% observed), mean raw 28.7%, gap -1.9 pp → 26.9% (-3.1 pp; obs rank 3, adj rank 3)
-   Bands: 40% 97/230 (42.2% observed), mean raw 39.2%, gap +3.0 pp → 42.1% (+2.1 pp; obs rank 2, adj rank 2); 50% 51/108 (47.2% observed), mean raw 48.5%, gap -1.3 pp → 47.5% (-2.5 pp; obs rank 1, adj rank 1); 60% 4/6 (66.7% observed), mean raw 56.6%, gap +10.1 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.0 pp | max direct-band gap: 4.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.1 pp); < adjusted (-2.4 pp); 10% < 20% observed (-8.1 pp); < adjusted (-8.2 pp); 20% < 30% observed (-8.4 pp); < adjusted (-8.4 pp)
-   Adjacent ranks: 30% < 40% observed (-15.3 pp); < adjusted (-15.2 pp); 40% < 50% observed (-5.0 pp); < adjusted (-5.4 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 872 fixtures, 5232 selection-outcome observations | frozen 0, walk-forward 5232 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 11/352 (3.1% observed), mean raw 3.3%, gap -0.1 pp → 3.0% (+3.0 pp; obs rank 5, adj rank 5); 10% 194/1934 (10.0% observed), mean raw 10.2%, gap -0.1 pp → 10.0% (+0.0 pp; obs rank 4, adj rank 4); 20% 428/2090 (20.5% observed), mean raw 19.0%, gap +1.5 pp → 20.5% (+0.5 pp; obs rank 3, adj rank 3); 30% 185/683 (27.1% observed), mean raw 29.3%, gap -2.2 pp → 27.1% (-2.9 pp; obs rank 2, adj rank 2)
-   Bands: 40% 54/170 (31.8% observed), mean raw 38.3%, gap -6.5 pp → 32.2% (-7.8 pp; obs rank 1, adj rank 1); 50% 0/3 (0.0% observed), mean raw 46.1%, gap -46.1 pp; raw (insufficient band evidence); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 6.5 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-6.9 pp); < adjusted (-7.0 pp); 10% < 20% observed (-10.4 pp); < adjusted (-10.4 pp); 20% < 30% observed (-6.6 pp); < adjusted (-6.7 pp)
-   Adjacent ranks: 30% < 40% observed (-4.7 pp); < adjusted (-5.1 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 872 fixtures, 8720 selection-outcome observations | frozen 2, walk-forward 8718 | markets: 1x2 2616, over25 1744, btts 1744, double_chance 2616
-   Bands: 0% n=0; raw; 10% 4/41 (9.8% observed), mean raw 13.7%, gap -4.0 pp → 9.8% (-0.2 pp; obs rank 9, adj rank 9); 20% 200/915 (21.9% observed), mean raw 20.6%, gap +1.3 pp → 21.8% (+1.8 pp; obs rank 8, adj rank 8); 30% 347/1106 (31.4% observed), mean raw 30.3%, gap +1.1 pp → 31.4% (+1.4 pp; obs rank 7, adj rank 7)
-   Bands: 40% 651/1513 (43.0% observed), mean raw 40.0%, gap +3.0 pp → 43.0% (+3.0 pp; obs rank 6, adj rank 6); 50% 785/1570 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 862/1513 (57.0% observed), mean raw 60.0%, gap -3.0 pp → 57.0% (-3.0 pp; obs rank 4, adj rank 4); 70% 759/1106 (68.6% observed), mean raw 69.7%, gap -1.1 pp → 68.6% (-1.4 pp; obs rank 3, adj rank 3)
-   Bands: 80% 715/915 (78.1% observed), mean raw 79.4%, gap -1.3 pp → 78.2% (-1.8 pp; obs rank 2, adj rank 2); 90% 37/41 (90.2% observed), mean raw 86.3%, gap +4.0 pp → 90.2% (+0.2 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 4.0 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-12.1 pp); < adjusted (-12.0 pp); 20% < 30% observed (-9.5 pp); < adjusted (-9.5 pp); 30% < 40% observed (-11.7 pp); < adjusted (-11.6 pp)
-   Adjacent ranks: 40% < 50% observed (-7.0 pp); < adjusted (-7.0 pp); 50% < 60% observed (-7.0 pp); < adjusted (-7.0 pp); 60% < 70% observed (-11.7 pp); < adjusted (-11.6 pp)
-   Adjacent ranks: 70% < 80% observed (-9.5 pp); < adjusted (-9.5 pp); 80% < 90% observed (-12.1 pp); < adjusted (-12.0 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 404 fixtures, 804 selection-outcome observations | frozen 13, walk-forward 791
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/10 (10.0% observed), mean raw 23.1%, gap -13.1 pp → 15.0% (-5.0 pp; obs rank 7, adj rank 7); 30% 29/87 (33.3% observed), mean raw 30.9%, gap +2.4 pp → 33.0% (+3.0 pp; obs rank 6, adj rank 6)
-   Bands: 40% 68/182 (37.4% observed), mean raw 40.3%, gap -3.0 pp → 37.5% (-2.5 pp; obs rank 5, adj rank 5); 50% 121/242 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 115/183 (62.8% observed), mean raw 59.7%, gap +3.2 pp → 62.7% (+2.7 pp; obs rank 3, adj rank 3); 70% 58/88 (65.9% observed), mean raw 69.0%, gap -3.1 pp → 66.3% (-3.7 pp; obs rank 2, adj rank 2)
-   Bands: 80% 11/12 (91.7% observed), mean raw 76.9%, gap +14.8 pp → 86.4% (+6.4 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.4 pp | max direct-band gap: 14.8 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-23.3 pp); < adjusted (-18.0 pp); 30% < 40% observed (-4.0 pp); < adjusted (-4.5 pp); 40% < 50% observed (-12.6 pp); < adjusted (-12.5 pp)
-   Adjacent ranks: 50% < 60% observed (-12.8 pp); < adjusted (-12.7 pp); 60% < 70% observed (-3.1 pp); < adjusted (-3.6 pp); 70% < 80% observed (-25.8 pp); < adjusted (-20.0 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 400 fixtures, 1600 selection-outcome observations | frozen 0, walk-forward 1600 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/114 (17.5% observed), mean raw 1.0%, gap +16.5 pp → 16.1% (+16.1 pp; obs rank 6, adj rank 6); 10% 29/130 (22.3% observed), mean raw 10.1%, gap +12.3 pp → 21.4% (+11.4 pp; obs rank 4, adj rank 5); 20% 117/451 (25.9% observed), mean raw 20.9%, gap +5.0 pp → 25.8% (+5.8 pp; obs rank 2, adj rank 3); 30% 158/658 (24.0% observed), mean raw 29.7%, gap -5.6 pp → 24.1% (-5.9 pp; obs rank 3, adj rank 4)
-   Bands: 40% 73/231 (31.6% observed), mean raw 38.4%, gap -6.8 pp → 32.0% (-8.0 pp; obs rank 1, adj rank 1); 50% 3/16 (18.8% observed), mean raw 47.6%, gap -28.9 pp → 30.8% (-19.2 pp; obs rank 5, adj rank 2); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 7.2 pp | max direct-band gap: 28.9 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-4.8 pp); < adjusted (-5.3 pp); 10% < 20% observed (-3.6 pp); < adjusted (-4.4 pp); 20% > 30% observed (+1.9 pp); > adjusted (+1.7 pp)
-   Adjacent ranks: 30% < 40% observed (-7.6 pp); < adjusted (-7.8 pp); 40% > 50% observed (+12.9 pp); > adjusted (+1.2 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 10% 22.3% > 50% 18.8% (+3.6 pp; adjusted 21.4% vs 30.8%); 20% 25.9% > 30% 24.0% (+1.9 pp; adjusted 25.8% vs 24.1%); 20% 25.9% > 50% 18.8% (+7.2 pp; adjusted 25.8% vs 30.8%)
-   Observed rank inversions (all pairs): 30% 24.0% > 50% 18.8% (+5.3 pp; adjusted 24.1% vs 30.8%); 40% 31.6% > 50% 18.8% (+12.9 pp; adjusted 32.0% vs 30.8%)
- nfl:winner: active | 190 fixtures, 570 selection-outcome observations | frozen 0, walk-forward 570 | restored from prior ledger calibration | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 2/190 (1.1% observed), mean raw 1.7%, gap -0.7 pp → 1.0% (+1.0 pp; obs rank 4, adj rank 4); 10% n=0; raw; 20% n=0; raw; 30% 0/6 (0.0% observed), mean raw 32.8%, gap -32.8 pp; raw (insufficient band evidence)
-   Bands: 40% 51/123 (41.5% observed), mean raw 40.8%, gap +0.7 pp → 41.4% (+1.4 pp; obs rank 3, adj rank 3); 50% 71/150 (47.3% observed), mean raw 50.1%, gap -2.7 pp → 47.5% (-2.5 pp; obs rank 2, adj rank 2); 60% 62/97 (63.9% observed), mean raw 58.6%, gap +5.3 pp → 63.6% (+3.6 pp; obs rank 1, adj rank 1); 70% 4/4 (100.0% observed), mean raw 66.3%, gap +33.7 pp; raw (insufficient band evidence)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.6 pp | max direct-band gap: 5.3 pp | supported bands: 4/11.
-   Adjacent ranks: 40% < 50% observed (-5.9 pp); < adjusted (-6.1 pp); 50% < 60% observed (-16.6 pp); < adjusted (-16.1 pp)
-   Pairwise comparisons: 6/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nfl:winner_total: active | 190 fixtures, 1140 selection-outcome observations | frozen 0, walk-forward 1140 | restored from prior ledger calibration | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 5/429 (1.2% observed), mean raw 0.9%, gap +0.2 pp → 1.1% (+1.1 pp; obs rank 5, adj rank 5); 10% 17/85 (20.0% observed), mean raw 9.7%, gap +10.3 pp → 18.9% (+8.9 pp; obs rank 4, adj rank 4); 20% 52/187 (27.8% observed), mean raw 21.1%, gap +6.8 pp → 27.4% (+7.4 pp; obs rank 2, adj rank 2); 30% 87/348 (25.0% observed), mean raw 30.0%, gap -5.0 pp → 25.1% (-4.9 pp; obs rank 3, adj rank 3)
-   Bands: 40% 29/91 (31.9% observed), mean raw 37.5%, gap -5.6 pp → 32.7% (-7.3 pp; obs rank 1, adj rank 1); 50% n=0; raw; 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.9 pp | max direct-band gap: 10.3 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-18.8 pp); < adjusted (-17.8 pp); 10% < 20% observed (-7.8 pp); < adjusted (-8.5 pp); 20% > 30% observed (+2.8 pp); > adjusted (+2.3 pp)
-   Adjacent ranks: 30% < 40% observed (-6.9 pp); < adjusted (-7.5 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 20% 27.8% > 30% 25.0% (+2.8 pp; adjusted 27.4% vs 25.1%)
- nhl:winner: active | 536 fixtures, 1070 selection-outcome observations | frozen 2, walk-forward 1068
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 26/66 (39.4% observed), mean raw 32.0%, gap +7.3 pp → 38.2% (+8.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 121/289 (41.9% observed), mean raw 40.9%, gap +0.9 pp → 41.8% (+1.8 pp; obs rank 4, adj rank 4); 50% 177/354 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 168/289 (58.1% observed), mean raw 59.1%, gap -0.9 pp → 58.2% (-1.8 pp; obs rank 2, adj rank 2); 70% 41/68 (60.3% observed), mean raw 68.0%, gap -7.7 pp → 61.5% (-8.5 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.5 pp | max direct-band gap: 7.7 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-2.5 pp); < adjusted (-3.6 pp); 40% < 50% observed (-8.1 pp); < adjusted (-8.2 pp); 50% < 60% observed (-8.1 pp); < adjusted (-8.2 pp)
-   Adjacent ranks: 60% < 70% observed (-2.2 pp); < adjusted (-3.3 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 534 fixtures, 2136 selection-outcome observations | frozen 0, walk-forward 2136 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 38/213 (17.8% observed), mean raw 0.8%, gap +17.0 pp → 17.0% (+17.0 pp; obs rank 6, adj rank 6); 10% 52/262 (19.8% observed), mean raw 10.7%, gap +9.1 pp → 19.5% (+9.5 pp; obs rank 5, adj rank 5); 20% 104/486 (21.4% observed), mean raw 20.0%, gap +1.4 pp → 21.4% (+1.4 pp; obs rank 4, adj rank 4); 30% 177/651 (27.2% observed), mean raw 30.4%, gap -3.2 pp → 27.2% (-2.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 143/465 (30.8% observed), mean raw 38.7%, gap -7.9 pp → 30.9% (-9.1 pp; obs rank 2, adj rank 2); 50% 19/57 (33.3% observed), mean raw 48.4%, gap -15.1 pp → 35.8% (-14.2 pp; obs rank 1, adj rank 1); 60% 1/2 (50.0% observed), mean raw 55.5%, gap -5.5 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.3 pp | max direct-band gap: 17.0 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.0 pp); < adjusted (-2.4 pp); 10% < 20% observed (-1.6 pp); < adjusted (-1.9 pp); 20% < 30% observed (-5.8 pp); < adjusted (-5.9 pp)
-   Adjacent ranks: 30% < 40% observed (-3.6 pp); < adjusted (-3.7 pp); 40% < 50% observed (-2.6 pp); < adjusted (-4.9 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.

# Sports automation report

Run: **2026-12-30 00:17 SAST** · auto · live · horizon 3 day(s)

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
| West Bromwich Albion – Preston North End | **🔴 LOST** | 0–6 | espn |
| Watford – Wolverhampton Wanderers | **🟢 WON** | 0–0 | espn |
| Norwich City – Charlton Athletic | **🟢 WON** | 1–0 | espn |
| Millwall – Portsmouth | **🔴 LOST** | 4–2 | espn |
| Middlesbrough – Bolton Wanderers | **🟢 WON** | 3–2 | espn |
| Derby County – Sheffield United | **🟢 WON** | 2–2 | espn |
| Bristol City – Stoke City | **🟢 WON** | 0–3 | espn |
| Birmingham City – Cardiff City | **🔴 LOST** | 3–4 | espn |
| Reading – Peterborough United | **🔴 LOST** | 1–2 | espn |
| Wigan Athletic – Notts County | **🟢 WON** | 1–1 | espn |
| Sheffield Wednesday – Mansfield Town | **🟢 WON** | 5–0 | espn |
| Bromley – Oxford United | **🔴 LOST** | 2–1 | espn |
| Blackpool – Bradford City | **🟢 WON** | 0–3 | espn |
| Barnsley – Burton Albion | **🟢 WON** | 4–1 | espn |
| AFC Wimbledon – Luton Town | **🟢 WON** | 1–3 | espn |
| York City – Fleetwood Town | **🔴 LOST** | 2–2 | espn |
| Swindon Town – Exeter City | **🟢 WON** | 0–1 | espn |
| Rochdale – Salford City | **🟢 WON** | 0–0 | espn |
| Port Vale – Bristol Rovers | **🟢 WON** | 1–0 | espn |
| Newport County – Shrewsbury Town | **🔴 LOST** | 0–0 | espn |
| Grimsby Town – Oldham Athletic | **🟢 WON** | 2–1 | espn |
| Accrington Stanley – Rotherham United | **🔴 LOST** | 3–3 | espn |
| Wealdstone – Eastleigh | **🟢 WON** | 1–1 | espn |
| Boston United – Harrogate Town | **🟢 WON** | 0–3 | espn |
| Tottenham Hotspur – Brighton & Hove Albion | **🟢 WON** | 1–1 | espn |
| Hull City – Leeds United | **🔴 LOST** | 0–5 | espn |
| Everton – Manchester City | **🟢 WON** | 0–0 | espn |
| Benfica – Sporting CP | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=44 W32/L12 win 72.7% vs model 72.0% (delta +0.7pp)
  nba: n=13 W10/L3 win 76.9% vs model 64.3% (delta +12.6pp)
  nfl: n=1 W1/L0 win 100.0% vs model 68.1% (delta +31.9pp) †
  nhl: n=2 W1/L1 win 50.0% vs model 62.1% (delta -12.0pp) †
Market:
  1x2: n=6 W2/L4 win 33.3% vs model 61.1% (delta -27.8pp) †
  btts: n=1 W1/L0 win 100.0% vs model 55.0% (delta +45.0pp) †
  double_chance: n=32 W26/L6 win 81.2% vs model 76.5% (delta +4.8pp)
  over25: n=5 W3/L2 win 60.0% vs model 60.1% (delta -0.1pp) †
  winner: n=16 W12/L4 win 75.0% vs model 64.3% (delta +10.7pp)
Model probability:
  model <60%: n=8 W3/L5 win 37.5% vs model 56.8% (delta -19.3pp) †
  model 60-70%: n=17 W12/L5 win 70.6% vs model 62.4% (delta +8.2pp)
  model 70-80%: n=31 W26/L5 win 83.9% vs model 75.8% (delta +8.1pp)
  model 80%+: n=4 W3/L1 win 75.0% vs model 83.4% (delta -8.4pp) †
Backed side:
  home: n=33 W22/L11 win 66.7% vs model 68.5% (delta -1.9pp)
  away: n=19 W18/L1 win 94.7% vs model 75.2% (delta +19.6pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Edge over baseline:
  edge <10pp: n=18 W10/L8 win 55.6% vs model 71.5% (delta -15.9pp)
  edge 10-20pp: n=33 W27/L6 win 81.8% vs model 67.6% (delta +14.3pp)
  edge 20pp+: n=9 W7/L2 win 77.8% vs model 75.9% (delta +1.9pp) †
Calibration adjustment:
  calibration <-2pp: n=40 W28/L12 win 70.0% vs model 68.7% (delta +1.3pp)
  calibration -2..+2pp: n=17 W13/L4 win 76.5% vs model 71.8% (delta +4.7pp)
  calibration >+2pp: n=3 W3/L0 win 100.0% vs model 76.8% (delta +23.2pp) †
Price vs model:
  unpriced: n=60 W44/L16 win 73.3% vs model 70.0% (delta +3.4pp)
Opponent table position (window):
  no context stamp: n=60 W44/L16 win 73.3% vs model 70.0% (delta +3.4pp)
Backed table position (window):
  no context stamp: n=60 W44/L16 win 73.3% vs model 70.0% (delta +3.4pp)
Table-position gap:
  no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Motivation mismatch (window quartile):
  no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Rest advantage (backed minus opponent):
  unknown/no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Last-5 points advantage (backed minus opponent):
  unknown/no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Season progress at freeze (backed):
  unknown/no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Last head-to-head meeting:
  no context stamp: n=52 W40/L12 win 76.9% vs model 71.0% (delta +6.0pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
```


## Coverage / no prediction

Discovered **14** ESPN leagues; selected **15**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **English Premier League**: 161 fixtures parsed; 153 finished; 8 scheduled; snapshot `e61634e26498`
- **SPFL Premiership**: 104 fixtures parsed; 98 finished; 6 scheduled; snapshot `712e19dfbf1b`
- **A-League Men**: 55 fixtures parsed; 51 finished; 4 scheduled; snapshot `1e556219f8b1`
- **A-League Women**: 44 fixtures parsed; 41 finished; 3 scheduled; snapshot `6dc71e9ec3c1`
- **Liga Portugal**: 107 fixtures parsed; 106 finished; 1 scheduled; snapshot `c46551e07133`
- **Liga FPD**: 65 fixtures parsed; 64 finished; 1 scheduled; snapshot `79b125e917b3`
- **Saudi Pro League**: 115 fixtures parsed; 109 finished; 6 scheduled; snapshot `68b1718b316b`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `ed085c44e485`
- **EFL Championship**: 264 fixtures parsed; 252 finished; 12 scheduled; snapshot `7a16be6ec7d0`
- **EFL League One**: 230 fixtures parsed; 221 finished; 9 scheduled; snapshot `c0a70110c260`
- **EFL League Two**: 236 fixtures parsed; 226 finished; 10 scheduled; snapshot `0ef6040264fd`
- **NBA**: 506 fixtures parsed; 482 finished; 24 scheduled; snapshot `25562defd4df`
- **NFL**: 241 fixtures parsed; 240 finished; 1 scheduled; snapshot `d6d9d1c5c0d2`
- **NHL**: 653 fixtures parsed; 625 finished; 28 scheduled; snapshot `0e2da38a8812`
- **National League**: 231 fixtures parsed; 231 finished; 0 scheduled; snapshot `8fa85a7d9055`
- Coventry City – Brentford (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Newcastle United – Nottingham Forest (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Manchester United – Sunderland (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Fulham – Arsenal (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Crystal Palace – AFC Bournemouth (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 09:30 SAST); not frozen yet
- Ipswich Town – Chelsea (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Aston Villa – Liverpool (English Premier League): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Leeds United – Everton (English Premier League): freeze opens 12 hours before kickoff (2027-01-01 10:00 SAST); not frozen yet
- St Johnstone – Heart of Midlothian (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Rangers – Dundee (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Kilmarnock – Falkirk (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Hibernian – St Mirren (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Dundee United – Celtic (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Aberdeen – Motherwell (SPFL Premiership): freeze opens 12 hours before kickoff (2026-12-30 09:45 SAST); not frozen yet
- Central Coast Mariners FC – Melbourne City FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-30 22:00 SAST); not frozen yet
- Auckland FC – Adelaide United FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 18:00 SAST); not frozen yet
- Western Sydney Wanderers FC – Macarthur FC (A-League Men): freeze opens 12 hours before kickoff (2026-12-31 22:00 SAST); not frozen yet
- Central Coast Mariners – Melbourne City (A-League Women): freeze opens 12 hours before kickoff (2026-12-30 19:15 SAST); not frozen yet
- Newcastle Jets  – Wellington Phoenix (A-League Women): freeze opens 12 hours before kickoff (2026-12-31 20:00 SAST); not frozen yet
- Estoril – Alverca (Liga Portugal): freeze opens 12 hours before kickoff (2026-12-30 10:15 SAST); not frozen yet
- Cartaginés – Saprissa (Liga FPD): freeze opens 12 hours before kickoff (2026-12-30 16:00 SAST); not frozen yet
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
- … 54 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 71 · won 44 · lost 16 · pending/held 11 · void 0.
Live accuracy basis: settled frozen picks only (60 settled, 10 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- soccer:1x2: active | 865 fixtures, 2595 selection-outcome observations | frozen 0, walk-forward 2595 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 5/45 (11.1% observed), mean raw 13.8%, gap -2.7 pp → 10.9% (+0.9 pp; obs rank 7, adj rank 7); 20% 198/901 (22.0% observed), mean raw 20.5%, gap +1.5 pp → 22.0% (+2.0 pp; obs rank 6, adj rank 6); 30% 192/701 (27.4% observed), mean raw 29.3%, gap -1.9 pp → 27.4% (-2.6 pp; obs rank 5, adj rank 5)
-   Bands: 40% 155/383 (40.5% observed), mean raw 39.6%, gap +0.9 pp → 40.5% (+0.5 pp; obs rank 4, adj rank 4); 50% 139/266 (52.3% observed), mean raw 50.0%, gap +2.3 pp → 52.2% (+2.2 pp; obs rank 3, adj rank 3); 60% 145/245 (59.2% observed), mean raw 60.6%, gap -1.4 pp → 59.2% (-0.8 pp; obs rank 1, adj rank 2); 70% 31/54 (57.4% observed), mean raw 66.2%, gap -8.8 pp → 59.4% (-10.6 pp; obs rank 2, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.7 pp | max direct-band gap: 8.8 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-10.9 pp); < adjusted (-11.0 pp); 20% < 30% observed (-5.4 pp); < adjusted (-5.5 pp); 30% < 40% observed (-13.1 pp); < adjusted (-13.0 pp)
-   Adjacent ranks: 40% < 50% observed (-11.8 pp); < adjusted (-11.7 pp); 50% < 60% observed (-6.9 pp); < adjusted (-7.0 pp); 60% > 70% observed (+1.8 pp); < adjusted (-0.2 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 60% 59.2% > 70% 57.4% (+1.8 pp; adjusted 59.2% vs 59.4%)
- soccer:double_chance: active | 867 fixtures, 2597 selection-outcome observations | frozen 2, walk-forward 2595
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 23/54 (42.6% observed), mean raw 33.8%, gap +8.8 pp → 40.6% (+10.6 pp; obs rank 6, adj rank 7)
-   Bands: 40% 100/245 (40.8% observed), mean raw 39.4%, gap +1.4 pp → 40.8% (+0.8 pp; obs rank 7, adj rank 6); 50% 127/266 (47.7% observed), mean raw 50.0%, gap -2.3 pp → 47.8% (-2.2 pp; obs rank 5, adj rank 5); 60% 228/383 (59.5% observed), mean raw 60.4%, gap -0.9 pp → 59.5% (-0.5 pp; obs rank 4, adj rank 4); 70% 509/701 (72.6% observed), mean raw 70.7%, gap +1.9 pp → 72.6% (+2.6 pp; obs rank 3, adj rank 3)
-   Bands: 80% 704/903 (78.0% observed), mean raw 79.5%, gap -1.5 pp → 78.0% (-2.0 pp; obs rank 2, adj rank 2); 90% 40/45 (88.9% observed), mean raw 86.2%, gap +2.7 pp → 89.1% (-0.9 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.8 pp | max direct-band gap: 8.8 pp | supported bands: 7/11.
-   Adjacent ranks: 30% > 40% observed (+1.8 pp); < adjusted (-0.2 pp); 40% < 50% observed (-6.9 pp); < adjusted (-7.0 pp); 50% < 60% observed (-11.8 pp); < adjusted (-11.7 pp)
-   Adjacent ranks: 60% < 70% observed (-13.1 pp); < adjusted (-13.0 pp); 70% < 80% observed (-5.4 pp); < adjusted (-5.4 pp); 80% < 90% observed (-10.9 pp); < adjusted (-11.1 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 30% 42.6% > 40% 40.8% (+1.8 pp; adjusted 40.6% vs 40.8%)
- soccer:over25: active | 868 fixtures, 1733 selection-outcome observations | frozen 5, walk-forward 1728
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/10 (20.0% observed), mean raw 23.8%, gap -3.8 pp → 20.0% (+0.0 pp; obs rank 6, adj rank 6); 30% 78/214 (36.4% observed), mean raw 31.8%, gap +4.6 pp → 36.2% (+6.2 pp; obs rank 5, adj rank 5)
-   Bands: 40% 190/419 (45.3% observed), mean raw 40.1%, gap +5.2 pp → 45.2% (+5.2 pp; obs rank 4, adj rank 4); 50% 222/444 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 230/421 (54.6% observed), mean raw 59.9%, gap -5.3 pp → 54.8% (-5.2 pp; obs rank 2, adj rank 2); 70% 137/216 (63.4% observed), mean raw 68.2%, gap -4.8 pp → 63.7% (-6.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% 7/9 (77.8% observed), mean raw 76.3%, gap +1.5 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.7 pp | max direct-band gap: 5.3 pp | supported bands: 6/11.
-   Adjacent ranks: 20% < 30% observed (-16.4 pp); < adjusted (-16.2 pp); 30% < 40% observed (-8.9 pp); < adjusted (-9.1 pp); 40% < 50% observed (-4.7 pp); < adjusted (-4.8 pp)
-   Adjacent ranks: 50% < 60% observed (-4.6 pp); < adjusted (-4.8 pp); 60% < 70% observed (-8.8 pp); < adjusted (-9.0 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 866 fixtures, 1731 selection-outcome observations | frozen 1, walk-forward 1730
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 43/120 (35.8% observed), mean raw 32.3%, gap +3.5 pp → 35.4% (+5.4 pp; obs rank 5, adj rank 5)
-   Bands: 40% 195/428 (45.6% observed), mean raw 40.4%, gap +5.1 pp → 45.4% (+5.4 pp; obs rank 4, adj rank 4); 50% 317/634 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 234/429 (54.5% observed), mean raw 59.6%, gap -5.1 pp → 54.7% (-5.3 pp; obs rank 2, adj rank 2); 70% 77/120 (64.2% observed), mean raw 67.7%, gap -3.5 pp → 64.6% (-5.4 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.0 pp | max direct-band gap: 5.1 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-9.7 pp); < adjusted (-10.0 pp); 40% < 50% observed (-4.4 pp); < adjusted (-4.6 pp); 50% < 60% observed (-4.5 pp); < adjusted (-4.7 pp)
-   Adjacent ranks: 60% < 70% observed (-9.6 pp); < adjusted (-9.9 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 865 fixtures, 5190 selection-outcome observations | frozen 0, walk-forward 5190 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 23/281 (8.2% observed), mean raw 4.1%, gap +4.1 pp → 7.9% (+7.9 pp; obs rank 6, adj rank 6); 10% 242/2379 (10.2% observed), mean raw 10.0%, gap +0.2 pp → 10.2% (+0.2 pp; obs rank 5, adj rank 5); 20% 308/1669 (18.5% observed), mean raw 19.3%, gap -0.9 pp → 18.5% (-1.5 pp; obs rank 4, adj rank 4); 30% 143/526 (27.2% observed), mean raw 28.7%, gap -1.5 pp → 27.2% (-2.8 pp; obs rank 3, adj rank 3)
-   Bands: 40% 95/221 (43.0% observed), mean raw 39.3%, gap +3.7 pp → 42.9% (+2.9 pp; obs rank 2, adj rank 2); 50% 50/108 (46.3% observed), mean raw 48.6%, gap -2.3 pp → 46.6% (-3.4 pp; obs rank 1, adj rank 1); 60% 4/6 (66.7% observed), mean raw 56.7%, gap +10.0 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.0 pp | max direct-band gap: 4.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.0 pp); < adjusted (-2.3 pp); 10% < 20% observed (-8.3 pp); < adjusted (-8.3 pp); 20% < 30% observed (-8.7 pp); < adjusted (-8.8 pp)
-   Adjacent ranks: 30% < 40% observed (-15.8 pp); < adjusted (-15.6 pp); 40% < 50% observed (-3.3 pp); < adjusted (-3.8 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 865 fixtures, 5190 selection-outcome observations | frozen 0, walk-forward 5190 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 11/346 (3.2% observed), mean raw 3.2%, gap -0.1 pp → 3.1% (+3.1 pp; obs rank 5, adj rank 5); 10% 193/1938 (10.0% observed), mean raw 10.2%, gap -0.2 pp → 10.0% (-0.0 pp; obs rank 4, adj rank 4); 20% 420/2054 (20.4% observed), mean raw 19.0%, gap +1.4 pp → 20.4% (+0.4 pp; obs rank 3, adj rank 3); 30% 186/676 (27.5% observed), mean raw 29.3%, gap -1.8 pp → 27.6% (-2.4 pp; obs rank 2, adj rank 2)
-   Bands: 40% 55/172 (32.0% observed), mean raw 38.3%, gap -6.3 pp → 32.4% (-7.6 pp; obs rank 1, adj rank 1); 50% 0/4 (0.0% observed), mean raw 46.3%, gap -46.3 pp; raw (insufficient band evidence); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 6.3 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-6.8 pp); < adjusted (-6.9 pp); 10% < 20% observed (-10.5 pp); < adjusted (-10.5 pp); 20% < 30% observed (-7.1 pp); < adjusted (-7.1 pp)
-   Adjacent ranks: 30% < 40% observed (-4.5 pp); < adjusted (-4.9 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 871 fixtures, 8656 selection-outcome observations | frozen 8, walk-forward 8648 | markets: 1x2 2595, over25 1733, btts 1731, double_chance 2597
-   Bands: 0% n=0; raw; 10% 5/45 (11.1% observed), mean raw 13.8%, gap -2.7 pp → 10.9% (+0.9 pp; obs rank 9, adj rank 9); 20% 200/911 (22.0% observed), mean raw 20.6%, gap +1.4 pp → 21.9% (+1.9 pp; obs rank 8, adj rank 8); 30% 336/1089 (30.9% observed), mean raw 30.3%, gap +0.5 pp → 30.8% (+0.8 pp; obs rank 7, adj rank 7)
-   Bands: 40% 640/1475 (43.4% observed), mean raw 39.9%, gap +3.4 pp → 43.4% (+3.4 pp; obs rank 6, adj rank 6); 50% 805/1610 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 837/1478 (56.6% observed), mean raw 60.1%, gap -3.4 pp → 56.7% (-3.3 pp; obs rank 4, adj rank 4); 70% 754/1091 (69.1% observed), mean raw 69.7%, gap -0.6 pp → 69.1% (-0.9 pp; obs rank 3, adj rank 3)
-   Bands: 80% 711/912 (78.0% observed), mean raw 79.5%, gap -1.5 pp → 78.0% (-2.0 pp; obs rank 2, adj rank 2); 90% 40/45 (88.9% observed), mean raw 86.2%, gap +2.7 pp → 89.1% (-0.9 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 1.6 pp | max direct-band gap: 3.4 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-10.8 pp); < adjusted (-11.0 pp); 20% < 30% observed (-8.9 pp); < adjusted (-8.9 pp); 30% < 40% observed (-12.5 pp); < adjusted (-12.5 pp)
-   Adjacent ranks: 40% < 50% observed (-6.6 pp); < adjusted (-6.6 pp); 50% < 60% observed (-6.6 pp); < adjusted (-6.7 pp); 60% < 70% observed (-12.5 pp); < adjusted (-12.5 pp)
-   Adjacent ranks: 70% < 80% observed (-8.8 pp); < adjusted (-8.9 pp); 80% < 90% observed (-10.9 pp); < adjusted (-11.1 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 404 fixtures, 808 selection-outcome observations | frozen 13, walk-forward 795
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/10 (10.0% observed), mean raw 23.1%, gap -13.1 pp → 15.0% (-5.0 pp; obs rank 7, adj rank 7); 30% 29/89 (32.6% observed), mean raw 30.9%, gap +1.6 pp → 32.3% (+2.3 pp; obs rank 6, adj rank 6)
-   Bands: 40% 69/184 (37.5% observed), mean raw 40.3%, gap -2.8 pp → 37.6% (-2.4 pp; obs rank 5, adj rank 5); 50% 121/242 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 115/183 (62.8% observed), mean raw 59.7%, gap +3.2 pp → 62.7% (+2.7 pp; obs rank 3, adj rank 3); 70% 58/88 (65.9% observed), mean raw 69.0%, gap -3.1 pp → 66.3% (-3.7 pp; obs rank 2, adj rank 2)
-   Bands: 80% 11/12 (91.7% observed), mean raw 76.9%, gap +14.8 pp → 86.4% (+6.4 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.3 pp | max direct-band gap: 14.8 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-22.6 pp); < adjusted (-17.3 pp); 30% < 40% observed (-4.9 pp); < adjusted (-5.3 pp); 40% < 50% observed (-12.5 pp); < adjusted (-12.4 pp)
-   Adjacent ranks: 50% < 60% observed (-12.8 pp); < adjusted (-12.7 pp); 60% < 70% observed (-3.1 pp); < adjusted (-3.6 pp); 70% < 80% observed (-25.8 pp); < adjusted (-20.0 pp)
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
- nhl:winner: active | 540 fixtures, 1080 selection-outcome observations | frozen 2, walk-forward 1078
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 27/68 (39.7% observed), mean raw 32.0%, gap +7.7 pp → 38.5% (+8.5 pp; obs rank 5, adj rank 5)
-   Bands: 40% 122/292 (41.8% observed), mean raw 41.0%, gap +0.8 pp → 41.7% (+1.7 pp; obs rank 4, adj rank 4); 50% 178/356 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 170/292 (58.2% observed), mean raw 59.0%, gap -0.8 pp → 58.3% (-1.7 pp; obs rank 2, adj rank 2); 70% 41/68 (60.3% observed), mean raw 68.0%, gap -7.7 pp → 61.5% (-8.5 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.5 pp | max direct-band gap: 7.7 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-2.1 pp); < adjusted (-3.3 pp); 40% < 50% observed (-8.2 pp); < adjusted (-8.3 pp); 50% < 60% observed (-8.2 pp); < adjusted (-8.3 pp)
-   Adjacent ranks: 60% < 70% observed (-2.1 pp); < adjusted (-3.3 pp)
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

# Sports automation report

Run: **2026-12-30 01:17 SAST** · auto · live · horizon 3 day(s)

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
| Benfica – Sporting CP | **🟢 WON** | 3–1 | espn |

## Factor census (settled picks)

```
Sport:
  soccer: n=45 W33/L12 win 73.3% vs model 72.1% (delta +1.3pp)
  nba: n=13 W10/L3 win 76.9% vs model 64.3% (delta +12.6pp)
  nfl: n=1 W1/L0 win 100.0% vs model 68.1% (delta +31.9pp) †
  nhl: n=2 W1/L1 win 50.0% vs model 62.1% (delta -12.0pp) †
Market:
  1x2: n=6 W2/L4 win 33.3% vs model 61.1% (delta -27.8pp) †
  btts: n=1 W1/L0 win 100.0% vs model 55.0% (delta +45.0pp) †
  double_chance: n=33 W27/L6 win 81.8% vs model 76.4% (delta +5.4pp)
  over25: n=5 W3/L2 win 60.0% vs model 60.1% (delta -0.1pp) †
  winner: n=16 W12/L4 win 75.0% vs model 64.3% (delta +10.7pp)
Model probability:
  model <60%: n=8 W3/L5 win 37.5% vs model 56.8% (delta -19.3pp) †
  model 60-70%: n=17 W12/L5 win 70.6% vs model 62.4% (delta +8.2pp)
  model 70-80%: n=32 W27/L5 win 84.4% vs model 75.7% (delta +8.6pp)
  model 80%+: n=4 W3/L1 win 75.0% vs model 83.4% (delta -8.4pp) †
Backed side:
  home: n=34 W23/L11 win 67.7% vs model 68.7% (delta -1.0pp)
  away: n=19 W18/L1 win 94.7% vs model 75.2% (delta +19.6pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Edge over baseline:
  edge <10pp: n=18 W10/L8 win 55.6% vs model 71.5% (delta -15.9pp)
  edge 10-20pp: n=34 W28/L6 win 82.3% vs model 67.7% (delta +14.6pp)
  edge 20pp+: n=9 W7/L2 win 77.8% vs model 75.9% (delta +1.9pp) †
Calibration adjustment:
  calibration <-2pp: n=40 W28/L12 win 70.0% vs model 68.7% (delta +1.3pp)
  calibration -2..+2pp: n=17 W13/L4 win 76.5% vs model 71.8% (delta +4.7pp)
  calibration >+2pp: n=4 W4/L0 win 100.0% vs model 75.9% (delta +24.1pp) †
Price vs model:
  unpriced: n=61 W45/L16 win 73.8% vs model 70.0% (delta +3.7pp)
Opponent table position (window):
  no context stamp: n=61 W45/L16 win 73.8% vs model 70.0% (delta +3.7pp)
Backed table position (window):
  no context stamp: n=61 W45/L16 win 73.8% vs model 70.0% (delta +3.7pp)
Table-position gap:
  no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Motivation mismatch (window quartile):
  no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Rest advantage (backed minus opponent):
  unknown/no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Last-5 points advantage (backed minus opponent):
  unknown/no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Season progress at freeze (backed):
  unknown/no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
Last head-to-head meeting:
  no context stamp: n=53 W41/L12 win 77.4% vs model 71.0% (delta +6.3pp)
  no single backed team: n=8 W4/L4 win 50.0% vs model 63.6% (delta -13.6pp) †
```


## Coverage / no prediction

Discovered **14** ESPN leagues; selected **14**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **English Premier League**: 161 fixtures parsed; 153 finished; 8 scheduled; snapshot `e79efd9f42df`
- **SPFL Premiership**: 104 fixtures parsed; 98 finished; 6 scheduled; snapshot `5dfe06ffd699`
- **A-League Men**: 55 fixtures parsed; 51 finished; 4 scheduled; snapshot `72f841fbdf6d`
- **A-League Women**: 44 fixtures parsed; 41 finished; 3 scheduled; snapshot `2431e5f34364`
- **Liga Portugal**: 108 fixtures parsed; 107 finished; 1 scheduled; snapshot `10d8430c8021`
- **Liga FPD**: 65 fixtures parsed; 64 finished; 1 scheduled; snapshot `b1b0d39cd1bf`
- **Saudi Pro League**: 115 fixtures parsed; 109 finished; 6 scheduled; snapshot `f912edc9621b`
- **Taca de Portugal**: 79 fixtures parsed; 78 finished; 1 scheduled; snapshot `f0713f677e33`
- **EFL Championship**: 264 fixtures parsed; 252 finished; 12 scheduled; snapshot `f4cf4544f029`
- **EFL League One**: 230 fixtures parsed; 221 finished; 9 scheduled; snapshot `40947ab990fc`
- **EFL League Two**: 236 fixtures parsed; 226 finished; 10 scheduled; snapshot `5537045e6a59`
- **NBA**: 506 fixtures parsed; 482 finished; 24 scheduled; snapshot `87af8bc0db53`
- **NFL**: 241 fixtures parsed; 240 finished; 1 scheduled; snapshot `36a33221deb1`
- **NHL**: 653 fixtures parsed; 625 finished; 28 scheduled; snapshot `1d71d1a6cb53`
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

Frozen picks: 71 · won 45 · lost 16 · pending/held 10 · void 0.
Live accuracy basis: settled frozen picks only (61 settled, 10 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- soccer:1x2: active | 710 fixtures, 2130 selection-outcome observations | frozen 0, walk-forward 2130 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% n=0; raw; 10% 4/37 (10.8% observed), mean raw 13.9%, gap -3.1 pp → 10.6% (+0.6 pp; obs rank 7, adj rank 7); 20% 164/706 (23.2% observed), mean raw 20.7%, gap +2.6 pp → 23.2% (+3.2 pp; obs rank 6, adj rank 6); 30% 169/620 (27.3% observed), mean raw 29.3%, gap -2.0 pp → 27.3% (-2.7 pp; obs rank 5, adj rank 5)
-   Bands: 40% 126/310 (40.6% observed), mean raw 39.5%, gap +1.1 pp → 40.6% (+0.6 pp; obs rank 4, adj rank 4); 50% 116/224 (51.8% observed), mean raw 50.0%, gap +1.8 pp → 51.7% (+1.7 pp; obs rank 3, adj rank 3); 60% 112/198 (56.6% observed), mean raw 60.5%, gap -4.0 pp → 56.7% (-3.3 pp; obs rank 1, adj rank 2); 70% 19/35 (54.3% observed), mean raw 65.8%, gap -11.5 pp → 57.8% (-12.2 pp; obs rank 2, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.4 pp | max direct-band gap: 11.5 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-12.4 pp); < adjusted (-12.5 pp); 20% < 30% observed (-4.0 pp); < adjusted (-4.1 pp); 30% < 40% observed (-13.4 pp); < adjusted (-13.3 pp)
-   Adjacent ranks: 40% < 50% observed (-11.1 pp); < adjusted (-11.1 pp); 50% < 60% observed (-4.8 pp); < adjusted (-5.0 pp); 60% > 70% observed (+2.3 pp); < adjusted (-1.0 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 60% 56.6% > 70% 54.3% (+2.3 pp; adjusted 56.7% vs 57.8%)
- soccer:double_chance: active | 712 fixtures, 2132 selection-outcome observations | frozen 2, walk-forward 2130
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 16/35 (45.7% observed), mean raw 34.2%, gap +11.5 pp → 42.2% (+12.2 pp; obs rank 6, adj rank 7)
-   Bands: 40% 86/198 (43.4% observed), mean raw 39.5%, gap +4.0 pp → 43.3% (+3.3 pp; obs rank 7, adj rank 6); 50% 108/224 (48.2% observed), mean raw 50.0%, gap -1.8 pp → 48.3% (-1.7 pp; obs rank 5, adj rank 5); 60% 184/310 (59.4% observed), mean raw 60.5%, gap -1.1 pp → 59.4% (-0.6 pp; obs rank 4, adj rank 4); 70% 451/620 (72.7% observed), mean raw 70.7%, gap +2.0 pp → 72.7% (+2.7 pp; obs rank 3, adj rank 3)
-   Bands: 80% 543/708 (76.7% observed), mean raw 79.3%, gap -2.6 pp → 76.7% (-3.3 pp; obs rank 2, adj rank 2); 90% 33/37 (89.2% observed), mean raw 86.1%, gap +3.1 pp → 89.4% (-0.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.4 pp | max direct-band gap: 11.5 pp | supported bands: 7/11.
-   Adjacent ranks: 30% > 40% observed (+2.3 pp); < adjusted (-1.0 pp); 40% < 50% observed (-4.8 pp); < adjusted (-5.0 pp); 50% < 60% observed (-11.1 pp); < adjusted (-11.1 pp)
-   Adjacent ranks: 60% < 70% observed (-13.4 pp); < adjusted (-13.3 pp); 70% < 80% observed (-4.0 pp); < adjusted (-4.0 pp); 80% < 90% observed (-12.5 pp); < adjusted (-12.6 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 30% 45.7% > 40% 43.4% (+2.3 pp; adjusted 42.2% vs 43.3%)
- soccer:over25: active | 714 fixtures, 1424 selection-outcome observations | frozen 5, walk-forward 1419
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/6 (16.7% observed), mean raw 23.3%, gap -6.6 pp; raw (insufficient band evidence); 30% 62/161 (38.5% observed), mean raw 32.2%, gap +6.3 pp → 38.0% (+8.0 pp; obs rank 5, adj rank 5)
-   Bands: 40% 168/353 (47.6% observed), mean raw 40.2%, gap +7.4 pp → 47.4% (+7.4 pp; obs rank 4, adj rank 4); 50% 190/380 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 186/355 (52.4% observed), mean raw 59.8%, gap -7.4 pp → 52.6% (-7.4 pp; obs rank 2, adj rank 2); 70% 100/163 (61.3% observed), mean raw 67.9%, gap -6.5 pp → 61.8% (-8.2 pp; obs rank 1, adj rank 1)
-   Bands: 80% 5/6 (83.3% observed), mean raw 76.7%, gap +6.6 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.2 pp | max direct-band gap: 7.4 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-9.1 pp); < adjusted (-9.4 pp); 40% < 50% observed (-2.4 pp); < adjusted (-2.6 pp); 50% < 60% observed (-2.4 pp); < adjusted (-2.6 pp)
-   Adjacent ranks: 60% < 70% observed (-9.0 pp); < adjusted (-9.2 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 711 fixtures, 1421 selection-outcome observations | frozen 1, walk-forward 1420
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 32/86 (37.2% observed), mean raw 32.5%, gap +4.7 pp → 36.5% (+6.5 pp; obs rank 5, adj rank 5)
-   Bands: 40% 168/360 (46.7% observed), mean raw 40.6%, gap +6.1 pp → 46.5% (+6.5 pp; obs rank 4, adj rank 4); 50% 264/528 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 193/361 (53.5% observed), mean raw 59.5%, gap -6.0 pp → 53.6% (-6.4 pp; obs rank 2, adj rank 2); 70% 54/86 (62.8% observed), mean raw 67.5%, gap -4.7 pp → 63.5% (-6.5 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.6 pp | max direct-band gap: 6.1 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-9.5 pp); < adjusted (-10.0 pp); 40% < 50% observed (-3.3 pp); < adjusted (-3.5 pp); 50% < 60% observed (-3.5 pp); < adjusted (-3.6 pp)
-   Adjacent ranks: 60% < 70% observed (-9.3 pp); < adjusted (-9.9 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 710 fixtures, 4260 selection-outcome observations | frozen 0, walk-forward 4260 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/246 (8.1% observed), mean raw 4.1%, gap +4.1 pp → 7.8% (+7.8 pp; obs rank 6, adj rank 6); 10% 199/1876 (10.6% observed), mean raw 9.9%, gap +0.7 pp → 10.6% (+0.6 pp; obs rank 5, adj rank 5); 20% 269/1435 (18.7% observed), mean raw 19.4%, gap -0.6 pp → 18.8% (-1.2 pp; obs rank 4, adj rank 4); 30% 117/449 (26.1% observed), mean raw 28.6%, gap -2.6 pp → 26.1% (-3.9 pp; obs rank 3, adj rank 3)
-   Bands: 40% 67/173 (38.7% observed), mean raw 39.2%, gap -0.5 pp → 38.8% (-1.2 pp; obs rank 2, adj rank 2); 50% 36/79 (45.6% observed), mean raw 48.5%, gap -2.9 pp → 46.1% (-3.9 pp; obs rank 1, adj rank 1); 60% 2/2 (100.0% observed), mean raw 55.7%, gap +44.3 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.1 pp | max direct-band gap: 4.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-2.5 pp); < adjusted (-2.8 pp); 10% < 20% observed (-8.1 pp); < adjusted (-8.1 pp); 20% < 30% observed (-7.3 pp); < adjusted (-7.4 pp)
-   Adjacent ranks: 30% < 40% observed (-12.7 pp); < adjusted (-12.7 pp); 40% < 50% observed (-6.8 pp); < adjusted (-7.3 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 710 fixtures, 4260 selection-outcome observations | frozen 0, walk-forward 4260 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 11/237 (4.6% observed), mean raw 3.4%, gap +1.3 pp → 4.5% (+4.5 pp; obs rank 5, adj rank 5); 10% 157/1630 (9.6% observed), mean raw 10.1%, gap -0.5 pp → 9.6% (-0.4 pp; obs rank 4, adj rank 4); 20% 361/1719 (21.0% observed), mean raw 19.0%, gap +2.0 pp → 21.0% (+1.0 pp; obs rank 3, adj rank 3); 30% 134/536 (25.0% observed), mean raw 29.3%, gap -4.3 pp → 25.1% (-4.9 pp; obs rank 2, adj rank 2)
-   Bands: 40% 47/136 (34.6% observed), mean raw 38.5%, gap -3.9 pp → 34.9% (-5.1 pp; obs rank 1, adj rank 1); 50% 0/2 (0.0% observed), mean raw 45.8%, gap -45.8 pp; raw (insufficient band evidence); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.7 pp | max direct-band gap: 4.3 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-5.0 pp); < adjusted (-5.2 pp); 10% < 20% observed (-11.4 pp); < adjusted (-11.4 pp); 20% < 30% observed (-4.0 pp); < adjusted (-4.1 pp)
-   Adjacent ranks: 30% < 40% observed (-9.6 pp); < adjusted (-9.8 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 717 fixtures, 7107 selection-outcome observations | frozen 8, walk-forward 7099 | markets: 1x2 2130, over25 1424, btts 1421, double_chance 2132
-   Bands: 0% n=0; raw; 10% 4/37 (10.8% observed), mean raw 13.9%, gap -3.1 pp → 10.6% (+0.6 pp; obs rank 9, adj rank 9); 20% 165/712 (23.2% observed), mean raw 20.7%, gap +2.5 pp → 23.1% (+3.1 pp; obs rank 8, adj rank 8); 30% 279/902 (30.9% observed), mean raw 30.3%, gap +0.7 pp → 30.9% (+0.9 pp; obs rank 7, adj rank 7)
-   Bands: 40% 548/1221 (44.9% observed), mean raw 40.0%, gap +4.9 pp → 44.8% (+4.8 pp; obs rank 6, adj rank 6); 50% 678/1356 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 675/1224 (55.1% observed), mean raw 60.0%, gap -4.8 pp → 55.2% (-4.8 pp; obs rank 4, adj rank 4); 70% 624/904 (69.0% observed), mean raw 69.7%, gap -0.7 pp → 69.0% (-1.0 pp; obs rank 3, adj rank 3)
-   Bands: 80% 548/714 (76.8% observed), mean raw 79.3%, gap -2.6 pp → 76.8% (-3.2 pp; obs rank 2, adj rank 2); 90% 33/37 (89.2% observed), mean raw 86.1%, gap +3.1 pp → 89.4% (-0.6 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.4 pp | max direct-band gap: 4.9 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-12.4 pp); < adjusted (-12.5 pp); 20% < 30% observed (-7.8 pp); < adjusted (-7.8 pp); 30% < 40% observed (-13.9 pp); < adjusted (-13.9 pp)
-   Adjacent ranks: 40% < 50% observed (-5.1 pp); < adjusted (-5.2 pp); 50% < 60% observed (-5.1 pp); < adjusted (-5.2 pp); 60% < 70% observed (-13.9 pp); < adjusted (-13.9 pp)
-   Adjacent ranks: 70% < 80% observed (-7.7 pp); < adjusted (-7.8 pp); 80% < 90% observed (-12.4 pp); < adjusted (-12.6 pp)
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

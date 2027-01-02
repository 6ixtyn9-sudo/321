# Sports automation report

Run: **2027-01-02 04:17 SAST** · auto · live · horizon 3 day(s)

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
- `data/PICKS_2027-01-04.txt`
- `data/PICKS_2026-12-27_TICKET.txt`
- `data/PICKS_2026-12-28_TICKET.txt`
- `data/PICKS_2026-12-29_TICKET.txt`
- `data/PICKS_2026-12-30_TICKET.txt`
- `data/PICKS_2026-12-31_TICKET.txt`
- `data/PICKS_2027-01-01_TICKET.txt`
- `data/PICKS_2027-01-02_TICKET.txt`
- `data/PICKS_2027-01-03_TICKET.txt`
- `data/PICKS_2027-01-04_TICKET.txt`

New picks freeze between 12 hours and 60 minutes before kickoff; existing decisions never rotate.

**13 frozen picks** in this window. Kickoffs are in South Africa Standard Time (SAST). Edge is model minus baseline in percentage points. Selections are also listed once in their kickoff-date file.

| Kickoff (SAST) | League | Match | Selection | Model | Baseline | Edge | Status |
|---|---|---|---|---|---|---|---|
| 2027-01-02 04:30 | NBA | Utah Jazz – Boston Celtics | Match winner: Boston Celtics | 66.4% | 48.8% | +17.6 pp | **⚪ PENDING** |
| 2027-01-02 06:00 | A-League Men | Wellington Phoenix – Newcastle Jets | Wellington Phoenix to win | 58.1% | 37.8% | +20.3 pp | **⚪ PENDING** |
| 2027-01-02 08:00 | A-League Women | Canberra United  – Melbourne Victory  | Under 2.5 goals (0–2) | 72.0% | 61.2% | +10.8 pp | **⚪ PENDING** |
| 2027-01-02 10:40 | A-League Men | Sydney FC – Brisbane Roar FC | Sydney FC or draw | 76.2% | 66.8% | +9.4 pp | **⚪ PENDING** |
| 2027-01-02 13:30 | Serie A | Cagliari – Genoa | Under 3.5 goals (0–3) | 84.6% | 64.6% | +19.9 pp | **⚪ PENDING** |
| 2027-01-02 14:30 | English Premier League | Brighton & Hove Albion – Manchester United | Brighton & Hove Albion to win + Over 2.5 goals | 43.2% | 24.7% | +18.5 pp | **⚪ PENDING** |
| 2027-01-02 14:30 | SPFL Premiership | Dundee – Dundee United | Dundee United or draw | 74.0% | 56.2% | +17.7 pp | **⚪ PENDING** |
| 2027-01-02 15:00 | LALIGA | Rayo Vallecano – Atlético Madrid | Atlético Madrid to win | 58.5% | 35.7% | +22.8 pp | **⚪ PENDING** |
| 2027-01-02 15:00 | LALIGA 2 | Eibar – Real Sociedad II | Eibar or draw | 85.1% | 72.7% | +12.4 pp | **⚪ PENDING** |
| 2027-01-02 15:00 | National League | Wealdstone – Aldershot Town | Wealdstone or draw | 76.9% | 64.7% | +12.2 pp | **⚪ PENDING** |
| 2027-01-02 15:30 | Saudi Pro League | Al Faisaly – Al Riyadh | Al Faisaly or draw | 82.2% | 69.2% | +13.0 pp | **⚪ PENDING** |
| 2027-01-02 16:00 | Serie A | Fiorentina – Lazio | Lazio or draw | 78.1% | 53.7% | +24.4 pp | **⚪ PENDING** |
| 2027-01-02 16:00 | Serie A | Torino – Venezia | Torino or draw | 79.6% | 68.1% | +11.5 pp | **⚪ PENDING** |


## Settlement

| Fixture | Result | Score | Source |
|---|---|---|---|
| Colchester United – Rotherham United | **🟡 HELD** | — | ESPN explicitly reports postponed; waiting for reschedule |
| Detroit Pistons – Orlando Magic | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Toronto Raptors – LA Clippers | **⚪ PENDING** | — | ESPN has no full-time result yet |
| Milwaukee Bucks – Philadelphia 76ers | **⚪ PENDING** | — | ESPN has no full-time result yet |

## Factor census (settled picks)

```
Sport:
  soccer: n=83 W62/L21 win 74.7% vs model 71.1% (delta +3.6pp)
  nba: n=31 W26/L5 win 83.9% vs model 65.6% (delta +18.3pp)
  nfl: n=2 W2/L0 (collecting — delta hidden until n≥30)
  nhl: n=4 W2/L2 (collecting — delta hidden until n≥30)
Market:
  1x2: n=10 W5/L5 (collecting — delta hidden until n≥30)
  1x2_over25: n=2 W1/L1 (collecting — delta hidden until n≥30)
  btts: n=3 W1/L2 (collecting — delta hidden until n≥30)
  double_chance: n=55 W47/L8 win 85.5% vs model 77.0% (delta +8.5pp)
  over25: n=13 W8/L5 (collecting — delta hidden until n≥30)
  winner: n=37 W30/L7 win 81.1% vs model 65.1% (delta +16.0pp)
Model probability:
  model <60%: n=20 W8/L12 (collecting — delta hidden until n≥30)
  model 60-70%: n=37 W29/L8 win 78.4% vs model 63.0% (delta +15.4pp)
  model 70-80%: n=54 W47/L7 win 87.0% vs model 76.0% (delta +11.0pp)
  model 80%+: n=9 W8/L1 (collecting — delta hidden until n≥30)
Backed side:
  home: n=59 W44/L15 win 74.6% vs model 68.4% (delta +6.2pp)
  away: n=39 W36/L3 win 92.3% vs model 74.2% (delta +18.1pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Edge over baseline:
  edge <10pp: n=33 W18/L15 win 54.5% vs model 68.4% (delta -13.8pp)
  edge 10-20pp: n=68 W58/L10 win 85.3% vs model 68.2% (delta +17.0pp)
  edge 20pp+: n=19 W16/L3 (collecting — delta hidden until n≥30)
Calibration adjustment:
  calibration <-2pp: n=64 W45/L19 win 70.3% vs model 67.6% (delta +2.8pp)
  calibration -2..+2pp: n=40 W33/L7 win 82.5% vs model 72.2% (delta +10.3pp)
  calibration >+2pp: n=16 W14/L2 (collecting — delta hidden until n≥30)
Price vs model:
  model below price: n=24 W24/L0 (collecting — delta hidden until n≥30)
  model 0-10pp above price: n=13 W10/L3 (collecting — delta hidden until n≥30)
  model >10pp above price: n=8 W5/L3 (collecting — delta hidden until n≥30)
  unpriced: n=75 W53/L22 win 70.7% vs model 68.6% (delta +2.1pp)
Opponent table position (window):
  top quartile: n=1 W1/L0 (collecting — delta hidden until n≥30)
  middle half: n=13 W10/L3 (collecting — delta hidden until n≥30)
  bottom quartile: n=22 W20/L2 (collecting — delta hidden until n≥30)
  no context stamp: n=84 W61/L23 win 72.6% vs model 68.5% (delta +4.2pp)
Backed table position (window):
  top quartile: n=12 W11/L1 (collecting — delta hidden until n≥30)
  middle half: n=22 W18/L4 (collecting — delta hidden until n≥30)
  bottom quartile: n=2 W2/L0 (collecting — delta hidden until n≥30)
  no context stamp: n=84 W61/L23 win 72.6% vs model 68.5% (delta +4.2pp)
Table-position gap:
  backed 5+ places higher: n=27 W24/L3 (collecting — delta hidden until n≥30)
  within 4 places: n=9 W7/L2 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Motivation mismatch (window quartile):
  opponent in bottom quartile, backed not: n=20 W18/L2 (collecting — delta hidden until n≥30)
  both in bottom quartile: n=2 W2/L0 (collecting — delta hidden until n≥30)
  neither in bottom quartile: n=14 W11/L3 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Rest advantage (backed minus opponent):
  under -2: n=3 W3/L0 (collecting — delta hidden until n≥30)
  -2..2: n=32 W27/L5 win 84.4% vs model 70.4% (delta +14.0pp)
  over 2: n=1 W1/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Last-5 points advantage (backed minus opponent):
  -3..3: n=24 W19/L5 (collecting — delta hidden until n≥30)
  over 3: n=12 W12/L0 (collecting — delta hidden until n≥30)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Season progress at freeze (backed):
  middle of window: n=1 W1/L0 (collecting — delta hidden until n≥30)
  late window (0.8+): n=35 W30/L5 win 85.7% vs model 71.0% (delta +14.7pp)
  unknown/no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Last head-to-head meeting:
  backed won last meeting: n=12 W9/L3 (collecting — delta hidden until n≥30)
  opponent won last meeting: n=2 W2/L0 (collecting — delta hidden until n≥30)
  last meeting drawn: n=3 W3/L0 (collecting — delta hidden until n≥30)
  never met in window: n=19 W17/L2 (collecting — delta hidden until n≥30)
  no context stamp: n=62 W49/L13 win 79.0% vs model 70.4% (delta +8.6pp)
  no single backed team: n=22 W12/L10 (collecting — delta hidden until n≥30)
Pre-registered segments:
  Calibration haircut ≤−5pp (ticket picks) [PR-2026-12-30-01/deep]: n=5 W2/L3 (collecting (n=5))
  Calibration boost ≥+5pp (ticket picks) [PR-2026-12-30-01/positive]: n=0 W0/L0 (collecting (n=0))
  Calibration haircut ≤−5pp (all picks) [PR-2026-12-30-01/all-deep]: n=31 W14/L17 win 45.2% vs model 61.6% (delta -16.4pp, σ 8.7pp) [active]
  Backed team rest disadvantage ≥−1 day [PR-2026-12-30-02/rest-disadvantage]: n=2 W2/L0 (collecting (n=2))
  Backed team rest advantage ≥+1 day [PR-2026-12-30-02/rest-advantage]: n=6 W6/L0 (collecting (n=6))
Rest stamp coverage: 36/120 settled picks carry rest_days (30%)
```


## Coverage / no prediction

Discovered **24** ESPN leagues; selected **24**; sports `321, Basketball · NBA, American football · NFL, Ice hockey · NHL`; filter `all`.
- **A-League Men**: 58 fixtures parsed; 55 finished; 3 scheduled; snapshot `9b97c2425521`
- **English Premier League**: 170 fixtures parsed; 161 finished; 9 scheduled; snapshot `e0230298fc24`
- **LALIGA**: 151 fixtures parsed; 141 finished; 10 scheduled; snapshot `ea4cd661f6b3`
- **Serie A**: 150 fixtures parsed; 140 finished; 10 scheduled; snapshot `533ad8737ef4`
- **Men's International Friendly**: 119 fixtures parsed; 118 finished; 1 scheduled; snapshot `52d72b7df0e3`
- **Ligue 1**: 116 fixtures parsed; 107 finished; 9 scheduled; snapshot `0e228ec8e3a2`
- **SPFL Premiership**: 104 fixtures parsed; 98 finished; 6 scheduled; snapshot `bcd48f259f53`
- **A-League Women**: 47 fixtures parsed; 44 finished; 3 scheduled; snapshot `5de3e8b5e01b`
- **Saudi Pro League**: 114 fixtures parsed; 111 finished; 3 scheduled; snapshot `e635850c3c44`
- **Liga Portugal**: 112 fixtures parsed; 108 finished; 4 scheduled; snapshot `2f7d6577fc13`
- **LALIGA 2**: 187 fixtures parsed; 176 finished; 11 scheduled; snapshot `2f9f3897c3b8`
- **Ligue 2**: 108 fixtures parsed; 99 finished; 9 scheduled; snapshot `c02c4e2b2dff`
- **EFL League One**: 221 fixtures parsed; 218 finished; 3 scheduled; snapshot `74944d0777cc`
- **EFL League Two**: 224 fixtures parsed; 222 finished; 2 scheduled; snapshot `ffc039b99e73`
- **National League**: 242 fixtures parsed; 230 finished; 10 scheduled; snapshot `4cb35604f18a`
- **SPFL Championship**: 84 fixtures parsed; 79 finished; 5 scheduled; snapshot `2f8e2aaaf149`
- **Indian Football League**: 46 fixtures parsed; 41 finished; 4 scheduled; snapshot `9f4ba528222f`
- **Taca de Portugal**: 81 fixtures parsed; 79 finished; 2 scheduled; snapshot `c50cff664f4a`
- **Brazil Mineiro**: 1 fixtures parsed; 0 finished; 1 scheduled; snapshot `81fd028049e7`
- **Liga FPD**: 66 fixtures parsed; 65 finished; 1 scheduled; snapshot `7ff9fe2be40f`
- **Indian Super League**: 64 fixtures parsed; 62 finished; 2 scheduled; snapshot `a496b3115d57`
- **NBA**: 530 fixtures parsed; 507 finished; 19 scheduled; snapshot `fcaa4659c680`
- **NFL**: 255 fixtures parsed; 241 finished; 14 scheduled; snapshot `020408d0167d`
- **NHL**: 673 fixtures parsed; 654 finished; 19 scheduled; snapshot `4ca5487a5967`
- Melbourne Victory – Perth Glory FC (A-League Men): freeze opens 12 hours before kickoff (2027-01-02 20:00 SAST); not frozen yet
- Sunderland – Hull City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Nottingham Forest – Fulham (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Liverpool – Coventry City (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Brentford – Crystal Palace (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Arsenal – Ipswich Town (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- AFC Bournemouth – Aston Villa (English Premier League): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
- Chelsea – Newcastle United (English Premier League): freeze opens 12 hours before kickoff (2027-01-03 04:00 SAST); not frozen yet
- Manchester City – Tottenham Hotspur (English Premier League): freeze opens 12 hours before kickoff (2027-01-03 06:30 SAST); not frozen yet
- Levante – Valencia (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 05:15 SAST); not frozen yet
- Real Sociedad – Osasuna (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
- Espanyol – Barcelona (LALIGA): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- Villarreal – Sevilla (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 03:00 SAST); not frozen yet
- Real Madrid – Getafe (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 05:15 SAST); not frozen yet
- Racing Santander – Athletic Club (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 07:30 SAST); not frozen yet
- Málaga – Elche (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 07:30 SAST); not frozen yet
- Celta Vigo – Deportivo (LALIGA): freeze opens 12 hours before kickoff (2027-01-03 10:00 SAST); not frozen yet
- Real Betis – Alavés (LALIGA): freeze opens 12 hours before kickoff (2027-01-04 10:00 SAST); not frozen yet
- AS Roma – Frosinone (Serie A): freeze opens 12 hours before kickoff (2027-01-02 07:00 SAST); not frozen yet
- Monza – AC Milan (Serie A): freeze opens 12 hours before kickoff (2027-01-02 09:45 SAST); not frozen yet
- Internazionale – Sassuolo (Serie A): freeze opens 12 hours before kickoff (2027-01-03 01:30 SAST); not frozen yet
- Udinese – Atalanta (Serie A): freeze opens 12 hours before kickoff (2027-01-03 04:00 SAST); not frozen yet
- Como – Lecce (Serie A): freeze opens 12 hours before kickoff (2027-01-03 04:00 SAST); not frozen yet
- Parma – Napoli (Serie A): freeze opens 12 hours before kickoff (2027-01-03 07:00 SAST); not frozen yet
- Bologna – Juventus (Serie A): freeze opens 12 hours before kickoff (2027-01-03 09:45 SAST); not frozen yet
- Saudi Arabia – Jordan (Men's International Friendly): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Brest – Marseille (Ligue 1): freeze opens 12 hours before kickoff (2027-01-02 06:00 SAST); not frozen yet
- Troyes – Stade Rennais (Ligue 1): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- Toulouse – Angers (Ligue 1): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- AS Monaco – Nice (Ligue 1): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- Lorient – AJ Auxerre (Ligue 1): freeze opens 12 hours before kickoff (2027-01-02 10:00 SAST); not frozen yet
- Le Mans – Lyon (Ligue 1): freeze opens 12 hours before kickoff (2027-01-03 04:00 SAST); not frozen yet
- Paris FC – Le Havre AC (Ligue 1): freeze opens 12 hours before kickoff (2027-01-03 06:15 SAST); not frozen yet
- Lille – Strasbourg (Ligue 1): freeze opens 12 hours before kickoff (2027-01-03 06:15 SAST); not frozen yet
- Lens – Paris Saint-Germain (Ligue 1): freeze opens 12 hours before kickoff (2027-01-03 09:45 SAST); not frozen yet
- Motherwell – St Johnstone (SPFL Premiership): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Heart of Midlothian – Kilmarnock (SPFL Premiership): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Falkirk – Hibernian (SPFL Premiership): freeze opens 12 hours before kickoff (2027-01-02 05:00 SAST); not frozen yet
- Rangers – Celtic (SPFL Premiership): freeze opens 12 hours before kickoff (2027-01-03 02:00 SAST); not frozen yet
- St Mirren – Aberdeen (SPFL Premiership): freeze opens 12 hours before kickoff (2027-01-03 04:30 SAST); not frozen yet
- Sydney FC  – Brisbane Roar (A-League Women): no market clears its probability, baseline-edge and evidence gates
- Western Sydney  – Adelaide United  (A-League Women): no market clears its probability, baseline-edge and evidence gates
- Al Diriyah – Al Shabab (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 04:55 SAST); not frozen yet
- Al Qadsiah – Al Khaleej (Saudi Pro League): freeze opens 12 hours before kickoff (2027-01-02 06:30 SAST); not frozen yet
- Sporting CP – Santa Clara (Liga Portugal): freeze opens 12 hours before kickoff (2027-01-02 10:30 SAST); not frozen yet
- Moreirense – Académico de Viseu (Liga Portugal): freeze opens 12 hours before kickoff (2027-01-03 05:30 SAST); not frozen yet
- Vitória de Guimaraes – Rio Ave (Liga Portugal): freeze opens 12 hours before kickoff (2027-01-03 10:30 SAST); not frozen yet
- Estoril – Maritimo (Liga Portugal): freeze opens 12 hours before kickoff (2027-01-04 10:15 SAST); not frozen yet
- Girona – CD Sabadell (LALIGA 2): freeze opens 12 hours before kickoff (2027-01-02 05:15 SAST); not frozen yet
- Real Valladolid – Burgos (LALIGA 2): freeze opens 12 hours before kickoff (2027-01-02 07:30 SAST); not frozen yet
- … 102 additional no-prediction entries are omitted from this text report.

## Accuracy

Historical Brier is a diagnostic, not a guarantee. Lower is better; `insufficient_sample` means fewer than 30 comparable observations.

Frozen picks: 137 · won 92 · lost 28 · pending/held 17 · void 0.
Live accuracy basis: settled frozen picks only (120 settled, 69 from the current model version); status `measured_on_settled_frozen_picks`. Walk-forward replay and calibration diagnostics are not live accuracy.

## Probability calibration

- Full-band reliability: 0–100% in 10-point anchors; 20 distinct fixtures and 10 observations per band. Unsupported bands retain raw; adjacent supported anchors interpolate. Ranks are highest first among supported bands; ties share a rank.
- Counts in this section are fixtures contributing walk-forward observations to each scope's fit (plus frozen picks in live runs); they differ from BENCHMARK-table n by sample design — compare deltas within a section, not n across sections.
- soccer:1x2: active | 1171 fixtures, 3509 selection-outcome observations | frozen 4, walk-forward 3505
-   Bands: 0% n=0; raw; 10% 10/66 (15.2% observed), mean raw 14.0%, gap +1.2 pp → 14.5% (+4.5 pp; obs rank 7, adj rank 7); 20% 263/1230 (21.4% observed), mean raw 20.6%, gap +0.8 pp → 21.4% (+1.4 pp; obs rank 6, adj rank 6); 30% 249/923 (27.0% observed), mean raw 29.3%, gap -2.3 pp → 27.0% (-3.0 pp; obs rank 5, adj rank 5)
-   Bands: 40% 217/517 (42.0% observed), mean raw 39.5%, gap +2.4 pp → 41.9% (+1.9 pp; obs rank 4, adj rank 4); 50% 189/358 (52.8% observed), mean raw 49.9%, gap +2.9 pp → 52.7% (+2.7 pp; obs rank 3, adj rank 3); 60% 197/349 (56.4% observed), mean raw 60.2%, gap -3.7 pp → 56.5% (-3.5 pp; obs rank 2, adj rank 2); 70% 46/66 (69.7% observed), mean raw 66.5%, gap +3.2 pp → 69.7% (-0.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.0 pp | max direct-band gap: 3.7 pp | supported bands: 7/11.
-   Adjacent ranks: 10% < 20% observed (-6.2 pp); < adjusted (-6.9 pp); 20% < 30% observed (-5.6 pp); < adjusted (-5.6 pp); 30% < 40% observed (-15.0 pp); < adjusted (-14.9 pp)
-   Adjacent ranks: 40% < 50% observed (-10.8 pp); < adjusted (-10.8 pp); 50% < 60% observed (-3.7 pp); < adjusted (-3.8 pp); 60% < 70% observed (-13.2 pp); < adjusted (-13.2 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:double_chance: active | 1173 fixtures, 3511 selection-outcome observations | frozen 24, walk-forward 3487
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 20/66 (30.3% observed), mean raw 33.5%, gap -3.2 pp → 30.3% (+0.3 pp; obs rank 7, adj rank 7)
-   Bands: 40% 152/347 (43.8% observed), mean raw 39.8%, gap +4.0 pp → 43.7% (+3.7 pp; obs rank 6, adj rank 6); 50% 169/358 (47.2% observed), mean raw 50.1%, gap -2.9 pp → 47.3% (-2.7 pp; obs rank 5, adj rank 5); 60% 300/517 (58.0% observed), mean raw 60.5%, gap -2.4 pp → 58.1% (-1.9 pp; obs rank 4, adj rank 4); 70% 674/924 (72.9% observed), mean raw 70.7%, gap +2.2 pp → 72.9% (+2.9 pp; obs rank 3, adj rank 3)
-   Bands: 80% 970/1233 (78.7% observed), mean raw 79.4%, gap -0.7 pp → 78.7% (-1.3 pp; obs rank 2, adj rank 2); 90% 56/66 (84.8% observed), mean raw 86.0%, gap -1.1 pp → 85.5% (-4.5 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.0 pp | max direct-band gap: 4.0 pp | supported bands: 7/11.
-   Adjacent ranks: 30% < 40% observed (-13.5 pp); < adjusted (-13.4 pp); 40% < 50% observed (-3.4 pp); < adjusted (-3.6 pp); 50% < 60% observed (-10.8 pp); < adjusted (-10.8 pp)
-   Adjacent ranks: 60% < 70% observed (-14.9 pp); < adjusted (-14.8 pp); 70% < 80% observed (-5.7 pp); < adjusted (-5.8 pp); 80% < 90% observed (-6.2 pp); < adjusted (-6.8 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:over25: active | 1171 fixtures, 2342 selection-outcome observations | frozen 13, walk-forward 2329
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 2/19 (10.5% observed), mean raw 23.2%, gap -12.7 pp → 13.8% (-6.2 pp; obs rank 7, adj rank 7); 30% 100/299 (33.4% observed), mean raw 31.3%, gap +2.1 pp → 33.3% (+3.3 pp; obs rank 6, adj rank 6)
-   Bands: 40% 282/572 (49.3% observed), mean raw 39.9%, gap +9.4 pp → 49.1% (+9.1 pp; obs rank 5, adj rank 5); 50% 279/558 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 290/573 (50.6% observed), mean raw 60.1%, gap -9.5 pp → 50.8% (-9.2 pp; obs rank 3, adj rank 3); 70% 202/302 (66.9% observed), mean raw 68.7%, gap -1.8 pp → 67.0% (-3.0 pp; obs rank 2, adj rank 2)
-   Bands: 80% 17/19 (89.5% observed), mean raw 76.8%, gap +12.6 pp → 86.2% (+6.2 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.3 pp | max direct-band gap: 12.7 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-22.9 pp); < adjusted (-19.5 pp); 30% < 40% observed (-15.9 pp); < adjusted (-15.8 pp); 40% < 50% observed (-0.7 pp); < adjusted (-0.9 pp)
-   Adjacent ranks: 50% < 60% observed (-0.6 pp); < adjusted (-0.8 pp); 60% < 70% observed (-16.3 pp); < adjusted (-16.2 pp); 70% < 80% observed (-22.6 pp); < adjusted (-19.2 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:btts: active | 1169 fixtures, 2338 selection-outcome observations | frozen 3, walk-forward 2335
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% n=0; raw; 30% 71/183 (38.8% observed), mean raw 32.0%, gap +6.8 pp → 38.3% (+8.3 pp; obs rank 5, adj rank 5)
-   Bands: 40% 272/593 (45.9% observed), mean raw 40.4%, gap +5.5 pp → 45.8% (+5.8 pp; obs rank 4, adj rank 4); 50% 393/786 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 321/593 (54.1% observed), mean raw 59.6%, gap -5.5 pp → 54.2% (-5.8 pp; obs rank 2, adj rank 2); 70% 112/183 (61.2% observed), mean raw 68.0%, gap -6.8 pp → 61.7% (-8.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 3.8 pp | max direct-band gap: 6.8 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-7.1 pp); < adjusted (-7.4 pp); 40% < 50% observed (-4.1 pp); < adjusted (-4.2 pp); 50% < 60% observed (-4.1 pp); < adjusted (-4.2 pp)
-   Adjacent ranks: 60% < 70% observed (-7.1 pp); < adjusted (-7.4 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_over25: active | 1169 fixtures, 7016 selection-outcome observations | frozen 2, walk-forward 7014
-   Bands: 0% 27/388 (7.0% observed), mean raw 3.9%, gap +3.0 pp → 6.8% (+6.8 pp; obs rank 6, adj rank 6); 10% 309/3089 (10.0% observed), mean raw 9.9%, gap +0.1 pp → 10.0% (+0.0 pp; obs rank 5, adj rank 5); 20% 435/2272 (19.1% observed), mean raw 19.5%, gap -0.3 pp → 19.1% (-0.9 pp; obs rank 4, adj rank 4); 30% 265/906 (29.2% observed), mean raw 28.9%, gap +0.4 pp → 29.3% (-0.7 pp; obs rank 3, adj rank 3)
-   Bands: 40% 99/293 (33.8% observed), mean raw 38.9%, gap -5.1 pp → 34.0% (-6.0 pp; obs rank 2, adj rank 2); 50% 34/67 (50.7% observed), mean raw 47.9%, gap +2.8 pp → 50.6% (+0.6 pp; obs rank 1, adj rank 1); 60% 1/1 (100.0% observed), mean raw 55.8%, gap +44.2 pp; raw (insufficient band evidence); 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 0.6 pp | max direct-band gap: 5.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.0 pp); < adjusted (-3.2 pp); 10% < 20% observed (-9.1 pp); < adjusted (-9.1 pp); 20% < 30% observed (-10.1 pp); < adjusted (-10.1 pp)
-   Adjacent ranks: 30% < 40% observed (-4.5 pp); < adjusted (-4.7 pp); 40% < 50% observed (-17.0 pp); < adjusted (-16.7 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:1x2_btts: active | 1169 fixtures, 7014 selection-outcome observations | frozen 0, walk-forward 7014 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 17/475 (3.6% observed), mean raw 3.3%, gap +0.3 pp → 3.5% (+3.5 pp; obs rank 6, adj rank 6); 10% 265/2613 (10.1% observed), mean raw 10.2%, gap -0.1 pp → 10.1% (+0.1 pp; obs rank 5, adj rank 5); 20% 569/2768 (20.6% observed), mean raw 19.0%, gap +1.6 pp → 20.6% (+0.6 pp; obs rank 4, adj rank 4); 30% 236/906 (26.0% observed), mean raw 29.1%, gap -3.1 pp → 26.1% (-3.9 pp; obs rank 3, adj rank 3)
-   Bands: 40% 76/241 (31.5% observed), mean raw 38.1%, gap -6.6 pp → 31.9% (-8.1 pp; obs rank 2, adj rank 2); 50% 6/11 (54.5% observed), mean raw 46.5%, gap +8.1 pp → 52.4% (+2.4 pp; obs rank 1, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.3 pp | max direct-band gap: 8.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-6.6 pp); < adjusted (-6.6 pp); 10% < 20% observed (-10.4 pp); < adjusted (-10.4 pp); 20% < 30% observed (-5.5 pp); < adjusted (-5.5 pp)
-   Adjacent ranks: 30% < 40% observed (-5.5 pp); < adjusted (-5.8 pp); 40% < 50% observed (-23.0 pp); < adjusted (-20.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- soccer:all: active | 1177 fixtures, 11700 selection-outcome observations | frozen 44, walk-forward 11656 | markets: 1x2 3509, over25 2342, btts 2338, double_chance 3511
-   Bands: 0% n=0; raw; 10% 10/66 (15.2% observed), mean raw 14.0%, gap +1.2 pp → 14.5% (+4.5 pp; obs rank 9, adj rank 9); 20% 265/1249 (21.2% observed), mean raw 20.7%, gap +0.6 pp → 21.2% (+1.2 pp; obs rank 8, adj rank 8); 30% 440/1471 (29.9% observed), mean raw 30.2%, gap -0.3 pp → 29.9% (-0.1 pp; obs rank 7, adj rank 7)
-   Bands: 40% 923/2029 (45.5% observed), mean raw 40.0%, gap +5.5 pp → 45.5% (+5.5 pp; obs rank 6, adj rank 6); 50% 1030/2060 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 5, adj rank 5); 60% 1108/2032 (54.5% observed), mean raw 60.0%, gap -5.5 pp → 54.6% (-5.4 pp; obs rank 4, adj rank 4); 70% 1034/1475 (70.1% observed), mean raw 69.8%, gap +0.3 pp → 70.1% (+0.1 pp; obs rank 3, adj rank 3)
-   Bands: 80% 987/1252 (78.8% observed), mean raw 79.3%, gap -0.5 pp → 78.8% (-1.2 pp; obs rank 2, adj rank 2); 90% 56/66 (84.8% observed), mean raw 86.0%, gap -1.1 pp → 85.5% (-4.5 pp; obs rank 1, adj rank 1); 100% n=0; raw
-   Full-band ECE (descriptive): 2.1 pp | max direct-band gap: 5.5 pp | supported bands: 9/11.
-   Adjacent ranks: 10% < 20% observed (-6.1 pp); < adjusted (-6.7 pp); 20% < 30% observed (-8.7 pp); < adjusted (-8.7 pp); 30% < 40% observed (-15.6 pp); < adjusted (-15.6 pp)
-   Adjacent ranks: 40% < 50% observed (-4.5 pp); < adjusted (-4.5 pp); 50% < 60% observed (-4.5 pp); < adjusted (-4.6 pp); 60% < 70% observed (-15.6 pp); < adjusted (-15.5 pp)
-   Adjacent ranks: 70% < 80% observed (-8.7 pp); < adjusted (-8.7 pp); 80% < 90% observed (-6.0 pp); < adjusted (-6.7 pp)
-   Pairwise comparisons: 36/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner: active | 429 fixtures, 857 selection-outcome observations | frozen 31, walk-forward 826
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 1/13 (7.7% observed), mean raw 23.4%, gap -15.7 pp → 13.0% (-7.0 pp; obs rank 7, adj rank 7); 30% 29/92 (31.5% observed), mean raw 30.9%, gap +0.6 pp → 31.4% (+1.4 pp; obs rank 6, adj rank 6)
-   Bands: 40% 71/197 (36.0% observed), mean raw 40.4%, gap -4.3 pp → 36.2% (-3.8 pp; obs rank 5, adj rank 5); 50% 126/252 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 4, adj rank 4); 60% 126/196 (64.3% observed), mean raw 59.7%, gap +4.6 pp → 64.1% (+4.1 pp; obs rank 3, adj rank 3); 70% 62/92 (67.4% observed), mean raw 69.1%, gap -1.7 pp → 67.6% (-2.4 pp; obs rank 2, adj rank 2)
-   Bands: 80% 14/15 (93.3% observed), mean raw 76.7%, gap +16.6 pp → 88.0% (+8.0 pp; obs rank 1, adj rank 1); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.8 pp | max direct-band gap: 16.6 pp | supported bands: 7/11.
-   Adjacent ranks: 20% < 30% observed (-23.8 pp); < adjusted (-18.3 pp); 30% < 40% observed (-4.5 pp); < adjusted (-4.9 pp); 40% < 50% observed (-14.0 pp); < adjusted (-13.8 pp)
-   Adjacent ranks: 50% < 60% observed (-14.3 pp); < adjusted (-14.1 pp); 60% < 70% observed (-3.1 pp); < adjusted (-3.6 pp); 70% < 80% observed (-25.9 pp); < adjusted (-20.4 pp)
-   Pairwise comparisons: 21/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nba:winner_total: active | 428 fixtures, 1712 selection-outcome observations | frozen 0, walk-forward 1712 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 24/137 (17.5% observed), mean raw 1.2%, gap +16.3 pp → 16.3% (+16.3 pp; obs rank 6, adj rank 6); 10% 26/125 (20.8% observed), mean raw 10.2%, gap +10.6 pp → 20.0% (+10.0 pp; obs rank 5, adj rank 5); 20% 115/472 (24.4% observed), mean raw 20.9%, gap +3.4 pp → 24.3% (+4.3 pp; obs rank 3, adj rank 4); 30% 178/710 (25.1% observed), mean raw 29.6%, gap -4.6 pp → 25.1% (-4.9 pp; obs rank 2, adj rank 3)
-   Bands: 40% 82/255 (32.2% observed), mean raw 38.4%, gap -6.3 pp → 32.5% (-7.5 pp; obs rank 1, adj rank 2); 50% 3/13 (23.1% observed), mean raw 48.2%, gap -25.1 pp → 34.8% (-15.2 pp; obs rank 4, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 6.0 pp | max direct-band gap: 25.1 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-3.3 pp); < adjusted (-3.7 pp); 10% < 20% observed (-3.6 pp); < adjusted (-4.3 pp); 20% < 30% observed (-0.7 pp); < adjusted (-0.9 pp)
-   Adjacent ranks: 30% < 40% observed (-7.1 pp); < adjusted (-7.3 pp); 40% > 50% observed (+9.1 pp); < adjusted (-2.3 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 20% 24.4% > 50% 23.1% (+1.3 pp; adjusted 24.3% vs 34.8%); 30% 25.1% > 50% 23.1% (+2.0 pp; adjusted 25.1% vs 34.8%); 40% 32.2% > 50% 23.1% (+9.1 pp; adjusted 32.5% vs 34.8%)
- nfl:winner: active | 193 fixtures, 579 selection-outcome observations | frozen 2, walk-forward 577
-   Bands: 0% 2/193 (1.0% observed), mean raw 1.7%, gap -0.7 pp → 1.0% (+1.0 pp; obs rank 4, adj rank 4); 10% n=0; raw; 20% n=0; raw; 30% 0/6 (0.0% observed), mean raw 32.8%, gap -32.8 pp; raw (insufficient band evidence)
-   Bands: 40% 51/125 (40.8% observed), mean raw 40.7%, gap +0.1 pp → 40.7% (+0.7 pp; obs rank 3, adj rank 3); 50% 72/152 (47.4% observed), mean raw 50.0%, gap -2.7 pp → 47.5% (-2.5 pp; obs rank 2, adj rank 2); 60% 64/99 (64.6% observed), mean raw 58.7%, gap +5.9 pp → 64.2% (+4.2 pp; obs rank 1, adj rank 1); 70% 4/4 (100.0% observed), mean raw 66.3%, gap +33.7 pp; raw (insufficient band evidence)
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 2.5 pp | max direct-band gap: 5.9 pp | supported bands: 4/11.
-   Adjacent ranks: 40% < 50% observed (-6.6 pp); < adjusted (-6.8 pp); 50% < 60% observed (-17.3 pp); < adjusted (-16.7 pp)
-   Pairwise comparisons: 6/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nfl:winner_total: active | 193 fixtures, 1158 selection-outcome observations | frozen 0, walk-forward 1158 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 2/410 (0.5% observed), mean raw 0.9%, gap -0.4 pp → 0.5% (+0.5 pp; obs rank 5, adj rank 5); 10% 18/84 (21.4% observed), mean raw 10.6%, gap +10.8 pp → 20.2% (+10.2 pp; obs rank 3, adj rank 4); 20% 46/226 (20.4% observed), mean raw 21.1%, gap -0.8 pp → 20.3% (+0.3 pp; obs rank 4, adj rank 3); 30% 113/382 (29.6% observed), mean raw 29.3%, gap +0.3 pp → 29.6% (-0.4 pp; obs rank 1, adj rank 1)
-   Bands: 40% 14/56 (25.0% observed), mean raw 37.3%, gap -12.3 pp → 27.3% (-12.7 pp; obs rank 2, adj rank 2); 50% n=0; raw; 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.8 pp | max direct-band gap: 12.3 pp | supported bands: 5/11.
-   Adjacent ranks: 0% < 10% observed (-20.9 pp); < adjusted (-19.7 pp); 10% > 20% observed (+1.1 pp); < adjusted (-0.1 pp); 20% < 30% observed (-9.2 pp); < adjusted (-9.3 pp)
-   Adjacent ranks: 30% > 40% observed (+4.6 pp); > adjusted (+2.3 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 10% 21.4% > 20% 20.4% (+1.1 pp; adjusted 20.2% vs 20.3%); 30% 29.6% > 40% 25.0% (+4.6 pp; adjusted 29.6% vs 27.3%)
- nhl:winner: active | 566 fixtures, 1132 selection-outcome observations | frozen 4, walk-forward 1128
-   Bands: 0% n=0; raw; 10% n=0; raw; 20% 0/2 (0.0% observed), mean raw 24.7%, gap -24.7 pp; raw (insufficient band evidence); 30% 28/71 (39.4% observed), mean raw 32.1%, gap +7.4 pp → 38.3% (+8.3 pp; obs rank 5, adj rank 5)
-   Bands: 40% 124/300 (41.3% observed), mean raw 41.0%, gap +0.4 pp → 41.3% (+1.3 pp; obs rank 4, adj rank 4); 50% 193/386 (50.0% observed), mean raw 50.0%, gap +0.0 pp → 50.0% (+0.0 pp; obs rank 3, adj rank 3); 60% 176/300 (58.7% observed), mean raw 59.0%, gap -0.4 pp → 58.7% (-1.3 pp; obs rank 2, adj rank 2); 70% 43/71 (60.6% observed), mean raw 68.0%, gap -7.4 pp → 61.7% (-8.3 pp; obs rank 1, adj rank 1)
-   Bands: 80% 2/2 (100.0% observed), mean raw 75.3%, gap +24.7 pp; raw (insufficient band evidence); 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 1.2 pp | max direct-band gap: 7.4 pp | supported bands: 5/11.
-   Adjacent ranks: 30% < 40% observed (-1.9 pp); < adjusted (-3.0 pp); 40% < 50% observed (-8.7 pp); < adjusted (-8.7 pp); 50% < 60% observed (-8.7 pp); < adjusted (-8.7 pp)
-   Adjacent ranks: 60% < 70% observed (-1.9 pp); < adjusted (-3.0 pp)
-   Pairwise comparisons: 10/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): none among eligible bands.
- nhl:winner_total: active | 566 fixtures, 2264 selection-outcome observations | frozen 0, walk-forward 2264 | live frozen evidence: none (replay only; not live accuracy)
-   Bands: 0% 20/88 (22.7% observed), mean raw 1.4%, gap +21.3 pp → 20.4% (+20.4 pp; obs rank 6, adj rank 6); 10% 38/162 (23.5% observed), mean raw 10.9%, gap +12.6 pp → 22.7% (+12.7 pp; obs rank 5, adj rank 5); 20% 192/804 (23.9% observed), mean raw 20.9%, gap +3.0 pp → 23.8% (+3.8 pp; obs rank 4, adj rank 4); 30% 244/954 (25.6% observed), mean raw 29.4%, gap -3.8 pp → 25.6% (-4.4 pp; obs rank 3, adj rank 3)
-   Bands: 40% 69/245 (28.2% observed), mean raw 38.3%, gap -10.1 pp → 28.6% (-11.4 pp; obs rank 1, adj rank 2); 50% 3/11 (27.3% observed), mean raw 47.3%, gap -20.0 pp → 38.1% (-11.9 pp; obs rank 2, adj rank 1); 60% n=0; raw; 70% n=0; raw
-   Bands: 80% n=0; raw; 90% n=0; raw; 100% n=0; raw
-   Full-band ECE (descriptive): 5.6 pp | max direct-band gap: 21.3 pp | supported bands: 6/11.
-   Adjacent ranks: 0% < 10% observed (-0.7 pp); < adjusted (-2.3 pp); 10% < 20% observed (-0.4 pp); < adjusted (-1.2 pp); 20% < 30% observed (-1.7 pp); < adjusted (-1.8 pp)
-   Adjacent ranks: 30% < 40% observed (-2.6 pp); < adjusted (-3.0 pp); 40% > 50% observed (+0.9 pp); < adjusted (-9.5 pp)
-   Pairwise comparisons: 15/55 eligible; full list omitted from this text report.
-   Observed rank inversions (all pairs): 40% 28.2% > 50% 27.3% (+0.9 pp; adjusted 28.6% vs 38.1%)

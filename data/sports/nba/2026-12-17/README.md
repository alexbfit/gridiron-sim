# NBA 2026-12-17 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-17.csv` (107 rows, 3 games)
- Sources: odds api 3 games / 18 credits (39 players), kalshi (39 players)
- Projected: 76 players (0 full props, 39 partial, 37 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [unprojected] Jrue Holiday ($6200, POR) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| DAL@PHI | -8.5 | 224.5 |
| POR@IND | 2.0 | 227.0 |
| ATL@DEN | -4.5 | 234.5 |

- Double-double check vs Kalshi: 34 players, mean |dP| 0.019

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11000 | 61.3 | 77.75 | 101.0 | 0.804 | 5.58 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10400 | 53.4 | 68.25 | 91.0 | 0.42 | 5.14 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9400 | 49.4 | 63.5 | 86.25 | 0.386 | 5.25 |
| Joel Embiid | PHI | C/UTIL | 8500 | 42.2 | 55.25 | 76.25 | 0.384 | 4.97 |
| Jamal Murray | DEN | PG/G/UTIL | 8200 | 40.6 | 53.0 | 72.5 | 0.143 | 4.96 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8100 | 38.6 | 50.75 | 69.5 | 0.087 | 4.77 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 7800 | 38.6 | 51.75 | 71.0 | 0.374 | 4.95 |
| LeBron James | PHI | PF/F/UTIL | 7600 | 37.9 | 50.25 | 69.5 | 0.269 | 4.98 |
| Ja Morant | POR | PG/SG/G/UTIL | 6800 | 37.6 | 49.75 | 69.0 | 0.17 | 5.53 |
| Pascal Siakam | IND | PF/F/UTIL | 7700 | 36.6 | 48.0 | 66.25 | 0.102 | 4.75 |
| Donovan Clingan | POR | C/UTIL | 7200 | 36.1 | 48.25 | 67.0 | 0.483 | 5.02 |
| Ivica Zubac | IND | C/UTIL | 6600 | 34.7 | 46.25 | 64.0 | 0.522 | 5.25 |
| Nickeil Alexander-Walker | ATL | PG/SG/G/UTIL | 7200 | 33.8 | 44.75 | 62.0 | 0.03 | 4.70 |
| Onyeka Okongwu | ATL | C/UTIL | 6600 | 33.2 | 44.75 | 63.25 | 0.276 | 5.04 |
| Andrew Nembhard | IND | PG/SG/G/UTIL | 6300 | 31.6 | 43.0 | 61.0 | 0.211 | 5.01 |

## Lineups

```
#1   $50000  mean  271.5  p90  318.4  p98  365.9  own  271%  PG: Ja Morant | SG: DeMar DeRozan | SF: Dyson Daniels | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Trevon Brazile | UTIL: Onyeka Okongwu
#2   $50000  mean  269.5  p90  316.2  p98  364.5  own  260%  PG: Jamal Murray | SG: Dyson Daniels | SF: Toumani Camara | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Morez Johnson | UTIL: Trevon Brazile
#3   $49900  mean  269.4  p90  317.0  p98  358.8  own  262%  PG: Ja Morant | SG: Cameron Johnson | SF: Dyson Daniels | PF: Morez Johnson | C: Nikola Jokic | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Onyeka Okongwu
#4   $49800  mean  278.4  p90  323.7  p98  355.6  own  319%  PG: Ja Morant | SG: DeMar DeRozan | SF: Deni Avdija | PF: Morez Johnson | C: Nikola Jokic | G: Kingston Flemings | F: Trevon Brazile | UTIL: Ivica Zubac
#5   $49900  mean  271.1  p90  317.3  p98  355.1  own  278%  PG: Jamal Murray | SG: Ja Morant | SF: Kelly Oubre Jr. | PF: Morez Johnson | C: Nikola Jokic | G: Kingston Flemings | F: Trevon Brazile | UTIL: Onyeka Okongwu
#6   $50000  mean  270.7  p90  316.6  p98  355.0  own  262%  PG: Ja Morant | SG: Dyson Daniels | SF: Christian Braun | PF: Luguentz Dort | C: Nikola Jokic | G: Kingston Flemings | F: Trevon Brazile | UTIL: Ivica Zubac
#7   $50000  mean  270.2  p90  314.2  p98  354.9  own  254%  PG: Ja Morant | SG: Andrew Nembhard | SF: Deni Avdija | PF: Obi Toppin | C: Nikola Jokic | G: Christian Braun | F: DeMar DeRozan | UTIL: Morez Johnson
#8   $50000  mean  270.3  p90  315.2  p98  350.8  own  260%  PG: Cooper Flagg | SG: Ja Morant | SF: Naji Marshall | PF: Deni Avdija | C: Ivica Zubac | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Trevon Brazile
#9   $50000  mean  266.8  p90  311.0  p98  342.4  own  225%  PG: Cooper Flagg | SG: Dyson Daniels | SF: DeMar DeRozan | PF: Deni Avdija | C: Ivica Zubac | G: Aaron Nesmith | F: Morez Johnson | UTIL: Trevon Brazile
#10  $50000  mean  266.3  p90  311.7  p98  344.8  own  219%  PG: Cooper Flagg | SG: Andrew Nembhard | SF: Deni Avdija | PF: Rui Hachimura | C: Ivica Zubac | G: DeMar DeRozan | F: Naji Marshall | UTIL: Morez Johnson
#11  $50000  mean  262.6  p90  307.1  p98  341.3  own  194%  PG: Cooper Flagg | SG: Zaccharie Risacher | SF: Naji Marshall | PF: Deni Avdija | C: Joel Embiid | G: DeMar DeRozan | F: Rui Hachimura | UTIL: Luguentz Dort
#12  $50000  mean  261.9  p90  305.3  p98  334.1  own  187%  PG: Cooper Flagg | SG: Cameron Johnson | SF: Naji Marshall | PF: Deni Avdija | C: Onyeka Okongwu | G: DeMar DeRozan | F: Luguentz Dort | UTIL: Ivica Zubac
#13  $50000  mean  258.6  p90  302.5  p98  336.1  own  168%  PG: Cooper Flagg | SG: Dyson Daniels | SF: Aaron Nesmith | PF: Rui Hachimura | C: Ivica Zubac | G: Andrew Nembhard | F: Naji Marshall | UTIL: Luguentz Dort
#14  $49900  mean  257.2  p90  303.0  p98  337.7  own  156%  PG: Cooper Flagg | SG: Dyson Daniels | SF: Naji Marshall | PF: Rui Hachimura | C: Donovan Clingan | G: Zaccharie Risacher | F: Luguentz Dort | UTIL: Onyeka Okongwu
#15  $50000  mean  253.2  p90  296.8  p98  328.6  own  145%  PG: Jamal Murray | SG: Andrew Nembhard | SF: Naji Marshall | PF: LeBron James | C: Donovan Clingan | G: Aaron Nesmith | F: Rui Hachimura | UTIL: Daniel Gafford
#16  $49900  mean  252.8  p90  296.1  p98  324.9  own  144%  PG: Jamal Murray | SG: Aaron Nesmith | SF: Toumani Camara | PF: LeBron James | C: Joel Embiid | G: Zaccharie Risacher | F: Luguentz Dort | UTIL: Donovan Clingan
#17  $50000  mean  252.2  p90  295.8  p98  325.9  own  137%  PG: Jamal Murray | SG: Andrew Nembhard | SF: Aaron Nesmith | PF: LeBron James | C: Joel Embiid | G: Zaccharie Risacher | F: Obi Toppin | UTIL: Onyeka Okongwu
#18  $49800  mean  251.1  p90  293.9  p98  328.0  own  137%  PG: Jamal Murray | SG: Andrew Nembhard | SF: Aaron Nesmith | PF: LeBron James | C: Donovan Clingan | G: Cameron Johnson | F: Luguentz Dort | UTIL: Onyeka Okongwu
#19  $49900  mean  249.5  p90  293.9  p98  328.7  own  129%  PG: Andrew Nembhard | SG: VJ Edgecombe | SF: Christian Braun | PF: LeBron James | C: Joel Embiid | G: Zaccharie Risacher | F: Aaron Nesmith | UTIL: Donovan Clingan
#20  $50000  mean  249.3  p90  291.8  p98  321.4  own  123%  PG: Jamal Murray | SG: Christian Braun | SF: Toumani Camara | PF: LeBron James | C: Joel Embiid | G: Caleb Martin | F: Obi Toppin | UTIL: Donovan Clingan
```

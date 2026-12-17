# NBA 2026-12-17 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-17.csv` (107 rows, 3 games)
- Sources: odds api 3 games / 18 credits (43 players), kalshi (41 players)
- Projected: 75 players (0 full props, 43 partial, 32 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| DAL@PHI | -8.0 | 224.0 |
| POR@IND | 1.5 | 227.0 |
| ATL@DEN | -4.5 | 234.5 |

- Double-double check vs Kalshi: 37 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11000 | 61.3 | 77.5 | 100.75 | 0.799 | 5.57 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10400 | 53.5 | 68.5 | 91.0 | 0.422 | 5.15 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9400 | 48.6 | 62.5 | 84.5 | 0.367 | 5.17 |
| Joel Embiid | PHI | C/UTIL | 8500 | 42.1 | 55.25 | 76.0 | 0.396 | 4.96 |
| Jamal Murray | DEN | PG/G/UTIL | 8200 | 40.8 | 53.25 | 72.75 | 0.14 | 4.97 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 7800 | 38.8 | 52.0 | 71.25 | 0.381 | 4.97 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8100 | 38.4 | 50.5 | 69.5 | 0.094 | 4.74 |
| Ja Morant | POR | PG/SG/G/UTIL | 6800 | 37.5 | 49.5 | 69.0 | 0.165 | 5.52 |
| LeBron James | PHI | PF/F/UTIL | 7600 | 37.3 | 49.5 | 68.75 | 0.25 | 4.90 |
| Pascal Siakam | IND | PF/F/UTIL | 7700 | 36.2 | 47.75 | 66.25 | 0.108 | 4.70 |
| Donovan Clingan | POR | C/UTIL | 7200 | 35.9 | 48.0 | 66.75 | 0.483 | 4.98 |
| Ivica Zubac | IND | C/UTIL | 6600 | 34.6 | 46.25 | 63.75 | 0.529 | 5.24 |
| Nickeil Alexander-Walker | ATL | PG/SG/G/UTIL | 7200 | 34.4 | 45.5 | 62.75 | 0.031 | 4.77 |
| Onyeka Okongwu | ATL | C/UTIL | 6600 | 33.3 | 44.75 | 63.25 | 0.272 | 5.05 |
| Kingston Flemings | ATL | PG/G/UTIL | 5200 | 30.3 | 41.5 | 59.75 | 0.184 | 5.83 |

## Lineups

```
#1   $50000  mean  268.4  p90  317.9  p98  375.2  own  263%  PG: Jamal Murray | SG: Zaccharie Risacher | SF: Aaron Wiggins | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Morez Johnson | UTIL: Onyeka Okongwu
#2   $50000  mean  270.6  p90  318.9  p98  365.6  own  281%  PG: Ja Morant | SG: Dyson Daniels | SF: Luguentz Dort | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Morez Johnson | UTIL: Daniel Gafford
#3   $50000  mean  271.7  p90  319.7  p98  363.0  own  289%  PG: Jamal Murray | SG: Ja Morant | SF: Christian Braun | PF: Morez Johnson | C: Nikola Jokic | G: Kingston Flemings | F: Trevon Brazile | UTIL: Onyeka Okongwu
#4   $50000  mean  272.2  p90  320.4  p98  363.0  own  277%  PG: Cooper Flagg | SG: Zaccharie Risacher | SF: Naji Marshall | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Morez Johnson | UTIL: Daniel Gafford
#5   $49900  mean  269.3  p90  316.2  p98  362.2  own  284%  PG: Jamal Murray | SG: Ja Morant | SF: Aaron Nesmith | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Derrick Jones Jr. | UTIL: Morez Johnson
#6   $49900  mean  269.7  p90  317.1  p98  361.0  own  254%  PG: Jamal Murray | SG: Ja Morant | SF: Naji Marshall | PF: Rui Hachimura | C: Nikola Jokic | G: DeMar DeRozan | F: Morez Johnson | UTIL: Onyeka Okongwu
#7   $49900  mean  268.3  p90  316.9  p98  360.9  own  275%  PG: Ja Morant | SG: Andrew Nembhard | SF: Cameron Johnson | PF: Rui Hachimura | C: Nikola Jokic | G: Kingston Flemings | F: Morez Johnson | UTIL: Onyeka Okongwu
#8   $50000  mean  269.2  p90  313.4  p98  349.8  own  263%  PG: Cooper Flagg | SG: Ja Morant | SF: Naji Marshall | PF: Deni Avdija | C: Ivica Zubac | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Trevon Brazile
#9   $49900  mean  264.3  p90  307.8  p98  340.8  own  222%  PG: Cooper Flagg | SG: Ja Morant | SF: Deni Avdija | PF: Rui Hachimura | C: Ivica Zubac | G: DeMar DeRozan | F: Luguentz Dort | UTIL: Trevon Brazile
#10  $50000  mean  261.3  p90  305.5  p98  342.3  own  191%  PG: Cooper Flagg | SG: Aaron Nesmith | SF: Naji Marshall | PF: Deni Avdija | C: Donovan Clingan | G: DeMar DeRozan | F: Trevon Brazile | UTIL: Ivica Zubac
#11  $50000  mean  262.1  p90  304.5  p98  334.1  own  195%  PG: Cooper Flagg | SG: Zaccharie Risacher | SF: Naji Marshall | PF: Deni Avdija | C: Onyeka Okongwu | G: Jamal Murray | F: DeMar DeRozan | UTIL: Trevon Brazile
#12  $50000  mean  260.5  p90  303.3  p98  331.0  own  187%  PG: Cooper Flagg | SG: Dyson Daniels | SF: Luguentz Dort | PF: Deni Avdija | C: Donovan Clingan | G: Zaccharie Risacher | F: DeMar DeRozan | UTIL: Trevon Brazile
#13  $50000  mean  259.4  p90  302.4  p98  332.6  own  182%  PG: Cooper Flagg | SG: Dyson Daniels | SF: Zaccharie Risacher | PF: Trevon Brazile | C: Ivica Zubac | G: Jamal Murray | F: DeMar DeRozan | UTIL: Daniel Gafford
#14  $50000  mean  258.8  p90  301.1  p98  332.6  own  179%  PG: Jamal Murray | SG: Christian Braun | SF: Naji Marshall | PF: Deni Avdija | C: Joel Embiid | G: Zaccharie Risacher | F: DeMar DeRozan | UTIL: Ivica Zubac
#15  $49800  mean  254.2  p90  299.6  p98  339.2  own  155%  PG: Aaron Wiggins | SG: Dyson Daniels | SF: Naji Marshall | PF: Deni Avdija | C: Onyeka Okongwu | G: Christian Braun | F: Luguentz Dort | UTIL: Ivica Zubac
#16  $49900  mean  249.8  p90  294.9  p98  326.0  own  137%  PG: Aaron Wiggins | SG: Dyson Daniels | SF: Toumani Camara | PF: LeBron James | C: Onyeka Okongwu | G: Christian Braun | F: Aaron Nesmith | UTIL: Ivica Zubac
#17  $50000  mean  248.6  p90  292.1  p98  326.2  own  125%  PG: Aaron Wiggins | SG: Dyson Daniels | SF: Toumani Camara | PF: LeBron James | C: Joel Embiid | G: Aaron Nesmith | F: Luguentz Dort | UTIL: Daniel Gafford
#18  $50000  mean  248.4  p90  291.0  p98  322.2  own  119%  PG: Aaron Wiggins | SG: Dyson Daniels | SF: Luguentz Dort | PF: LeBron James | C: Joel Embiid | G: Christian Braun | F: Obi Toppin | UTIL: Donovan Clingan
#19  $49900  mean  246.9  p90  288.0  p98  320.0  own  119%  PG: Nickeil Alexander-Walker | SG: Christian Braun | SF: Toumani Camara | PF: LeBron James | C: Joel Embiid | G: Cameron Johnson | F: Luguentz Dort | UTIL: Donovan Clingan
#20  $50000  mean  246.3  p90  288.0  p98  317.9  own  113%  PG: Andrew Nembhard | SG: Cameron Johnson | SF: Toumani Camara | PF: LeBron James | C: Joel Embiid | G: Aaron Wiggins | F: Derrick Jones Jr. | UTIL: Donovan Clingan
```

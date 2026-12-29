# NBA 2026-12-29 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-29.csv` (105 rows, 3 games)
- Sources: odds api 3 games / 18 credits (42 players), kalshi (40 players)
- Projected: 74 players (0 full props, 42 partial, 32 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| CHI@ATL | -5.5 | 234.0 |
| ORL@CHA | -1.0 | 204.25 |
| LAC@IND | -9.5 | 220.5 |
| MIA@DAL | 2.5 | 230.5 |
| SAS@MEM | 3.5 | 218.5 |
| MIL@OKC | -12.5 | 226.5 |
| BKN@POR | -9.5 | 223.5 |
| PHI@SAC | 8.75 | 227.0 |
| HOU@LAL | 1.75 | 224.5 |

- Double-double check vs Kalshi: 30 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11700 | 60.0 | 76.0 | 99.25 | 0.597 | 5.12 |
| Victor Wembanyama | SA | C/UTIL | 12000 | 58.4 | 73.25 | 95.75 | 0.661 | 4.87 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 54.9 | 69.75 | 92.5 | 0.693 | 4.99 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10000 | 50.1 | 64.0 | 86.25 | 0.177 | 5.01 |
| Bam Adebayo | MIA | C/UTIL | 7600 | 40.3 | 53.25 | 72.75 | 0.352 | 5.31 |
| Stephon Castle | SA | SG/G/UTIL | 8300 | 37.0 | 49.25 | 68.5 | 0.237 | 4.46 |
| Kel'el Ware | MIL | PF/C/F/UTIL | 7000 | 36.7 | 48.75 | 66.5 | 0.517 | 5.25 |
| Dylan Harper | SA | PG/SG/G/UTIL | 7800 | 36.5 | 48.5 | 66.75 | 0.146 | 4.68 |
| Cedric Coward | MEM | SG/G/UTIL | 7600 | 35.1 | 46.75 | 65.0 | 0.245 | 4.62 |
| Tyler Herro | MIL | SG/G/UTIL | 7200 | 34.1 | 45.5 | 63.75 | 0.077 | 4.74 |
| Isaiah Hartenstein | OKC | C/UTIL | 6600 | 33.4 | 45.0 | 63.5 | 0.344 | 5.07 |
| Cam Spencer | MEM | PG/G/UTIL | 7100 | 33.3 | 44.75 | 63.5 | 0.2 | 4.68 |
| Brayden Burries | MIL | PG/SG/G/UTIL | 6200 | 33.0 | 44.5 | 63.25 | 0.167 | 5.32 |
| Cameron Boozer | MEM | PF/F/UTIL | 7900 | 31.7 | 43.0 | 60.75 | 0.201 | 4.01 |
| Aday Mara | OKC | PF/C/F/UTIL | 6400 | 30.9 | 42.0 | 59.5 | 0.263 | 4.83 |

## Lineups

```
#1   $50000  mean  252.0  p90  299.8  p98  358.7  own  246%  PG: Cooper Flagg | SG: Klay Thompson | SF: Pelle Larsson | PF: Morez Johnson | C: Bam Adebayo | G: Davion Mitchell | F: Santi Aldama | UTIL: Isaiah Hartenstein
#2   $49900  mean  253.1  p90  299.2  p98  353.9  own  282%  PG: Davion Mitchell | SG: Brayden Burries | SF: Cooper Flagg | PF: Morez Johnson | C: Bam Adebayo | G: Zaccharie Risacher | F: Santi Aldama | UTIL: Isaiah Stewart
#3   $50000  mean  251.9  p90  298.6  p98  353.1  own  265%  PG: Cooper Flagg | SG: Caleb Martin | SF: Jaylen Wells | PF: Kel'el Ware | C: Bam Adebayo | G: Davion Mitchell | F: Morez Johnson | UTIL: Santi Aldama
#4   $50000  mean  252.3  p90  297.3  p98  350.7  own  256%  PG: Shai Gilgeous-Alexander | SG: Brayden Burries | SF: Kenrich Williams | PF: Kel'el Ware | C: Isaiah Hartenstein | G: Jared McCain | F: Morez Johnson | UTIL: Zach Edey
#5   $50000  mean  255.1  p90  301.6  p98  350.6  own  287%  PG: Shai Gilgeous-Alexander | SG: Brayden Burries | SF: Kenrich Williams | PF: Kel'el Ware | C: Bam Adebayo | G: Kasparas Jakucionis | F: Santi Aldama | UTIL: Isaiah Hartenstein
#6   $50000  mean  254.8  p90  300.9  p98  348.8  own  274%  PG: Davion Mitchell | SG: Klay Thompson | SF: Cooper Flagg | PF: Kel'el Ware | C: Bam Adebayo | G: Scotty Pippen Jr. | F: Morez Johnson | UTIL: Zach Edey
#7   $50000  mean  254.4  p90  300.4  p98  347.6  own  308%  PG: Brayden Burries | SG: Klay Thompson | SF: Cooper Flagg | PF: Kel'el Ware | C: Bam Adebayo | G: Ryan Conwell | F: Morez Johnson | UTIL: Santi Aldama
#8   $50000  mean  252.9  p90  298.4  p98  347.5  own  281%  PG: Cooper Flagg | SG: Brayden Burries | SF: Kenrich Williams | PF: Morez Johnson | C: Bam Adebayo | G: Davion Mitchell | F: Pelle Larsson | UTIL: Zach Edey
#9   $50000  mean  254.6  p90  300.0  p98  339.1  own  271%  PG: Davion Mitchell | SG: Brayden Burries | SF: Cooper Flagg | PF: Kel'el Ware | C: Isaiah Hartenstein | G: Kasparas Jakucionis | F: Ousmane Dieng | UTIL: Zach Edey
#10  $50000  mean  251.7  p90  297.4  p98  334.4  own  240%  PG: Brayden Burries | SG: AJ Green | SF: Zaccharie Risacher | PF: Giannis Antetokounmpo | C: Kel'el Ware | G: Davion Mitchell | F: Santi Aldama | UTIL: Isaiah Hartenstein
#11  $49900  mean  247.9  p90  292.1  p98  335.8  own  164%  PG: Shai Gilgeous-Alexander | SG: AJ Green | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Isaiah Hartenstein | G: Kasparas Jakucionis | F: Aday Mara | UTIL: Santi Aldama
#12  $49900  mean  247.6  p90  291.2  p98  326.1  own  164%  PG: Shai Gilgeous-Alexander | SG: Kasparas Jakucionis | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Isaiah Hartenstein | G: Scotty Pippen Jr. | F: Aday Mara | UTIL: Zach Edey
#13  $50000  mean  246.7  p90  288.4  p98  322.6  own  156%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Klay Thompson | PF: Giannis Antetokounmpo | C: Zach Edey | G: AJ Green | F: Aday Mara | UTIL: Kasparas Jakucionis
#14  $50000  mean  244.6  p90  286.0  p98  320.2  own  147%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Aday Mara | G: Kasparas Jakucionis | F: Tobias Harris | UTIL: Isaiah Stewart
#15  $50000  mean  244.6  p90  286.1  p98  316.9  own  153%  PG: Shai Gilgeous-Alexander | SG: Tyler Herro | SF: Zaccharie Risacher | PF: Giannis Antetokounmpo | C: Zach Edey | G: AJ Green | F: Tobias Harris | UTIL: Kasparas Jakucionis
#16  $50000  mean  240.8  p90  282.4  p98  313.6  own  130%  PG: Cam Spencer | SG: Dylan Harper | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Isaiah Stewart | G: Jared McCain | F: Aday Mara | UTIL: Scotty Pippen Jr.
#17  $50000  mean  239.6  p90  282.5  p98  312.9  own  125%  PG: Dylan Harper | SG: Tyler Herro | SF: Klay Thompson | PF: Aday Mara | C: Victor Wembanyama | G: AJ Green | F: Tobias Harris | UTIL: Scotty Pippen Jr.
#18  $50000  mean  238.8  p90  283.8  p98  322.9  own  113%  PG: Dylan Harper | SG: AJ Green | SF: Ousmane Dieng | PF: Aday Mara | C: Victor Wembanyama | G: Cam Spencer | F: Tobias Harris | UTIL: Isaiah Stewart
#19  $49900  mean  237.9  p90  280.7  p98  308.5  own  119%  PG: Dylan Harper | SG: Tyler Herro | SF: Pelle Larsson | PF: Tobias Harris | C: Victor Wembanyama | G: Jared McCain | F: Ousmane Dieng | UTIL: AJ Green
#20  $49900  mean  237.1  p90  280.3  p98  310.3  own  116%  PG: Cam Spencer | SG: Tyler Herro | SF: Kenrich Williams | PF: Tobias Harris | C: Victor Wembanyama | G: Jared McCain | F: Ousmane Dieng | UTIL: Isaiah Stewart
```

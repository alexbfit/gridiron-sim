# NBA 2026-12-29 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-29.csv` (105 rows, 3 games)
- Sources: odds api 3 games / 18 credits (43 players), kalshi (40 players)
- Projected: 74 players (0 full props, 43 partial, 31 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| CHI@ATL | -3.75 | 234.5 |
| LAC@IND | -9.5 | 220.5 |
| ORL@CHA | -3.5 | 204.75 |
| MIA@DAL | 2.5 | 230.5 |
| SAS@MEM | 6.0 | 218.0 |
| MIL@OKC | -12.5 | 226.5 |
| BKN@POR | -9.5 | 223.5 |
| PHI@SAC | 8.5 | 227.0 |
| HOU@LAL | 3.0 | 224.0 |

- Double-double check vs Kalshi: 30 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11700 | 59.9 | 75.75 | 99.0 | 0.597 | 5.12 |
| Victor Wembanyama | SA | C/UTIL | 12000 | 58.8 | 73.75 | 96.25 | 0.68 | 4.90 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 54.9 | 69.75 | 92.5 | 0.693 | 4.99 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10000 | 50.2 | 64.0 | 86.25 | 0.177 | 5.02 |
| Bam Adebayo | MIA | C/UTIL | 7600 | 40.4 | 53.25 | 72.75 | 0.352 | 5.32 |
| Kel'el Ware | MIL | PF/C/F/UTIL | 7000 | 36.8 | 48.75 | 66.5 | 0.522 | 5.26 |
| Stephon Castle | SA | SG/G/UTIL | 8300 | 36.8 | 49.25 | 68.25 | 0.274 | 4.43 |
| Dylan Harper | SA | PG/SG/G/UTIL | 7800 | 35.1 | 46.75 | 65.5 | 0.149 | 4.51 |
| Cedric Coward | MEM | SG/G/UTIL | 7600 | 35.1 | 46.75 | 65.0 | 0.245 | 4.62 |
| Tyler Herro | MIL | SG/G/UTIL | 7200 | 34.2 | 45.5 | 64.25 | 0.079 | 4.76 |
| Isaiah Hartenstein | OKC | C/UTIL | 6600 | 33.5 | 45.0 | 63.5 | 0.346 | 5.07 |
| Cam Spencer | MEM | PG/G/UTIL | 7100 | 33.1 | 44.5 | 63.5 | 0.201 | 4.66 |
| Brayden Burries | MIL | PG/SG/G/UTIL | 6200 | 32.9 | 44.25 | 63.25 | 0.167 | 5.31 |
| Cameron Boozer | MEM | PF/F/UTIL | 7900 | 31.6 | 42.75 | 61.0 | 0.207 | 3.99 |
| Aday Mara | OKC | PF/C/F/UTIL | 6400 | 31.1 | 42.25 | 59.75 | 0.269 | 4.85 |

## Lineups

```
#1   $50000  mean  255.4  p90  301.7  p98  350.6  own  290%  PG: Shai Gilgeous-Alexander | SG: Brayden Burries | SF: Kenrich Williams | PF: Kel'el Ware | C: Bam Adebayo | G: Kasparas Jakucionis | F: Santi Aldama | UTIL: Isaiah Hartenstein
#2   $49700  mean  252.3  p90  298.8  p98  349.0  own  261%  PG: Shai Gilgeous-Alexander | SG: Brayden Burries | SF: Ousmane Dieng | PF: Aday Mara | C: Bam Adebayo | G: Kasparas Jakucionis | F: Morez Johnson | UTIL: Isaiah Hartenstein
#3   $50000  mean  254.7  p90  300.9  p98  348.6  own  282%  PG: Cooper Flagg | SG: Brayden Burries | SF: Kenrich Williams | PF: Morez Johnson | C: Bam Adebayo | G: Davion Mitchell | F: Santi Aldama | UTIL: Zach Edey
#4   $49800  mean  252.4  p90  299.5  p98  348.2  own  285%  PG: Brayden Burries | SG: Tyler Herro | SF: Ousmane Dieng | PF: Kel'el Ware | C: Bam Adebayo | G: Jared McCain | F: Morez Johnson | UTIL: Isaiah Hartenstein
#5   $50000  mean  253.9  p90  300.4  p98  347.4  own  280%  PG: Davion Mitchell | SG: Zaccharie Risacher | SF: Cooper Flagg | PF: Kel'el Ware | C: Bam Adebayo | G: AJ Green | F: Morez Johnson | UTIL: Kasparas Jakucionis
#6   $49700  mean  255.4  p90  301.4  p98  346.2  own  311%  PG: Cooper Flagg | SG: Brayden Burries | SF: Pelle Larsson | PF: Kel'el Ware | C: Bam Adebayo | G: AJ Green | F: Morez Johnson | UTIL: Santi Aldama
#7   $50000  mean  258.3  p90  303.4  p98  346.2  own  316%  PG: Davion Mitchell | SG: Brayden Burries | SF: Cooper Flagg | PF: Kel'el Ware | C: Bam Adebayo | G: Kasparas Jakucionis | F: Santi Aldama | UTIL: Scotty Pippen Jr.
#8   $50000  mean  255.6  p90  302.2  p98  345.0  own  284%  PG: Brayden Burries | SG: Jared McCain | SF: Cooper Flagg | PF: Kel'el Ware | C: Isaiah Hartenstein | G: AJ Green | F: Morez Johnson | UTIL: Kasparas Jakucionis
#9   $50000  mean  253.8  p90  299.6  p98  337.7  own  251%  PG: Davion Mitchell | SG: Kasparas Jakucionis | SF: Cooper Flagg | PF: Kel'el Ware | C: Isaiah Hartenstein | G: Scotty Pippen Jr. | F: Aday Mara | UTIL: Morez Johnson
#10  $50000  mean  251.4  p90  294.6  p98  329.9  own  213%  PG: Shai Gilgeous-Alexander | SG: Kasparas Jakucionis | SF: Cooper Flagg | PF: Santi Aldama | C: Isaiah Hartenstein | G: Davion Mitchell | F: Ousmane Dieng | UTIL: Scotty Pippen Jr.
#11  $50000  mean  248.6  p90  289.6  p98  323.3  own  174%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Isaiah Hartenstein | G: Scotty Pippen Jr. | F: Santi Aldama | UTIL: Zach Edey
#12  $49900  mean  247.3  p90  289.7  p98  322.0  own  167%  PG: Shai Gilgeous-Alexander | SG: Scotty Pippen Jr. | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Aday Mara | G: Davion Mitchell | F: Santi Aldama | UTIL: Zach Edey
#13  $50000  mean  246.0  p90  288.3  p98  320.4  own  154%  PG: Shai Gilgeous-Alexander | SG: AJ Green | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Zach Edey | G: Davion Mitchell | F: Aday Mara | UTIL: Isaiah Stewart
#14  $49900  mean  245.1  p90  285.8  p98  322.8  own  158%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Kenrich Williams | PF: Giannis Antetokounmpo | C: Zach Edey | G: AJ Green | F: Aday Mara | UTIL: Scotty Pippen Jr.
#15  $50000  mean  243.9  p90  283.4  p98  314.0  own  135%  PG: Scotty Pippen Jr. | SG: Klay Thompson | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Victor Wembanyama | G: AJ Green | F: Aday Mara | UTIL: Zach Edey
#16  $50000  mean  240.1  p90  281.3  p98  310.9  own  132%  PG: Cam Spencer | SG: Tyler Herro | SF: Ousmane Dieng | PF: Giannis Antetokounmpo | C: Aday Mara | G: Jared McCain | F: Jaylen Wells | UTIL: Zach Edey
#17  $50000  mean  239.3  p90  278.6  p98  307.9  own  127%  PG: Jared McCain | SG: Caleb Martin | SF: Klay Thompson | PF: Giannis Antetokounmpo | C: Victor Wembanyama | G: AJ Green | F: Pelle Larsson | UTIL: Jaylen Wells
#18  $49800  mean  235.6  p90  276.2  p98  302.7  own  116%  PG: Cam Spencer | SG: Tyler Herro | SF: Klay Thompson | PF: Kenrich Williams | C: Victor Wembanyama | G: Jared McCain | F: Pelle Larsson | UTIL: Isaiah Stewart
#19  $50000  mean  233.2  p90  272.9  p98  306.6  own  105%  PG: Cam Spencer | SG: Cedric Coward | SF: Pelle Larsson | PF: Kenrich Williams | C: Victor Wembanyama | G: Tyler Herro | F: Bobby Portis | UTIL: Jaylen Wells
#20  $49900  mean  232.4  p90  274.5  p98  308.9  own  107%  PG: Cam Spencer | SG: Cedric Coward | SF: Zaccharie Risacher | PF: Kenrich Williams | C: Victor Wembanyama | G: Caleb Martin | F: Klay Thompson | UTIL: Isaiah Stewart
```

# NBA 2026-12-29 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-29.csv` (316 rows, 9 games)
- Sources: odds api 9 games / 54 credits (119 players), kalshi (116 players)
- Projected: 234 players (0 full props, 122 partial, 112 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [no_props_out] Quentin Grimes ($6300, LAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| CHI@ATL | -5.5 | 233.5 |
| ORL@CHA | -1.25 | 203.0 |
| LAC@IND | -9.5 | 221.5 |
| MIA@DAL | 2.0 | 230.0 |
| SAS@MEM | 3.5 | 218.5 |
| MIL@OKC | -12.0 | 226.5 |
| BKN@POR | -9.5 | 223.0 |
| PHI@SAC | 9.5 | 229.0 |
| HOU@LAL | 1.25 | 224.5 |

- Double-double check vs Kalshi: 93 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11700 | 59.8 | 75.75 | 99.5 | 0.588 | 5.11 |
| Victor Wembanyama | SA | C/UTIL | 12000 | 58.9 | 74.0 | 96.25 | 0.663 | 4.91 |
| Luka Doncic | LAL | PG/G/UTIL | 11800 | 55.9 | 70.5 | 93.75 | 0.306 | 4.73 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 55.2 | 70.0 | 93.0 | 0.693 | 5.02 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10000 | 49.5 | 63.25 | 84.0 | 0.155 | 4.95 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9900 | 47.8 | 62.0 | 83.25 | 0.518 | 4.83 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9700 | 44.0 | 57.5 | 77.5 | 0.305 | 4.54 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 9200 | 42.2 | 55.0 | 74.25 | 0.248 | 4.59 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8100 | 42.0 | 54.5 | 74.75 | 0.106 | 5.18 |
| Joel Embiid | PHI | C/UTIL | 7900 | 41.3 | 54.0 | 74.0 | 0.328 | 5.23 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 9300 | 40.9 | 53.25 | 73.0 | 0.126 | 4.40 |
| Bam Adebayo | MIA | C/UTIL | 7600 | 40.7 | 53.5 | 74.5 | 0.351 | 5.36 |
| Domantas Sabonis | SAC | C/UTIL | 8100 | 39.3 | 51.75 | 71.0 | 0.599 | 4.86 |
| Julius Randle | BKN | PF/F/UTIL | 7700 | 39.1 | 51.5 | 71.75 | 0.216 | 5.08 |
| LeBron James | PHI | PF/F/UTIL | 7800 | 38.6 | 51.25 | 72.0 | 0.263 | 4.95 |

## Lineups

```
#1   $49900  mean  264.3  p90  306.5  p98  337.2  own  173%  PG: Tyrese Maxey | SG: Brayden Burries | SF: Malik Monk | PF: Aaron Gordon | C: Joel Embiid | G: Mikel Brown Jr. | F: Morez Johnson | UTIL: Bam Adebayo
#2   $49900  mean  264.2  p90  305.9  p98  336.0  own  169%  PG: Brayden Burries | SG: VJ Edgecombe | SF: Aaron Nesmith | PF: Kel'el Ware | C: Joel Embiid | G: Mikel Brown Jr. | F: Malik Monk | UTIL: Bam Adebayo
#3   $49900  mean  264.0  p90  306.0  p98  337.7  own  168%  PG: Tyrese Maxey | SG: VJ Edgecombe | SF: Malik Monk | PF: Kel'el Ware | C: Bam Adebayo | G: Brayden Burries | F: Santi Aldama | UTIL: Onyeka Okongwu
#4   $49900  mean  263.6  p90  305.6  p98  338.1  own  163%  PG: Tyrese Maxey | SG: Brayden Burries | SF: Malik Monk | PF: Kel'el Ware | C: Joel Embiid | G: Keaton Wagler | F: Morez Johnson | UTIL: Onyeka Okongwu
#5   $50000  mean  263.3  p90  307.3  p98  343.8  own  167%  PG: Brayden Burries | SG: VJ Edgecombe | SF: Cooper Flagg | PF: Morez Johnson | C: Bam Adebayo | G: Mikel Brown Jr. | F: Malik Monk | UTIL: AJ Green
#6   $50000  mean  263.1  p90  306.4  p98  338.0  own  169%  PG: Mikel Brown Jr. | SG: Brayden Burries | SF: Cooper Flagg | PF: Kel'el Ware | C: Bam Adebayo | G: Malik Monk | F: Santi Aldama | UTIL: Isaiah Stewart
#7   $50000  mean  263.0  p90  306.2  p98  339.5  own  153%  PG: Mikel Brown Jr. | SG: Brayden Burries | SF: Malik Monk | PF: Julius Randle | C: Joel Embiid | G: Keaton Wagler | F: Kel'el Ware | UTIL: Isaiah Hartenstein
#8   $50000  mean  260.0  p90  302.0  p98  329.5  own  139%  PG: Tyrese Maxey | SG: Keaton Wagler | SF: Aaron Nesmith | PF: Kel'el Ware | C: Bam Adebayo | G: Mikel Brown Jr. | F: Aaron Gordon | UTIL: Morez Johnson
#9   $49900  mean  259.7  p90  301.5  p98  331.2  own  136%  PG: Davion Mitchell | SG: Keaton Wagler | SF: Grayson Allen | PF: Kel'el Ware | C: Joel Embiid | G: Mikel Brown Jr. | F: Morez Johnson | UTIL: Bam Adebayo
#10  $50000  mean  257.5  p90  299.9  p98  330.3  own  117%  PG: Tyrese Maxey | SG: VJ Edgecombe | SF: Grayson Allen | PF: Aaron Gordon | C: Joel Embiid | G: Dennis Schroder | F: Morez Johnson | UTIL: Onyeka Okongwu
#11  $50000  mean  257.4  p90  302.3  p98  330.9  own  116%  PG: Tyrese Maxey | SG: VJ Edgecombe | SF: Aaron Nesmith | PF: Aaron Gordon | C: Joel Embiid | G: Keaton Wagler | F: Santi Aldama | UTIL: Onyeka Okongwu
#12  $50000  mean  256.3  p90  299.3  p98  333.2  own  107%  PG: Davion Mitchell | SG: VJ Edgecombe | SF: Cooper Flagg | PF: Morez Johnson | C: Onyeka Okongwu | G: Keaton Wagler | F: Santi Aldama | UTIL: Zach Edey
#13  $50000  mean  255.3  p90  298.4  p98  326.4  own  102%  PG: Tyrese Maxey | SG: VJ Edgecombe | SF: Grayson Allen | PF: LeBron James | C: Onyeka Okongwu | G: Keaton Wagler | F: Aaron Gordon | UTIL: Zach Edey
#14  $49900  mean  253.5  p90  296.1  p98  323.9  own   98%  PG: Cooper Flagg | SG: Aaron Nesmith | SF: Grayson Allen | PF: Aaron Gordon | C: Onyeka Okongwu | G: Davion Mitchell | F: Santi Aldama | UTIL: Zach Edey
#15  $50000  mean  253.3  p90  294.3  p98  323.2  own   91%  PG: Darius Garland | SG: Aaron Nesmith | SF: Cooper Flagg | PF: Aaron Gordon | C: Isaiah Hartenstein | G: Dennis Schroder | F: Santi Aldama | UTIL: Zach Edey
#16  $49900  mean  252.6  p90  294.6  p98  324.5  own   92%  PG: Cooper Flagg | SG: AJ Green | SF: Grayson Allen | PF: Julius Randle | C: Isaiah Hartenstein | G: Davion Mitchell | F: Santi Aldama | UTIL: Zach Edey
#17  $50000  mean  251.9  p90  292.4  p98  319.7  own   86%  PG: Darius Garland | SG: Dennis Schroder | SF: Cooper Flagg | PF: Aday Mara | C: Isaiah Hartenstein | G: AJ Green | F: Grayson Allen | UTIL: Zach Edey
#18  $50000  mean  250.9  p90  293.7  p98  330.4  own   75%  PG: Darius Garland | SG: Dennis Schroder | SF: Aaron Nesmith | PF: Julius Randle | C: Ivica Zubac | G: Davion Mitchell | F: Pascal Siakam | UTIL: Zach Edey
#19  $50000  mean  251.3  p90  291.9  p98  319.5  own   74%  PG: Darius Garland | SG: Dennis Schroder | SF: Aaron Nesmith | PF: Julius Randle | C: Naz Reid | G: Davion Mitchell | F: Grayson Allen | UTIL: Isaiah Hartenstein
#20  $50000  mean  249.4  p90  288.9  p98  315.1  own   72%  PG: Darius Garland | SG: Dennis Schroder | SF: Brandon Miller | PF: LeBron James | C: Isaiah Hartenstein | G: AJ Green | F: Julius Randle | UTIL: Tristan da Silva
```

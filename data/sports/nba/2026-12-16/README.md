# NBA 2026-12-16 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-16.csv` (423 rows, 12 games)
- Sources: odds api 12 games / 72 credits (160 players), kalshi (165 players)
- Projected: 301 players (0 full props, 161 partial, 140 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| WAS@BOS | -11.5 | 217.5 |
| LAC@CHA | -3.5 | 211.0 |
| CLE@ORL | -2.5 | 219.5 |
| PHX@DET | -5.0 | 215.0 |
| GSW@IND | -4.5 | 228.5 |
| DAL@BKN | 4.5 | 224.5 |
| SAS@TOR | -3.5 | 217.5 |
| UTA@CHI | 0.0 | 236.75 |
| MIA@MEM | 1.5 | 226.5 |
| NYK@NOP | 6.5 | 224.0 |
| SAC@OKC | -14.0 | 224.75 |
| MIL@HOU | -15.5 | 230.0 |
| LAL@MIN | -3.5 | 224.0 |

- Double-double check vs Kalshi: 132 players, mean |dP| 0.022

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12000 | 60.4 | 75.5 | 98.5 | 0.691 | 5.04 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 56.1 | 70.75 | 92.75 | 0.72 | 5.10 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10000 | 52.9 | 67.75 | 90.0 | 0.449 | 5.29 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10200 | 51.7 | 66.25 | 89.5 | 0.38 | 5.07 |
| Scottie Barnes | TOR | PG/SF/F/G/UTIL | 9800 | 49.5 | 63.75 | 85.5 | 0.321 | 5.05 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9500 | 48.6 | 63.25 | 84.25 | 0.576 | 5.12 |
| Karl-Anthony Towns | NY | C/UTIL | 8700 | 47.9 | 61.5 | 82.75 | 0.752 | 5.51 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10500 | 47.9 | 61.25 | 82.25 | 0.142 | 4.56 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 43.3 | 56.0 | 75.5 | 0.191 | 5.03 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9100 | 43.2 | 56.0 | 75.25 | 0.554 | 4.75 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 9200 | 41.9 | 54.5 | 74.25 | 0.225 | 4.56 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8800 | 41.3 | 53.75 | 73.25 | 0.087 | 4.69 |
| Cedric Coward | MEM | SG/G/UTIL | 7400 | 41.3 | 54.0 | 74.5 | 0.307 | 5.58 |
| Kevin Durant | HOU | SF/F/UTIL | 7700 | 40.6 | 53.0 | 72.75 | 0.137 | 5.28 |
| Julius Randle | BKN | PF/F/UTIL | 7500 | 40.2 | 52.5 | 72.5 | 0.206 | 5.36 |

## Lineups

```
#1   $50000  mean  270.0  p90  315.6  p98  350.9  own  147%  PG: Cam Spencer | SG: Cedric Coward | SF: Kevin Durant | PF: Jayson Tatum | C: Zach Edey | G: Payton Pritchard | F: Zaccharie Risacher | UTIL: Khaman Maluach
#2   $50000  mean  270.4  p90  314.9  p98  349.2  own  140%  PG: Kyrie Irving | SG: Cedric Coward | SF: Tristan da Silva | PF: Julius Randle | C: Daniel Gafford | G: Cam Spencer | F: Derik Queen | UTIL: Payton Pritchard
#3   $49900  mean  270.5  p90  317.6  p98  348.6  own  141%  PG: Keyonte George | SG: Cedric Coward | SF: Norman Powell | PF: Jayson Tatum | C: Jusuf Nurkic | G: Payton Pritchard | F: Jerami Grant | UTIL: Khaman Maluach
#4   $50000  mean  270.7  p90  314.0  p98  348.5  own  145%  PG: Cam Spencer | SG: Cedric Coward | SF: Jayson Tatum | PF: Derik Queen | C: Goga Bitadze | G: Anthony Black | F: Tristan da Silva | UTIL: Payton Pritchard
#5   $50000  mean  271.7  p90  314.9  p98  348.1  own  144%  PG: Cam Spencer | SG: Cedric Coward | SF: Tristan da Silva | PF: Giannis Antetokounmpo | C: Moussa Diabate | G: Payton Pritchard | F: Derik Queen | UTIL: Khaman Maluach
#6   $50000  mean  270.1  p90  315.0  p98  348.0  own  136%  PG: Cam Spencer | SG: Cedric Coward | SF: Kevin Durant | PF: Alperen Sengun | C: Moussa Diabate | G: Payton Pritchard | F: Ousmane Dieng | UTIL: Khaman Maluach
#7   $49800  mean  272.5  p90  317.9  p98  348.0  own  160%  PG: Cam Spencer | SG: Cedric Coward | SF: Jayson Tatum | PF: Julius Randle | C: Derik Queen | G: Payton Pritchard | F: Jerami Grant | UTIL: Khaman Maluach
#8   $49900  mean  269.2  p90  310.2  p98  337.9  own  127%  PG: Coby White | SG: Cam Spencer | SF: Tristan da Silva | PF: Julius Randle | C: Karl-Anthony Towns | G: Jalen Suggs | F: Derik Queen | UTIL: Goga Bitadze
#9   $50000  mean  268.7  p90  309.5  p98  338.2  own  116%  PG: Jalen Suggs | SG: Desmond Bane | SF: Tristan da Silva | PF: Julius Randle | C: Karl-Anthony Towns | G: Norman Powell | F: Aday Mara | UTIL: Khaman Maluach
#10  $50000  mean  268.0  p90  310.8  p98  339.9  own  114%  PG: Jalen Suggs | SG: Coby White | SF: Jayson Tatum | PF: Tristan da Silva | C: Derik Queen | G: Anthony Black | F: Kevin Durant | UTIL: Khaman Maluach
#11  $50000  mean  267.8  p90  309.1  p98  337.3  own  111%  PG: Jalen Suggs | SG: Norman Powell | SF: Kevin Durant | PF: Derik Queen | C: Karl-Anthony Towns | G: Anthony Black | F: Tristan da Silva | UTIL: Moussa Diabate
#12  $50000  mean  266.2  p90  307.6  p98  335.4  own  113%  PG: Coby White | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Julius Randle | C: Karl-Anthony Towns | G: Jalen Suggs | F: Jerami Grant | UTIL: Daniel Gafford
#13  $49900  mean  265.6  p90  306.6  p98  336.1  own  106%  PG: Coby White | SG: Desmond Bane | SF: Jerami Grant | PF: Julius Randle | C: Karl-Anthony Towns | G: Jalen Suggs | F: Aday Mara | UTIL: Goga Bitadze
#14  $50000  mean  265.6  p90  307.5  p98  333.6  own  102%  PG: Jalen Suggs | SG: Anthony Black | SF: Norman Powell | PF: Julius Randle | C: Karl-Anthony Towns | G: Aaron Nesmith | F: Aday Mara | UTIL: Goga Bitadze
#15  $50000  mean  265.3  p90  306.8  p98  339.2  own   99%  PG: Keyonte George | SG: Desmond Bane | SF: Norman Powell | PF: Jerami Grant | C: Karl-Anthony Towns | G: Coby White | F: Aaron Nesmith | UTIL: Jusuf Nurkic
#16  $50000  mean  263.5  p90  305.4  p98  335.7  own   85%  PG: Keyonte George | SG: Coby White | SF: Kevin Durant | PF: Jerami Grant | C: Jusuf Nurkic | G: Kyrie Irving | F: Norman Powell | UTIL: Moussa Diabate
#17  $50000  mean  262.5  p90  306.2  p98  336.9  own   82%  PG: Keyonte George | SG: Norman Powell | SF: Aaron Nesmith | PF: Jayson Tatum | C: Daniel Gafford | G: Brandon Williams | F: Aday Mara | UTIL: Jusuf Nurkic
#18  $50000  mean  261.8  p90  304.0  p98  332.5  own   81%  PG: Coby White | SG: Anthony Black | SF: Jayson Tatum | PF: Aday Mara | C: Moussa Diabate | G: Kevin Porter Jr. | F: Desmond Bane | UTIL: Goga Bitadze
#19  $50000  mean  260.5  p90  303.2  p98  333.3  own   69%  PG: Anthony Black | SG: Desmond Bane | SF: Kevin Durant | PF: Alperen Sengun | C: Moussa Diabate | G: Brandon Williams | F: Aday Mara | UTIL: Goga Bitadze
#20  $50000  mean  260.0  p90  302.1  p98  331.5  own   65%  PG: Keyonte George | SG: Desmond Bane | SF: Ajay Mitchell | PF: Alperen Sengun | C: Jusuf Nurkic | G: Anthony Black | F: Jerami Grant | UTIL: Goga Bitadze
```

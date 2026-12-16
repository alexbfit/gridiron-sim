# NBA 2026-12-16 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-16.csv` (423 rows, 12 games)
- Sources: odds api 12 games / 72 credits (131 players), kalshi (97 players)
- Projected: 305 players (0 full props, 124 partial, 181 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| WAS@BOS | -12.0 | 218.5 |
| LAC@CHA | -3.0 | 213.5 |
| CLE@ORL | -3.5 | 217.5 |
| PHX@DET | -5.0 | 216.0 |
| GSW@IND | -1.5 | 233.0 |
| DAL@BKN | 3.5 | 225.5 |
| SAS@TOR | 1.5 | 218.5 |
| UTA@CHI | -1.5 | 235.5 |
| MIA@MEM | 1.5 | 229.5 |
| NYK@NOP | 6.0 | 223.5 |
| SAC@OKC | -14.25 | 226.75 |
| MIL@HOU | -14.5 | 229.0 |
| LAL@MIN | -2.5 | 225.5 |

- Double-double check vs Kalshi: 45 players, mean |dP| 0.022

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12000 | 61.9 | 77.0 | 99.75 | 0.751 | 5.16 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 56.2 | 71.0 | 93.25 | 0.733 | 5.11 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10000 | 54.4 | 69.75 | 92.25 | 0.473 | 5.44 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10200 | 53.2 | 68.0 | 91.25 | 0.414 | 5.22 |
| Scottie Barnes | TOR | PG/SF/F/G/UTIL | 9800 | 50.2 | 64.5 | 86.25 | 0.328 | 5.13 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10500 | 49.4 | 63.0 | 84.5 | 0.137 | 4.70 |
| Karl-Anthony Towns | NY | C/UTIL | 8700 | 48.5 | 62.0 | 82.25 | 0.749 | 5.58 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 43.5 | 56.5 | 77.0 | 0.207 | 5.06 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9100 | 43.3 | 56.5 | 75.0 | 0.59 | 4.76 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8800 | 42.8 | 55.5 | 75.0 | 0.102 | 4.86 |
| Stephen Curry | GS | PG/G/UTIL | 8300 | 41.9 | 54.25 | 73.5 | 0.051 | 5.05 |
| Cedric Coward | MEM | SG/G/UTIL | 7400 | 41.0 | 53.5 | 74.25 | 0.308 | 5.54 |
| Bam Adebayo | MIA | C/UTIL | 7900 | 40.0 | 52.75 | 72.25 | 0.418 | 5.07 |
| Julius Randle | BKN | PF/F/UTIL | 7500 | 39.9 | 52.0 | 72.0 | 0.207 | 5.32 |
| Devin Booker | PHO | SG/G/UTIL | 8200 | 39.4 | 51.5 | 70.75 | 0.08 | 4.80 |

## Lineups

```
#1   $50000  mean  272.2  p90  316.2  p98  349.8  own  168%  PG: Cam Spencer | SG: Brandon Ingram | SF: Jayson Tatum | PF: Tristan da Silva | C: Moussa Diabate | G: Coby White | F: Jerami Grant | UTIL: Payton Pritchard
#2   $50000  mean  270.8  p90  316.4  p98  349.3  own  171%  PG: Cam Spencer | SG: Cedric Coward | SF: Jayson Tatum | PF: Rui Hachimura | C: Moussa Diabate | G: Payton Pritchard | F: Tristan da Silva | UTIL: Zach Edey
#3   $50000  mean  269.8  p90  313.8  p98  348.9  own  157%  PG: Cam Spencer | SG: Cedric Coward | SF: Jayson Tatum | PF: Tristan da Silva | C: Zach Edey | G: Coby White | F: Jerami Grant | UTIL: Andrew Nembhard
#4   $50000  mean  272.8  p90  314.3  p98  348.6  own  178%  PG: Cam Spencer | SG: Cedric Coward | SF: Tristan da Silva | PF: Derik Queen | C: Karl-Anthony Towns | G: Payton Pritchard | F: Zaccharie Risacher | UTIL: Bam Adebayo
#5   $50000  mean  270.2  p90  314.7  p98  348.3  own  154%  PG: Kyrie Irving | SG: Cedric Coward | SF: Tristan da Silva | PF: Julius Randle | C: Daniel Gafford | G: Cam Spencer | F: Derik Queen | UTIL: Payton Pritchard
#6   $50000  mean  269.6  p90  314.6  p98  348.2  own  173%  PG: Cam Spencer | SG: Cedric Coward | SF: Jayson Tatum | PF: Julius Randle | C: Isaiah Stewart | G: Payton Pritchard | F: Jerami Grant | UTIL: Collin Gillespie
#7   $50000  mean  271.3  p90  315.7  p98  348.2  own  152%  PG: Darius Garland | SG: Coby White | SF: Jayson Tatum | PF: Derik Queen | C: Ivica Zubac | G: Payton Pritchard | F: Jerami Grant | UTIL: Moussa Diabate
#8   $50000  mean  269.6  p90  314.3  p98  348.1  own  167%  PG: Dylan Harper | SG: Cedric Coward | SF: Aaron Nesmith | PF: Jayson Tatum | C: Zach Edey | G: Cam Spencer | F: Jerami Grant | UTIL: Payton Pritchard
#9   $49900  mean  270.2  p90  312.1  p98  340.4  own  150%  PG: Coby White | SG: Cedric Coward | SF: Tristan da Silva | PF: Julius Randle | C: Karl-Anthony Towns | G: Zaccharie Risacher | F: Derik Queen | UTIL: Daniel Gafford
#10  $50000  mean  268.1  p90  310.2  p98  336.1  own  142%  PG: Coby White | SG: Grayson Allen | SF: Jayson Tatum | PF: Derik Queen | C: Karl-Anthony Towns | G: Dejounte Murray | F: Jerami Grant | UTIL: Moussa Diabate
#11  $50000  mean  267.9  p90  309.3  p98  338.4  own  128%  PG: James Harden | SG: Desmond Bane | SF: Tristan da Silva | PF: Derik Queen | C: Karl-Anthony Towns | G: Coby White | F: Zaccharie Risacher | UTIL: Ivica Zubac
#12  $49900  mean  266.9  p90  309.8  p98  340.8  own  127%  PG: Darius Garland | SG: Desmond Bane | SF: Zaccharie Risacher | PF: Julius Randle | C: Karl-Anthony Towns | G: Coby White | F: Jerami Grant | UTIL: Moussa Diabate
#13  $49800  mean  264.5  p90  306.0  p98  334.8  own  117%  PG: Andrew Nembhard | SG: Aaron Nesmith | SF: Desmond Bane | PF: Julius Randle | C: Karl-Anthony Towns | G: Zaccharie Risacher | F: Derik Queen | UTIL: Ivica Zubac
#14  $50000  mean  262.6  p90  304.2  p98  332.1  own  108%  PG: Collin Gillespie | SG: Brandon Ingram | SF: Desmond Bane | PF: Julius Randle | C: Karl-Anthony Towns | G: Grayson Allen | F: Zaccharie Risacher | UTIL: Moussa Diabate
#15  $50000  mean  261.0  p90  305.6  p98  335.8  own   87%  PG: Cooper Flagg | SG: Andrew Nembhard | SF: Aaron Nesmith | PF: Julius Randle | C: Ivica Zubac | G: Grayson Allen | F: Zaccharie Risacher | UTIL: Moussa Diabate
#16  $50000  mean  258.9  p90  298.8  p98  329.1  own   80%  PG: Cooper Flagg | SG: Desmond Bane | SF: Ajay Mitchell | PF: Obi Toppin | C: Ivica Zubac | G: Dejounte Murray | F: Aaron Nesmith | UTIL: Daniel Gafford
#17  $50000  mean  258.1  p90  298.7  p98  327.5  own   75%  PG: Darius Garland | SG: Brandon Ingram | SF: Desmond Bane | PF: Obi Toppin | C: Ivica Zubac | G: Andrew Nembhard | F: Ajay Mitchell | UTIL: Daniel Gafford
#18  $49900  mean  257.2  p90  297.5  p98  324.1  own   77%  PG: Cooper Flagg | SG: Andrew Nembhard | SF: Desmond Bane | PF: Rui Hachimura | C: Ivica Zubac | G: Collin Gillespie | F: Aaron Nesmith | UTIL: Zach Edey
#19  $50000  mean  255.1  p90  297.6  p98  329.9  own   67%  PG: Darius Garland | SG: Grayson Allen | SF: Cooper Flagg | PF: Rui Hachimura | C: Daniel Gafford | G: Dejounte Murray | F: Ajay Mitchell | UTIL: Zach Edey
#20  $50000  mean  255.6  p90  298.7  p98  331.6  own   69%  PG: Darius Garland | SG: Andrew Nembhard | SF: Cooper Flagg | PF: Obi Toppin | C: Daniel Gafford | G: Mikel Brown Jr. | F: Ajay Mitchell | UTIL: Zach Edey
```

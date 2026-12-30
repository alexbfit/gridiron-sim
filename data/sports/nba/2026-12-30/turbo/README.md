# NBA 2026-12-30 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-30.csv` (71 rows, 2 games)
- Sources: odds api 2 games / 12 credits (31 players), kalshi (30 players)
- Projected: 55 players (0 full props, 32 partial, 23 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 3 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
- [value_high] Jamal Shead $4500 projected 32.6 = 7.2x salary (props_partial)
- [vs_last10] Jamal Shead projected 32.6 vs last-10 DK avg 17.1 (props_partial)
## Info
- [book_unmatched] sportsbook line for 'carlton carrington' (WAS@TOR) matched no DK player

## Game lines

| game | home spread | total |
|---|---|---|
| NOP@DET | -10.0 | 216.5 |
| WAS@TOR | -7.5 | 218.5 |
| BOS@CHI | 12.5 | 226.5 |
| NYK@UTA | 5.0 | 224.5 |
| PHI@PHX | -4.0 | 221.5 |
| HOU@GSW | 4.5 | 219.75 |

- Double-double check vs Kalshi: 28 players, mean |dP| 0.02

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10500 | 51.5 | 66.0 | 88.75 | 0.375 | 4.91 |
| RJ Barrett | TOR | SG/SF/F/G/UTIL | 8200 | 42.0 | 54.5 | 75.5 | 0.21 | 5.12 |
| Trae Young | WAS | PG/G/UTIL | 8300 | 39.9 | 52.5 | 72.0 | 0.363 | 4.81 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 7200 | 37.2 | 49.75 | 68.5 | 0.263 | 5.17 |
| AJ Dybantsa | WAS | SF/PF/F/UTIL | 8000 | 36.8 | 48.75 | 68.25 | 0.215 | 4.59 |
| Paul George | BOS | SF/PF/F/UTIL | 7000 | 34.9 | 46.5 | 64.25 | 0.085 | 4.99 |
| Jamal Shead | TOR | PG/SG/G/UTIL | 4500 | 32.6 | 44.25 | 62.0 | 0.332 | 7.25 |
| Josh Giddey | CHI | PG/G/UTIL | 7400 | 32.1 | 43.75 | 62.75 | 0.256 | 4.34 |
| Alexandre Sarr | WAS | C/UTIL | 5800 | 31.4 | 42.5 | 60.0 | 0.214 | 5.41 |
| Jakob Poeltl | TOR | C/UTIL | 5400 | 30.1 | 41.25 | 58.0 | 0.274 | 5.58 |
| Derrick White | BOS | PG/G/UTIL | 6300 | 29.1 | 39.5 | 56.75 | 0.082 | 4.62 |
| Payton Pritchard | BOS | PG/SG/G/UTIL | 5600 | 28.9 | 39.25 | 56.5 | 0.061 | 5.16 |
| Neemias Queta | BOS | C/UTIL | 5500 | 27.9 | 38.25 | 55.25 | 0.22 | 5.07 |
| Norman Powell | CHI | SG/SF/F/G/UTIL | 6600 | 27.7 | 37.5 | 53.0 | 0.009 | 4.19 |
| Matas Buzelis | CHI | PF/F/UTIL | 6200 | 26.4 | 36.5 | 52.5 | 0.068 | 4.26 |

## Lineups

```
#1   $50000  mean  256.9  p90  305.5  p98  377.3  own  314%  PG: Trae Young | SG: Jamal Shead | SF: RJ Barrett | PF: AJ Dybantsa | C: Alexandre Sarr | G: Bub Carrington | F: Collin Murray-Boyles | UTIL: Mitchell Robinson
#2   $49900  mean  260.4  p90  309.1  p98  374.9  own  357%  PG: Trae Young | SG: Payton Pritchard | SF: RJ Barrett | PF: AJ Dybantsa | C: Alexandre Sarr | G: Jamal Shead | F: Jamison Battle | UTIL: Jakob Poeltl
#3   $49800  mean  267.8  p90  315.7  p98  374.3  own  416%  PG: Ja'Kobe Walter | SG: Jamal Shead | SF: Jayson Tatum | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Tre Johnson | F: RJ Barrett | UTIL: Jakob Poeltl
#4   $50000  mean  256.9  p90  305.8  p98  373.1  own  322%  PG: Trae Young | SG: Jamal Shead | SF: AJ Dybantsa | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Derrick White | F: Bilal Coulibaly | UTIL: Jakob Poeltl
#5   $50000  mean  265.3  p90  314.4  p98  373.0  own  373%  PG: Trae Young | SG: Jamal Shead | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Tre Johnson | F: Paul George | UTIL: Neemias Queta
#6   $49500  mean  260.3  p90  309.1  p98  366.8  own  357%  PG: Payton Pritchard | SG: Ja'Kobe Walter | SF: RJ Barrett | PF: AJ Dybantsa | C: Alexandre Sarr | G: Jamal Shead | F: Collin Murray-Boyles | UTIL: Neemias Queta
#7   $49700  mean  258.7  p90  307.8  p98  366.3  own  359%  PG: Trae Young | SG: RJ Barrett | SF: Norman Powell | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Jamal Shead | F: Will Riley | UTIL: Jakob Poeltl
#8   $49900  mean  256.3  p90  301.6  p98  337.3  own  356%  PG: Payton Pritchard | SG: Tre Johnson | SF: Jayson Tatum | PF: Collin Murray-Boyles | C: Neemias Queta | G: Bub Carrington | F: RJ Barrett | UTIL: Jakob Poeltl
#9   $49900  mean  251.4  p90  296.2  p98  330.7  own  309%  PG: Trae Young | SG: Payton Pritchard | SF: Jayson Tatum | PF: Paul George | C: Neemias Queta | G: Tre Johnson | F: Jamison Battle | UTIL: Jakob Poeltl
#10  $50000  mean  248.4  p90  292.5  p98  327.2  own  288%  PG: Payton Pritchard | SG: Ja'Kobe Walter | SF: Jayson Tatum | PF: AJ Dybantsa | C: Neemias Queta | G: Alijah Martin | F: Paul George | UTIL: Jakob Poeltl
#11  $49800  mean  245.7  p90  289.1  p98  321.2  own  261%  PG: Trae Young | SG: Payton Pritchard | SF: Jayson Tatum | PF: AJ Dybantsa | C: Neemias Queta | G: Ja'Kobe Walter | F: Will Riley | UTIL: Tre Johnson
#12  $50000  mean  243.0  p90  287.0  p98  324.3  own  238%  PG: Derrick White | SG: Ja'Kobe Walter | SF: AJ Dybantsa | PF: Jayson Tatum | C: Neemias Queta | G: Bilal Coulibaly | F: Paul George | UTIL: Tre Johnson
#13  $49900  mean  238.6  p90  283.0  p98  336.7  own  232%  PG: Josh Giddey | SG: Payton Pritchard | SF: Jayson Tatum | PF: Paul George | C: Nic Claxton | G: Ja'Kobe Walter | F: Matas Buzelis | UTIL: Tre Johnson
#14  $48300  mean  217.8  p90  260.3  p98  320.2  own  144%  PG: Josh Giddey | SG: Tre Jones | SF: Paul George | PF: Matas Buzelis | C: Nic Claxton | G: Derrick White | F: Norman Powell | UTIL: Ja'Kobe Walter
#15  $47900  mean  208.8  p90  251.7  p98  309.3  own  116%  PG: Josh Giddey | SG: Norman Powell | SF: Caleb Wilson | PF: Paul George | C: Mitchell Robinson | G: Derrick White | F: Matas Buzelis | UTIL: Bilal Coulibaly
#16  $45500  mean  196.2  p90  237.1  p98  283.4  own   94%  PG: Josh Giddey | SG: Norman Powell | SF: Caleb Wilson | PF: Matas Buzelis | C: Nic Claxton | G: Derrick White | F: Jamison Battle | UTIL: Bub Carrington
#17  $45600  mean  193.8  p90  232.8  p98  280.8  own   85%  PG: Josh Giddey | SG: Norman Powell | SF: Caleb Wilson | PF: Matas Buzelis | C: Deandre Ayton | G: Derrick White | F: Allen Graves | UTIL: Tre Jones
#18  $43900  mean  193.2  p90  232.0  p98  270.8  own   97%  PG: Josh Giddey | SG: Norman Powell | SF: Bilal Coulibaly | PF: Matas Buzelis | C: Nic Claxton | G: Derrick White | F: Allen Graves | UTIL: Will Riley
#19  $42800  mean  187.0  p90  225.2  p98  266.0  own   86%  PG: Josh Giddey | SG: Tre Jones | SF: Norman Powell | PF: Matas Buzelis | C: Nic Claxton | G: Bub Carrington | F: Bilal Coulibaly | UTIL: Mitchell Robinson
#20  $36800  mean  159.2  p90  191.9  p98  215.2  own   77%  PG: Tre Jones | SG: Bilal Coulibaly | SF: Allen Graves | PF: Caleb Wilson | C: Nic Claxton | G: Bub Carrington | F: Jamison Battle | UTIL: Mitchell Robinson
```

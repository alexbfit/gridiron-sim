# NBA 2026-12-20 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-20.csv` (106 rows, 3 games)
- Sources: odds api 3 games / 18 credits (37 players), kalshi (32 players)
- Projected: 75 players (0 full props, 37 partial, 38 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| HOU@TOR | -4.5 | 211.5 |
| PHX@MEM | 10.5 | 205.5 |
| UTA@CLE | -8.25 | 237.5 |
| SAC@MIA | -14.5 | 233.5 |
| OKC@ATL | -0.75 | 229.0 |
| SAS@NOP | 10.5 | 225.0 |
| DET@BOS | -9.0 | 214.5 |
| GSW@MIL | 3.5 | 232.5 |
| IND@LAC | 4.5 | 225.25 |

- Double-double check vs Kalshi: 31 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10600 | 51.1 | 65.5 | 88.25 | 0.398 | 4.82 |
| Stephen Curry | GS | PG/G/UTIL | 8500 | 40.5 | 52.5 | 71.75 | 0.073 | 4.76 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 7900 | 40.3 | 53.0 | 74.0 | 0.291 | 5.10 |
| Pascal Siakam | IND | PF/F/UTIL | 7800 | 37.9 | 50.0 | 69.25 | 0.124 | 4.86 |
| Ivica Zubac | IND | C/UTIL | 7000 | 36.2 | 48.25 | 66.75 | 0.556 | 5.18 |
| Tyler Herro | MIL | SG/G/UTIL | 7500 | 36.2 | 47.75 | 66.5 | 0.081 | 4.83 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7400 | 35.5 | 47.79 | 67.25 | 0.281 | 4.80 |
| Darius Garland | LAC | PG/G/UTIL | 7100 | 35.1 | 46.79 | 65.25 | 0.193 | 4.95 |
| Kel'el Ware | MIL | PF/C/F/UTIL | 7200 | 34.5 | 46.0 | 63.25 | 0.441 | 4.79 |
| Brandon Ingram | LAC | SG/SF/F/G/UTIL | 7300 | 34.3 | 45.75 | 64.0 | 0.127 | 4.70 |
| Paul George | BOS | SF/PF/F/UTIL | 7700 | 33.8 | 45.25 | 63.25 | 0.082 | 4.39 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6900 | 33.5 | 44.75 | 63.5 | 0.135 | 4.86 |
| Andrew Nembhard | IND | PG/SG/G/UTIL | 6700 | 32.4 | 43.75 | 62.25 | 0.252 | 4.84 |
| Ryan Rollins | MIL | PG/G/UTIL | 6300 | 30.5 | 41.25 | 59.25 | 0.088 | 4.84 |
| Daniss Jenkins | DET | PG/SG/G/UTIL | 6200 | 29.9 | 40.5 | 58.5 | 0.08 | 4.83 |

## Lineups

```
#1   $50000  mean  249.3  p90  295.0  p98  349.6  own  243%  PG: Stephen Curry | SG: Tyler Herro | SF: Max Strus | PF: Yaxel Lendeborg | C: Kel'el Ware | G: Brandin Podziemski | F: Kobe Sanders | UTIL: Keaton Wagler
#2   $49800  mean  248.8  p90  295.6  p98  348.9  own  250%  PG: Darius Garland | SG: Brandon Ingram | SF: Ausar Thompson | PF: Pascal Siakam | C: Ivica Zubac | G: Keaton Wagler | F: Kyle Kuzma | UTIL: Max Strus
#3   $50000  mean  250.1  p90  297.9  p98  344.2  own  252%  PG: Darius Garland | SG: Brandon Ingram | SF: Max Strus | PF: Yaxel Lendeborg | C: Ivica Zubac | G: Andrew Nembhard | F: Kobe Sanders | UTIL: Ryan Rollins
#4   $49900  mean  251.7  p90  300.0  p98  344.0  own  283%  PG: Stephen Curry | SG: Andrew Nembhard | SF: Max Strus | PF: Yaxel Lendeborg | C: Ivica Zubac | G: Keaton Wagler | F: Pascal Siakam | UTIL: Kobe Sanders
#5   $50000  mean  251.8  p90  299.6  p98  343.3  own  269%  PG: Darius Garland | SG: Andrew Nembhard | SF: Brandon Ingram | PF: Yaxel Lendeborg | C: Ivica Zubac | G: Keaton Wagler | F: Kyle Kuzma | UTIL: Charles Bassey
#6   $50000  mean  249.1  p90  293.7  p98  343.2  own  239%  PG: Darius Garland | SG: Tyler Herro | SF: Max Strus | PF: Pascal Siakam | C: Ivica Zubac | G: Andrew Nembhard | F: Kobe Sanders | UTIL: Daniss Jenkins
#7   $50000  mean  248.3  p90  293.7  p98  342.5  own  239%  PG: Darius Garland | SG: Andrew Nembhard | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Ivica Zubac | G: T.J. McConnell | F: Aaron Nesmith | UTIL: Keaton Wagler
#8   $50000  mean  252.8  p90  300.6  p98  341.9  own  275%  PG: Darius Garland | SG: Brandin Podziemski | SF: Max Strus | PF: Yaxel Lendeborg | C: Ivica Zubac | G: Keaton Wagler | F: Pascal Siakam | UTIL: Charles Bassey
#9   $50000  mean  249.1  p90  294.9  p98  340.4  own  234%  PG: Ryan Rollins | SG: Tyler Herro | SF: Max Strus | PF: Yaxel Lendeborg | C: Kel'el Ware | G: Keaton Wagler | F: Pascal Siakam | UTIL: Charles Bassey
#10  $50000  mean  248.3  p90  291.9  p98  323.2  own  240%  PG: Darius Garland | SG: Tyler Herro | SF: Ausar Thompson | PF: Pascal Siakam | C: Charles Bassey | G: Brandin Podziemski | F: Kyle Kuzma | UTIL: Kobe Sanders
#11  $50000  mean  247.8  p90  288.9  p98  318.1  own  236%  PG: Brandin Podziemski | SG: Daniss Jenkins | SF: Jayson Tatum | PF: Pascal Siakam | C: Charles Bassey | G: Aaron Nesmith | F: Kyle Kuzma | UTIL: Kobe Sanders
#12  $50000  mean  246.4  p90  289.6  p98  328.8  own  212%  PG: Stephen Curry | SG: Brandin Podziemski | SF: Ausar Thompson | PF: Kyle Kuzma | C: Kel'el Ware | G: Andrew Nembhard | F: Kobe Sanders | UTIL: Charles Bassey
#13  $50000  mean  245.1  p90  286.5  p98  315.5  own  195%  PG: Andrew Nembhard | SG: Tyler Herro | SF: Jayson Tatum | PF: Kyle Kuzma | C: Charles Bassey | G: Daniss Jenkins | F: Aaron Nesmith | UTIL: Obi Toppin
#14  $50000  mean  242.8  p90  284.5  p98  320.5  own  188%  PG: Stephen Curry | SG: Tyler Herro | SF: Ausar Thompson | PF: Kyle Kuzma | C: Obi Toppin | G: Ryan Rollins | F: Aaron Nesmith | UTIL: Daniss Jenkins
#15  $50000  mean  240.7  p90  283.5  p98  320.1  own  152%  PG: Brandin Podziemski | SG: Daniss Jenkins | SF: Jayson Tatum | PF: Ausar Thompson | C: John Collins | G: Aaron Nesmith | F: Obi Toppin | UTIL: T.J. McConnell
#16  $49800  mean  240.6  p90  283.8  p98  319.9  own  154%  PG: Brandin Podziemski | SG: Tyler Herro | SF: Ausar Thompson | PF: John Collins | C: Kel'el Ware | G: Ryan Rollins | F: Aaron Nesmith | UTIL: Obi Toppin
#17  $50000  mean  240.1  p90  280.9  p98  311.6  own  151%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Brandon Ingram | PF: Kel'el Ware | C: John Collins | G: Ryan Rollins | F: Aaron Nesmith | UTIL: Obi Toppin
#18  $49900  mean  238.4  p90  279.0  p98  308.7  own  143%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Jayson Tatum | PF: John Collins | C: Kel'el Ware | G: T.J. McConnell | F: Obi Toppin | UTIL: Brandon Williams
#19  $49900  mean  237.6  p90  277.4  p98  307.2  own  130%  PG: Ryan Rollins | SG: Brandon Ingram | SF: Jayson Tatum | PF: Kel'el Ware | C: John Collins | G: T.J. McConnell | F: Obi Toppin | UTIL: Brook Lopez
#20  $50000  mean  234.2  p90  274.6  p98  301.9  own  127%  PG: Ryan Rollins | SG: Brayden Burries | SF: Brandon Ingram | PF: Jayson Tatum | C: John Collins | G: Duncan Robinson | F: Kelly Oubre Jr. | UTIL: T.J. McConnell
```

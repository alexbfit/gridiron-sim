# NBA 2026-12-20 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-20.csv` (211 rows, 6 games)
- Sources: odds api 6 games / 36 credits (78 players), kalshi (72 players)
- Projected: 149 players (0 full props, 78 partial, 71 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [book_unmatched] sportsbook line for 'herb jones' (SA@NO) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| WAS@BKN | -1.0 | 223.5 |
| HOU@TOR | 8.5 | 223.5 |
| PHX@MEM | -5.0 | 220.5 |
| UTA@CLE | -7.5 | 237.5 |
| SAC@MIA | -13.5 | 232.5 |
| OKC@ATL | 1.0 | 229.25 |
| SAS@NOP | 10.5 | 224.5 |
| DET@BOS | -9.0 | 214.5 |
| GSW@MIL | 3.5 | 232.5 |
| IND@LAC | 5.0 | 224.5 |

- Double-double check vs Kalshi: 64 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12200 | 62.1 | 77.5 | 100.75 | 0.749 | 5.09 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11200 | 57.0 | 71.75 | 94.0 | 0.749 | 5.08 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10600 | 51.5 | 66.0 | 89.0 | 0.398 | 4.86 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10100 | 48.8 | 62.25 | 83.75 | 0.154 | 4.83 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8900 | 42.6 | 55.25 | 75.0 | 0.103 | 4.78 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 9100 | 42.2 | 55.0 | 74.5 | 0.234 | 4.64 |
| Stephon Castle | SA | SG/G/UTIL | 8300 | 40.7 | 53.5 | 74.0 | 0.382 | 4.90 |
| Stephen Curry | GS | PG/G/UTIL | 8500 | 40.4 | 52.5 | 71.0 | 0.073 | 4.75 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 7900 | 40.3 | 53.0 | 73.0 | 0.294 | 5.10 |
| Bam Adebayo | MIA | C/UTIL | 8200 | 39.8 | 52.25 | 71.0 | 0.37 | 4.86 |
| James Harden | CLE | PG/G/UTIL | 7800 | 39.3 | 52.0 | 71.75 | 0.25 | 5.04 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 8100 | 37.5 | 50.5 | 70.5 | 0.345 | 4.64 |
| Domantas Sabonis | SAC | C/UTIL | 7600 | 36.7 | 48.75 | 68.0 | 0.516 | 4.83 |
| Evan Mobley | CLE | PF/C/F/UTIL | 7300 | 36.3 | 48.25 | 67.5 | 0.336 | 4.98 |
| Tyler Herro | MIL | SG/G/UTIL | 7500 | 36.3 | 48.0 | 67.0 | 0.084 | 4.84 |

## Lineups

```
#1   $50000  mean  275.4  p90  320.2  p98  354.2  own  210%  PG: Keyonte George | SG: Dylan Harper | SF: Corey Kispert | PF: Precious Achiuwa | C: Victor Wembanyama | G: Kingston Flemings | F: Tobias Harris | UTIL: Isaiah Hartenstein
#2   $50000  mean  269.5  p90  315.2  p98  350.4  own  185%  PG: Dylan Harper | SG: Corey Kispert | SF: De'Andre Hunter | PF: Giannis Antetokounmpo | C: Onyeka Okongwu | G: Kingston Flemings | F: Precious Achiuwa | UTIL: Isaiah Hartenstein
#3   $50000  mean  269.5  p90  314.7  p98  350.3  own  182%  PG: Shai Gilgeous-Alexander | SG: Zach LaVine | SF: Luguentz Dort | PF: Giannis Antetokounmpo | C: Isaiah Hartenstein | G: Corey Kispert | F: Precious Achiuwa | UTIL: Tobias Harris
#4   $50000  mean  268.7  p90  314.0  p98  349.5  own  174%  PG: Dylan Harper | SG: Jalen Green | SF: Luguentz Dort | PF: Kel'el Ware | C: Victor Wembanyama | G: Corey Kispert | F: Tobias Harris | UTIL: Isaiah Hartenstein
#5   $50000  mean  269.3  p90  313.6  p98  349.5  own  190%  PG: Kingston Flemings | SG: Stephon Castle | SF: Corey Kispert | PF: Kyle Kuzma | C: Victor Wembanyama | G: Jared McCain | F: Tobias Harris | UTIL: Isaiah Hartenstein
#6   $49900  mean  271.3  p90  315.0  p98  349.1  own  195%  PG: Keyonte George | SG: Corey Kispert | SF: Lauri Markkanen | PF: Giannis Antetokounmpo | C: Isaiah Hartenstein | G: Kingston Flemings | F: Precious Achiuwa | UTIL: Jusuf Nurkic
#7   $49900  mean  266.8  p90  312.0  p98  349.0  own  166%  PG: James Harden | SG: Brandin Podziemski | SF: Corey Kispert | PF: Yaxel Lendeborg | C: Kel'el Ware | G: Ryan Rollins | F: Precious Achiuwa | UTIL: Isaiah Hartenstein
#8   $50000  mean  268.3  p90  311.2  p98  343.7  own  170%  PG: Kingston Flemings | SG: Dylan Harper | SF: Luguentz Dort | PF: Yaxel Lendeborg | C: Victor Wembanyama | G: Jared McCain | F: Precious Achiuwa | UTIL: Tobias Harris
#9   $50000  mean  267.3  p90  311.7  p98  341.3  own  167%  PG: James Harden | SG: Dylan Harper | SF: De'Andre Hunter | PF: Giannis Antetokounmpo | C: Jusuf Nurkic | G: Kingston Flemings | F: Precious Achiuwa | UTIL: Tobias Harris
#10  $49900  mean  264.7  p90  308.1  p98  340.3  own  160%  PG: Keyonte George | SG: Dylan Harper | SF: Luguentz Dort | PF: Kyle Kuzma | C: Victor Wembanyama | G: Kingston Flemings | F: Tobias Harris | UTIL: Jusuf Nurkic
#11  $49800  mean  258.8  p90  299.0  p98  329.4  own  132%  PG: Keyonte George | SG: Brandin Podziemski | SF: Kenrich Williams | PF: Kyle Kuzma | C: Victor Wembanyama | G: Jared McCain | F: Luguentz Dort | UTIL: Jusuf Nurkic
#12  $50000  mean  258.4  p90  300.9  p98  332.1  own  125%  PG: Keyonte George | SG: Dylan Harper | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Jusuf Nurkic | G: Brandin Podziemski | F: Luguentz Dort | UTIL: Charles Bassey
#13  $49900  mean  257.5  p90  303.8  p98  341.0  own  126%  PG: James Harden | SG: Brandin Podziemski | SF: Luguentz Dort | PF: Yaxel Lendeborg | C: Jusuf Nurkic | G: Keyonte George | F: Kyle Kuzma | UTIL: Ryan Rollins
#14  $50000  mean  257.6  p90  302.1  p98  334.0  own  126%  PG: Keyonte George | SG: Brandin Podziemski | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Jusuf Nurkic | G: Jared McCain | F: Lauri Markkanen | UTIL: Kyle Kuzma
#15  $50000  mean  256.6  p90  296.9  p98  324.3  own  121%  PG: James Harden | SG: Brandin Podziemski | SF: Kenrich Williams | PF: Giannis Antetokounmpo | C: Charles Bassey | G: Jalen Green | F: Kyle Kuzma | UTIL: Jared McCain
#16  $50000  mean  256.4  p90  297.0  p98  326.3  own  120%  PG: Brandin Podziemski | SG: Jared McCain | SF: De'Andre Hunter | PF: Yaxel Lendeborg | C: Victor Wembanyama | G: Sam Merrill | F: Kyle Kuzma | UTIL: Kenrich Williams
#17  $50000  mean  254.5  p90  297.4  p98  326.9  own  104%  PG: Ryan Rollins | SG: Jalen Green | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Evan Mobley | G: Jared McCain | F: Kel'el Ware | UTIL: Kenrich Williams
#18  $50000  mean  252.5  p90  292.8  p98  321.6  own   91%  PG: James Harden | SG: Jalen Green | SF: Ausar Thompson | PF: Kel'el Ware | C: Domantas Sabonis | G: Ryan Rollins | F: Kenrich Williams | UTIL: Charles Bassey
#19  $50000  mean  253.8  p90  295.8  p98  323.0  own  105%  PG: James Harden | SG: Jalen Green | SF: De'Andre Hunter | PF: Giannis Antetokounmpo | C: Evan Mobley | G: Sam Merrill | F: Kenrich Williams | UTIL: Charles Bassey
#20  $49900  mean  252.9  p90  295.2  p98  325.6  own   97%  PG: James Harden | SG: Jalen Green | SF: Ausar Thompson | PF: Lauri Markkanen | C: Evan Mobley | G: Ryan Rollins | F: De'Andre Hunter | UTIL: Charles Bassey
```

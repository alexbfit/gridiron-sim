# NBA 2026-12-28 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-28.csv` (139 rows, 4 games)
- Sources: odds api 4 games / 24 credits (55 players), kalshi (51 players)
- Projected: 98 players (0 full props, 55 partial, 43 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [no_props_out] Bones Hyland ($6300, MIN) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0
- [no_props_out] Jonathan Kuminga ($6100, MIN) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| NOP@TOR | -4.0 | 223.0 |
| CLE@BOS | -10.0 | 222.5 |
| GSW@PHX | -9.5 | 219.5 |
| MIN@DEN | -5.5 | 230.5 |

- Double-double check vs Kalshi: 45 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 10700 | 60.1 | 76.5 | 99.25 | 0.781 | 5.62 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10500 | 52.0 | 66.5 | 88.75 | 0.406 | 4.95 |
| Devin Booker | PHO | SG/G/UTIL | 8800 | 44.7 | 57.5 | 77.75 | 0.093 | 5.08 |
| Jamal Murray | DEN | PG/G/UTIL | 8400 | 44.1 | 57.0 | 77.25 | 0.138 | 5.25 |
| LaMelo Ball | MIN | PG/G/UTIL | 8600 | 43.3 | 56.5 | 78.0 | 0.296 | 5.04 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 7700 | 39.8 | 52.5 | 72.75 | 0.274 | 5.17 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8500 | 39.2 | 51.25 | 70.5 | 0.104 | 4.61 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7800 | 39.2 | 51.5 | 70.75 | 0.223 | 5.02 |
| RJ Barrett | TOR | SG/SF/F/G/UTIL | 8200 | 38.9 | 51.25 | 70.0 | 0.174 | 4.75 |
| Zion Williamson | NO | PF/F/UTIL | 7600 | 37.4 | 49.25 | 68.5 | 0.084 | 4.92 |
| James Harden | CLE | PG/G/UTIL | 7500 | 35.8 | 47.75 | 66.5 | 0.201 | 4.77 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6500 | 35.3 | 47.0 | 65.25 | 0.145 | 5.43 |
| Jaden McDaniels | MIN | SF/PF/F/UTIL | 7900 | 35.1 | 46.75 | 65.5 | 0.133 | 4.44 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 7000 | 34.6 | 46.5 | 65.0 | 0.215 | 4.94 |
| Paul George | BOS | SF/PF/F/UTIL | 7200 | 34.3 | 45.75 | 63.75 | 0.074 | 4.76 |

## Lineups

```
#1   $50000  mean  263.3  p90  308.6  p98  357.6  own  248%  PG: Brandin Podziemski | SG: Ja'Kobe Walter | SF: Gui Santos | PF: Yaxel Lendeborg | C: Nikola Jokic | G: Jordan Goodwin | F: Miles Bridges | UTIL: Charles Bassey
#2   $50000  mean  260.2  p90  306.5  p98  354.8  own  224%  PG: LaMelo Ball | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Collin Murray-Boyles | G: Brandon Williams | F: Miles Bridges | UTIL: Charles Bassey
#3   $50000  mean  260.2  p90  305.6  p98  352.9  own  217%  PG: Dejounte Murray | SG: Payton Pritchard | SF: Jordan Goodwin | PF: Yaxel Lendeborg | C: Nikola Jokic | G: Collin Gillespie | F: Miles Bridges | UTIL: Charles Bassey
#4   $50000  mean  260.5  p90  304.7  p98  351.9  own  244%  PG: Brandin Podziemski | SG: Devin Booker | SF: Gui Santos | PF: Miles Bridges | C: Nikola Jokic | G: Will Richard | F: Peyton Watson | UTIL: Charles Bassey
#5   $49800  mean  264.2  p90  308.9  p98  351.0  own  254%  PG: Brandin Podziemski | SG: Payton Pritchard | SF: Sam Merrill | PF: Yaxel Lendeborg | C: Nikola Jokic | G: Brandon Williams | F: Miles Bridges | UTIL: Charles Bassey
#6   $49900  mean  264.5  p90  309.3  p98  350.8  own  256%  PG: Immanuel Quickley | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Nikola Jokic | G: Brandon Williams | F: Will Richard | UTIL: Charles Bassey
#7   $49800  mean  265.6  p90  311.6  p98  350.6  own  273%  PG: Jamal Murray | SG: Brandin Podziemski | SF: Gui Santos | PF: Miles Bridges | C: Nikola Jokic | G: Brandon Williams | F: Donte DiVincenzo | UTIL: Charles Bassey
#8   $50000  mean  260.8  p90  306.7  p98  345.5  own  211%  PG: Collin Gillespie | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Nikola Jokic | G: Brandon Williams | F: Collin Murray-Boyles | UTIL: Khaman Maluach
#9   $50000  mean  256.4  p90  297.8  p98  330.5  own  201%  PG: Jamal Murray | SG: Devin Booker | SF: Gui Santos | PF: Collin Murray-Boyles | C: Neemias Queta | G: Payton Pritchard | F: Miles Bridges | UTIL: Brandon Williams
#10  $49900  mean  254.0  p90  297.2  p98  327.2  own  192%  PG: LaMelo Ball | SG: Payton Pritchard | SF: Will Richard | PF: Yaxel Lendeborg | C: Neemias Queta | G: Jamal Murray | F: Collin Murray-Boyles | UTIL: Brandon Williams
#11  $49900  mean  251.4  p90  294.8  p98  324.6  own  171%  PG: Jamal Murray | SG: Payton Pritchard | SF: Donte DiVincenzo | PF: Zion Williamson | C: Neemias Queta | G: Immanuel Quickley | F: Rui Hachimura | UTIL: Derrick White
#12  $50000  mean  251.6  p90  294.2  p98  320.9  own  175%  PG: Jamal Murray | SG: Devin Booker | SF: Donte DiVincenzo | PF: Collin Murray-Boyles | C: Neemias Queta | G: Derrick White | F: Rui Hachimura | UTIL: Collin Gillespie
#13  $50000  mean  250.9  p90  295.8  p98  331.9  own  171%  PG: Jamal Murray | SG: Payton Pritchard | SF: Jayson Tatum | PF: Rui Hachimura | C: Neemias Queta | G: Derrick White | F: Sam Merrill | UTIL: Collin Gillespie
#14  $49900  mean  250.4  p90  292.5  p98  323.1  own  160%  PG: Jamal Murray | SG: Payton Pritchard | SF: Will Richard | PF: Zion Williamson | C: Rudy Gobert | G: Derrick White | F: Collin Murray-Boyles | UTIL: Neemias Queta
#15  $50000  mean  249.2  p90  291.7  p98  320.8  own  140%  PG: LaMelo Ball | SG: Devin Booker | SF: Jordan Goodwin | PF: Collin Murray-Boyles | C: Neemias Queta | G: Derrick White | F: Rui Hachimura | UTIL: Khaman Maluach
#16  $50000  mean  246.7  p90  287.5  p98  315.8  own  128%  PG: Immanuel Quickley | SG: Devin Booker | SF: Will Richard | PF: Zion Williamson | C: Rudy Gobert | G: Derrick White | F: Rui Hachimura | UTIL: Khaman Maluach
#17  $49800  mean  246.7  p90  288.5  p98  318.5  own  135%  PG: LaMelo Ball | SG: Devin Booker | SF: Donte DiVincenzo | PF: Zion Williamson | C: Khaman Maluach | G: Derrick White | F: Rui Hachimura | UTIL: Collin Gillespie
#18  $50000  mean  246.6  p90  287.7  p98  321.2  own  131%  PG: LaMelo Ball | SG: Devin Booker | SF: Sam Merrill | PF: Rui Hachimura | C: Rudy Gobert | G: Immanuel Quickley | F: Donte DiVincenzo | UTIL: Collin Gillespie
#19  $50000  mean  245.3  p90  286.0  p98  314.7  own  113%  PG: LaMelo Ball | SG: Collin Gillespie | SF: Paul George | PF: Zion Williamson | C: Khaman Maluach | G: Immanuel Quickley | F: Donte DiVincenzo | UTIL: Dejounte Murray
#20  $49900  mean  244.5  p90  285.9  p98  314.3  own  115%  PG: LaMelo Ball | SG: Ja'Kobe Walter | SF: Donte DiVincenzo | PF: Jayson Tatum | C: Rudy Gobert | G: Immanuel Quickley | F: Will Richard | UTIL: Khaman Maluach
```

# NBA 2027-01-01 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2027-01-01.csv` (174 rows, 5 games)
- Sources: odds api 5 games / 30 credits (62 players), kalshi (57 players)
- Projected: 122 players (0 full props, 64 partial, 58 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [vs_last10] Naji Marshall projected 30.5 vs last-10 DK avg 17.1 (props_partial)
## Info
- [no_props_out] Cooper Flagg ($12000, DAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0
- [no_props_out] Daniel Gafford ($6500, DAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| SAS@WAS | 12.0 | 217.0 |
| ORL@DET | -6.5 | 212.5 |
| LAC@TOR | -9.5 | 218.25 |
| PHI@MIL | 12.0 | 229.5 |
| DAL@HOU | -13.5 | 219.5 |
| BOS@UTA | 7.75 | 224.25 |

- Double-double check vs Kalshi: 48 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Alperen Sengun | HOU | PF/C/F/UTIL | 10200 | 48.3 | 62.5 | 84.5 | 0.52 | 4.73 |
| Paul George | BOS | SF/PF/F/UTIL | 7300 | 42.2 | 54.75 | 75.5 | 0.141 | 5.78 |
| Joel Embiid | PHI | C/UTIL | 8300 | 41.2 | 54.0 | 73.75 | 0.365 | 4.96 |
| RJ Barrett | TOR | SG/SF/F/G/UTIL | 8500 | 40.4 | 52.75 | 73.25 | 0.171 | 4.75 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8700 | 39.0 | 51.0 | 70.25 | 0.087 | 4.48 |
| LeBron James | PHI | SF/PF/F/UTIL | 7700 | 38.5 | 51.25 | 71.0 | 0.284 | 5.01 |
| Keyonte George | UTA | PG/G/UTIL | 7800 | 38.0 | 50.25 | 69.5 | 0.272 | 4.88 |
| Kel'el Ware | MIL | C/UTIL | 7300 | 37.6 | 49.75 | 68.0 | 0.538 | 5.15 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 7400 | 36.5 | 48.5 | 67.5 | 0.248 | 4.93 |
| Tyler Herro | MIL | SG/G/UTIL | 7100 | 36.2 | 47.5 | 66.75 | 0.089 | 5.10 |
| Jaylen Brown | PHI | SG/SF/F/G/UTIL | 8100 | 36.1 | 47.75 | 66.25 | 0.127 | 4.46 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7900 | 36.0 | 48.0 | 66.25 | 0.225 | 4.56 |
| Derrick White | BOS | PG/G/UTIL | 6000 | 35.4 | 47.0 | 66.5 | 0.159 | 5.90 |
| Payton Pritchard | BOS | PG/SG/G/UTIL | 5800 | 35.2 | 46.75 | 65.75 | 0.123 | 6.07 |
| Kevin Durant | HOU | SF/F/UTIL | 8200 | 34.8 | 46.25 | 64.25 | 0.068 | 4.24 |

## Lineups

```
#1   $49700  mean  283.2  p90  331.2  p98  373.5  own  336%  PG: Keyonte George | SG: Payton Pritchard | SF: Paul George | PF: Santi Aldama | C: Joel Embiid | G: Derrick White | F: Naji Marshall | UTIL: Neemias Queta
#2   $49800  mean  282.3  p90  329.6  p98  365.2  own  327%  PG: Derrick White | SG: Brayden Burries | SF: LeBron James | PF: Paul George | C: Kel'el Ware | G: Payton Pritchard | F: Santi Aldama | UTIL: Naji Marshall
#3   $50000  mean  281.8  p90  327.3  p98  362.2  own  309%  PG: Derrick White | SG: RJ Barrett | SF: Paul George | PF: Morez Johnson | C: Kel'el Ware | G: Payton Pritchard | F: Naji Marshall | UTIL: Neemias Queta
#4   $49900  mean  280.4  p90  326.7  p98  361.5  own  304%  PG: Brayden Burries | SG: Tyler Herro | SF: Paul George | PF: Collin Murray-Boyles | C: Neemias Queta | G: Derrick White | F: Naji Marshall | UTIL: Payton Pritchard
#5   $49700  mean  279.6  p90  325.6  p98  363.8  own  315%  PG: Derrick White | SG: Tyler Herro | SF: Paul George | PF: Santi Aldama | C: Alperen Sengun | G: Payton Pritchard | F: Naji Marshall | UTIL: Mitchell Robinson
#6   $50000  mean  278.9  p90  325.5  p98  359.6  own  287%  PG: Keyonte George | SG: Tyler Herro | SF: Paul George | PF: Morez Johnson | C: Kel'el Ware | G: Derrick White | F: Santi Aldama | UTIL: Naji Marshall
#7   $50000  mean  278.8  p90  326.7  p98  364.3  own  295%  PG: Derrick White | SG: Payton Pritchard | SF: Paul George | PF: Alperen Sengun | C: Neemias Queta | G: Keaton Wagler | F: Morez Johnson | UTIL: Santi Aldama
#8   $50000  mean  273.2  p90  319.1  p98  352.8  own  249%  PG: Payton Pritchard | SG: Tyler Herro | SF: Lauri Markkanen | PF: Santi Aldama | C: Alperen Sengun | G: Keaton Wagler | F: Naji Marshall | UTIL: Neemias Queta
#9   $50000  mean  265.2  p90  309.6  p98  339.5  own  182%  PG: Keyonte George | SG: Brayden Burries | SF: LeBron James | PF: Morez Johnson | C: Kel'el Ware | G: Keaton Wagler | F: Santi Aldama | UTIL: Neemias Queta
#10  $50000  mean  261.7  p90  307.5  p98  346.4  own  153%  PG: Brayden Burries | SG: Tyler Herro | SF: LeBron James | PF: Lauri Markkanen | C: Kel'el Ware | G: Max Christie | F: Morez Johnson | UTIL: Neemias Queta
#11  $50000  mean  256.8  p90  300.2  p98  332.4  own  127%  PG: Keyonte George | SG: Brayden Burries | SF: LeBron James | PF: Collin Murray-Boyles | C: Kel'el Ware | G: Cam Thomas | F: Morez Johnson | UTIL: Mitchell Robinson
#12  $50000  mean  257.1  p90  302.2  p98  341.2  own  134%  PG: Brayden Burries | SG: Tyler Herro | SF: LeBron James | PF: Collin Murray-Boyles | C: Joel Embiid | G: Cam Thomas | F: Morez Johnson | UTIL: Max Christie
#13  $49900  mean  254.8  p90  300.3  p98  338.8  own  128%  PG: Brayden Burries | SG: Keaton Wagler | SF: Lauri Markkanen | PF: LeBron James | C: Joel Embiid | G: Cam Thomas | F: Max Christie | UTIL: Kel'el Ware
#14  $50000  mean  253.2  p90  296.3  p98  328.2  own  117%  PG: Keyonte George | SG: Cam Thomas | SF: LeBron James | PF: Collin Murray-Boyles | C: Joel Embiid | G: Max Christie | F: Lauri Markkanen | UTIL: Mitchell Robinson
#15  $49900  mean  251.8  p90  292.8  p98  321.5  own  112%  PG: Cam Thomas | SG: Tyler Herro | SF: Zaccharie Risacher | PF: Alperen Sengun | C: Joel Embiid | G: Max Christie | F: Collin Murray-Boyles | UTIL: Mitchell Robinson
#16  $50000  mean  251.3  p90  292.8  p98  320.2  own  111%  PG: Keyonte George | SG: Keaton Wagler | SF: Lauri Markkanen | PF: Alperen Sengun | C: Joel Embiid | G: Max Christie | F: Sam Hauser | UTIL: Mitchell Robinson
#17  $50000  mean  249.8  p90  291.8  p98  321.5  own  107%  PG: Keyonte George | SG: RJ Barrett | SF: Zaccharie Risacher | PF: Collin Murray-Boyles | C: Joel Embiid | G: Keaton Wagler | F: Sam Hauser | UTIL: Mitchell Robinson
#18  $49900  mean  249.4  p90  292.1  p98  323.5  own  103%  PG: Keaton Wagler | SG: RJ Barrett | SF: Lauri Markkanen | PF: Collin Murray-Boyles | C: Alperen Sengun | G: Cam Thomas | F: Sam Hauser | UTIL: Mitchell Robinson
#19  $49900  mean  245.6  p90  287.1  p98  314.1  own   91%  PG: Cam Thomas | SG: RJ Barrett | SF: Lauri Markkanen | PF: Alperen Sengun | C: Jakob Poeltl | G: Zaccharie Risacher | F: Max Christie | UTIL: Jalen Duren
#20  $50000  mean  238.4  p90  278.4  p98  308.0  own   76%  PG: Tyrese Maxey | SG: Daniss Jenkins | SF: RJ Barrett | PF: Sam Hauser | C: Jakob Poeltl | G: Immanuel Quickley | F: Zaccharie Risacher | UTIL: Kevin Porter Jr.
```

# NBA 2026-12-30 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-30.csv` (176 rows, 5 games)
- Sources: odds api 5 games / 30 credits (71 players), kalshi (66 players)
- Projected: 134 players (0 full props, 72 partial, 62 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
## Info
- [book_unmatched] sportsbook line for 'carlton carrington' (WAS@TOR) matched no DK player

## Game lines

| game | home spread | total |
|---|---|---|
| NOP@DET | -9.5 | 218.0 |
| WAS@TOR | -8.5 | 218.0 |
| BOS@CHI | 12.5 | 226.5 |
| NYK@UTA | 5.0 | 225.5 |
| PHI@PHX | -3.5 | 222.0 |
| HOU@GSW | 8.5 | 222.0 |

- Double-double check vs Kalshi: 55 players, mean |dP| 0.018

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10500 | 51.5 | 66.0 | 88.75 | 0.376 | 4.90 |
| Karl-Anthony Towns | NY | C/UTIL | 9700 | 47.6 | 61.0 | 81.0 | 0.757 | 4.90 |
| Devin Booker | PHO | SG/G/UTIL | 9000 | 44.1 | 56.75 | 76.5 | 0.098 | 4.90 |
| Jalen Brunson | NY | PG/G/UTIL | 8700 | 44.0 | 57.0 | 77.5 | 0.19 | 5.06 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8400 | 43.2 | 56.0 | 75.75 | 0.125 | 5.15 |
| Joel Embiid | PHI | C/UTIL | 8100 | 42.5 | 55.75 | 75.5 | 0.361 | 5.25 |
| LeBron James | PHI | SF/PF/F/UTIL | 7700 | 40.3 | 53.25 | 74.0 | 0.311 | 5.23 |
| RJ Barrett | TOR | SG/SF/F/G/UTIL | 8200 | 40.0 | 52.5 | 71.75 | 0.187 | 4.88 |
| Keyonte George | UTA | PG/G/UTIL | 7500 | 40.0 | 52.75 | 72.5 | 0.378 | 5.33 |
| Trae Young | WAS | PG/G/UTIL | 8300 | 39.9 | 52.5 | 71.5 | 0.371 | 4.81 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7800 | 38.3 | 50.75 | 70.0 | 0.247 | 4.91 |
| Zion Williamson | NO | PF/F/UTIL | 7100 | 38.1 | 49.75 | 69.25 | 0.114 | 5.36 |
| AJ Dybantsa | WAS | SF/PF/F/UTIL | 8000 | 37.4 | 49.5 | 68.25 | 0.21 | 4.67 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7400 | 36.6 | 49.0 | 69.5 | 0.283 | 4.94 |
| Jaylen Brown | PHI | SG/SF/F/G/UTIL | 7600 | 35.8 | 47.25 | 65.75 | 0.113 | 4.71 |

## Lineups

```
#1   $50000  mean  267.9  p90  309.8  p98  344.8  own  217%  PG: Jalen Brunson | SG: Cam Thomas | SF: LeBron James | PF: Zion Williamson | C: Alexandre Sarr | G: Keyonte George | F: Duncan Robinson | UTIL: Paul Reed
#2   $49900  mean  267.5  p90  309.7  p98  339.6  own  205%  PG: Tyrese Maxey | SG: Tre Johnson | SF: LeBron James | PF: Zion Williamson | C: Alexandre Sarr | G: Keyonte George | F: Duncan Robinson | UTIL: Jakob Poeltl
#3   $49900  mean  266.5  p90  310.5  p98  342.3  own  201%  PG: Keyonte George | SG: Duncan Robinson | SF: LeBron James | PF: Zion Williamson | C: Jakob Poeltl | G: Dejounte Murray | F: Lauri Markkanen | UTIL: Paul Reed
#4   $49800  mean  266.4  p90  309.2  p98  340.5  own  208%  PG: Keyonte George | SG: Cam Thomas | SF: LeBron James | PF: Zion Williamson | C: Joel Embiid | G: Tre Johnson | F: Lauri Markkanen | UTIL: Jakob Poeltl
#5   $50000  mean  266.2  p90  308.7  p98  340.6  own  194%  PG: Tyrese Maxey | SG: Jamal Shead | SF: LeBron James | PF: Zion Williamson | C: Alexandre Sarr | G: Duncan Robinson | F: Lauri Markkanen | UTIL: Paul Reed
#6   $50000  mean  266.1  p90  309.9  p98  341.4  own  198%  PG: Keyonte George | SG: Duncan Robinson | SF: Lauri Markkanen | PF: Collin Murray-Boyles | C: Joel Embiid | G: Cam Thomas | F: Zion Williamson | UTIL: Paul Reed
#7   $50000  mean  266.1  p90  310.4  p98  341.2  own  194%  PG: Keyonte George | SG: Isaiah Joe | SF: Duncan Robinson | PF: LeBron James | C: Joel Embiid | G: Jamal Shead | F: Zion Williamson | UTIL: Paul Reed
#8   $50000  mean  265.1  p90  308.5  p98  338.1  own  193%  PG: Tyrese Maxey | SG: Payton Pritchard | SF: Lauri Markkanen | PF: LeBron James | C: Alexandre Sarr | G: Keyonte George | F: Duncan Robinson | UTIL: Cam Thomas
#9   $50000  mean  261.1  p90  303.2  p98  334.4  own  158%  PG: Tyrese Maxey | SG: Jamal Shead | SF: Lauri Markkanen | PF: Collin Murray-Boyles | C: Joel Embiid | G: Cam Thomas | F: Isaiah Joe | UTIL: Alexandre Sarr
#10  $50000  mean  261.5  p90  304.2  p98  337.8  own  177%  PG: Jalen Brunson | SG: Cam Thomas | SF: Lauri Markkanen | PF: OG Anunoby | C: Alexandre Sarr | G: Tyrese Maxey | F: Isaiah Joe | UTIL: Paul Reed
#11  $50000  mean  259.6  p90  300.3  p98  328.3  own  166%  PG: Jalen Brunson | SG: Cam Thomas | SF: Josh Hart | PF: Collin Murray-Boyles | C: Jakob Poeltl | G: Tyrese Maxey | F: Isaiah Joe | UTIL: Paul Reed
#12  $50000  mean  258.5  p90  304.8  p98  351.7  own  142%  PG: Tyrese Maxey | SG: Jamal Shead | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Tre Johnson | F: Paul George | UTIL: Jakob Poeltl
#13  $49900  mean  258.2  p90  298.4  p98  327.9  own  142%  PG: Jalen Brunson | SG: Jamal Shead | SF: Paul George | PF: Collin Murray-Boyles | C: Joel Embiid | G: Tre Johnson | F: Isaiah Joe | UTIL: Jakob Poeltl
#14  $50000  mean  256.9  p90  301.9  p98  337.9  own  130%  PG: Dejounte Murray | SG: Jamal Shead | SF: RJ Barrett | PF: Ausar Thompson | C: Joel Embiid | G: Tre Johnson | F: Collin Murray-Boyles | UTIL: Jakob Poeltl
#15  $50000  mean  255.3  p90  298.1  p98  326.0  own  121%  PG: Dejounte Murray | SG: Payton Pritchard | SF: Ausar Thompson | PF: Collin Murray-Boyles | C: Joel Embiid | G: Tre Johnson | F: Paul George | UTIL: Neemias Queta
#16  $49800  mean  253.6  p90  294.9  p98  324.7  own  130%  PG: Jalen Brunson | SG: Payton Pritchard | SF: Jayson Tatum | PF: OG Anunoby | C: Neemias Queta | G: Jamal Shead | F: Isaiah Joe | UTIL: Tre Johnson
#17  $50000  mean  252.5  p90  293.6  p98  321.0  own  113%  PG: Jalen Brunson | SG: Daniss Jenkins | SF: Paul George | PF: OG Anunoby | C: Neemias Queta | G: Dejounte Murray | F: Isaiah Joe | UTIL: Payton Pritchard
#18  $50000  mean  251.5  p90  291.6  p98  316.3  own  106%  PG: Jalen Brunson | SG: Payton Pritchard | SF: RJ Barrett | PF: Paul George | C: Neemias Queta | G: Dejounte Murray | F: Jaren Jackson Jr. | UTIL: Kevin Huerter
#19  $50000  mean  251.2  p90  293.5  p98  327.3  own  105%  PG: Dejounte Murray | SG: Payton Pritchard | SF: Jayson Tatum | PF: Ausar Thompson | C: Neemias Queta | G: Kevin Huerter | F: Paul George | UTIL: Deandre Ayton
#20  $50000  mean  250.3  p90  291.7  p98  322.5  own   99%  PG: Dejounte Murray | SG: Payton Pritchard | SF: Paul George | PF: OG Anunoby | C: Karl-Anthony Towns | G: Kevin Huerter | F: Josh Hart | UTIL: Neemias Queta
```

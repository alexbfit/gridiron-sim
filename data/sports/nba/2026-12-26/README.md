# NBA 2026-12-26 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-26.csv` (142 rows, 4 games)
- Sources: odds api 4 games / 24 credits (53 players), kalshi (50 players)
- Projected: 98 players (0 full props, 54 partial, 44 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| POR@WAS | -7.5 | 230.75 |
| CHA@ATL | -5.5 | 211.5 |
| IND@UTA | 3.0 | 232.5 |
| NOP@BKN | -2.0 | 223.5 |
| TOR@ORL | -3.5 | 215.5 |
| DET@CHI | 4.5 | 225.5 |
| PHX@DAL | -2.5 | 220.5 |
| MEM@LAC | 9.0 | 221.5 |

- Double-double check vs Kalshi: 44 players, mean |dP| 0.017

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11500 | 57.5 | 73.0 | 96.25 | 0.492 | 5.00 |
| Devin Booker | PHO | SG/G/UTIL | 8500 | 44.6 | 57.25 | 77.25 | 0.089 | 5.24 |
| Julius Randle | BKN | PF/F/UTIL | 7800 | 40.7 | 53.5 | 73.75 | 0.24 | 5.22 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7100 | 37.1 | 49.75 | 69.75 | 0.32 | 5.23 |
| Zion Williamson | NO | PF/F/UTIL | 7400 | 36.5 | 48.0 | 66.5 | 0.111 | 4.93 |
| Jalen Suggs | ORL | PG/G/UTIL | 7500 | 36.5 | 48.5 | 67.5 | 0.174 | 4.86 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7600 | 35.8 | 47.5 | 66.25 | 0.155 | 4.70 |
| Michael Porter Jr. | NO | SF/F/UTIL | 7000 | 35.2 | 46.75 | 65.75 | 0.186 | 5.03 |
| Josh Giddey | CHI | PG/G/UTIL | 7700 | 35.0 | 47.25 | 66.75 | 0.328 | 4.54 |
| RJ Barrett | TOR | SG/SF/F/G/UTIL | 8100 | 34.5 | 45.75 | 64.75 | 0.122 | 4.26 |
| Desmond Bane | ORL | SG/SF/F/G/UTIL | 7200 | 32.2 | 43.0 | 59.75 | 0.03 | 4.47 |
| Jeremiah Fears | NO | PG/G/UTIL | 6900 | 31.9 | 43.0 | 61.25 | 0.133 | 4.62 |
| Mikel Brown Jr. | BKN | PG/G/UTIL | 5600 | 31.5 | 42.25 | 60.25 | 0.063 | 5.62 |
| Day'Ron Sharpe | BKN | C/UTIL | 6200 | 31.0 | 42.5 | 60.25 | 0.23 | 5.00 |
| Trey Murphy III | BKN | SG/SF/F/G/UTIL | 6300 | 30.9 | 41.75 | 59.75 | 0.069 | 4.90 |

## Lineups

```
#1   $50000  mean  268.4  p90  315.5  p98  362.6  own  287%  PG: Mikel Brown Jr. | SG: Devin Booker | SF: Cooper Flagg | PF: Wendell Carter Jr. | C: John Collins | G: Dejounte Murray | F: Morez Johnson | UTIL: Khaman Maluach
#2   $49900  mean  266.0  p90  312.0  p98  359.8  own  287%  PG: Dejounte Murray | SG: Devin Booker | SF: Cooper Flagg | PF: Julius Randle | C: John Collins | G: Jordan Goodwin | F: Morez Johnson | UTIL: Jaylin Sellers
#3   $50000  mean  262.7  p90  308.4  p98  358.3  own  268%  PG: Mikel Brown Jr. | SG: Devin Booker | SF: Cooper Flagg | PF: Tristan da Silva | C: Morez Johnson | G: Dejounte Murray | F: Zaccharie Risacher | UTIL: Paul Reed
#4   $49800  mean  264.5  p90  311.0  p98  357.6  own  293%  PG: Mikel Brown Jr. | SG: Devin Booker | SF: Cooper Flagg | PF: Ausar Thompson | C: Morez Johnson | G: Dejounte Murray | F: Santi Aldama | UTIL: Jaylin Sellers
#5   $50000  mean  263.6  p90  310.9  p98  357.1  own  264%  PG: Dejounte Murray | SG: Devin Booker | SF: Cooper Flagg | PF: Ausar Thompson | C: Paul Reed | G: Kevin Porter Jr. | F: Morez Johnson | UTIL: Khaman Maluach
#6   $50000  mean  265.2  p90  315.6  p98  356.1  own  297%  PG: Mikel Brown Jr. | SG: Devin Booker | SF: Michael Porter Jr. | PF: Julius Randle | C: Morez Johnson | G: Dejounte Murray | F: Zion Williamson | UTIL: Jordan Goodwin
#7   $50000  mean  262.1  p90  308.5  p98  354.6  own  266%  PG: Mikel Brown Jr. | SG: Trey Murphy III | SF: Ausar Thompson | PF: Julius Randle | C: Day'Ron Sharpe | G: Dejounte Murray | F: Zion Williamson | UTIL: Paul Reed
#8   $49900  mean  262.3  p90  308.7  p98  347.7  own  257%  PG: Jeremiah Fears | SG: Devin Booker | SF: Michael Porter Jr. | PF: Julius Randle | C: John Collins | G: Mikel Brown Jr. | F: Morez Johnson | UTIL: Khaman Maluach
#9   $49800  mean  261.8  p90  305.5  p98  336.8  own  245%  PG: Mikel Brown Jr. | SG: Duncan Robinson | SF: Cooper Flagg | PF: Julius Randle | C: John Collins | G: Jaylin Sellers | F: Ausar Thompson | UTIL: Paul Reed
#10  $50000  mean  258.2  p90  305.4  p98  339.8  own  211%  PG: Daniss Jenkins | SG: Trey Murphy III | SF: Ausar Thompson | PF: Julius Randle | C: John Collins | G: Jalen Green | F: Michael Porter Jr. | UTIL: Paul Reed
#11  $50000  mean  257.7  p90  299.9  p98  329.7  own  198%  PG: Cooper Flagg | SG: Kevin Porter Jr. | SF: Ausar Thompson | PF: Julius Randle | C: Wendell Carter Jr. | G: Jordan Goodwin | F: John Collins | UTIL: Paul Reed
#12  $50000  mean  255.4  p90  300.8  p98  337.4  own  183%  PG: Jalen Suggs | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Zion Williamson | C: Day'Ron Sharpe | G: Jalen Green | F: John Collins | UTIL: Paul Reed
#13  $50000  mean  249.0  p90  293.5  p98  333.5  own  131%  PG: Jalen Suggs | SG: Trey Murphy III | SF: Michael Porter Jr. | PF: Zion Williamson | C: Day'Ron Sharpe | G: Jalen Green | F: Wendell Carter Jr. | UTIL: Khaman Maluach
#14  $50000  mean  247.8  p90  291.3  p98  322.8  own  127%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: Michael Porter Jr. | PF: Zion Williamson | C: Day'Ron Sharpe | G: Jalen Green | F: Isaiah Joe | UTIL: Khaman Maluach
#15  $49800  mean  246.5  p90  288.6  p98  319.5  own  123%  PG: Jalen Suggs | SG: Trey Murphy III | SF: Michael Porter Jr. | PF: Nikola Vucevic | C: Day'Ron Sharpe | G: Daniss Jenkins | F: Isaiah Joe | UTIL: Jalen Green
#16  $50000  mean  247.3  p90  290.9  p98  325.0  own  135%  PG: Jalen Suggs | SG: Daniss Jenkins | SF: Michael Porter Jr. | PF: Zion Williamson | C: Day'Ron Sharpe | G: Jalen Green | F: Norman Powell | UTIL: Jaylin Sellers
#17  $50000  mean  246.8  p90  289.6  p98  320.7  own  119%  PG: Jalen Suggs | SG: Daniss Jenkins | SF: Anthony Black | PF: Zion Williamson | C: Day'Ron Sharpe | G: Jalen Green | F: Isaiah Joe | UTIL: Wendell Carter Jr.
#18  $50000  mean  241.8  p90  284.8  p98  314.4  own   97%  PG: Josh Giddey | SG: Daniss Jenkins | SF: Trey Murphy III | PF: Wendell Carter Jr. | C: Khaman Maluach | G: Immanuel Quickley | F: Tristan da Silva | UTIL: Jalen Suggs
#19  $50000  mean  242.1  p90  283.2  p98  312.8  own   97%  PG: Immanuel Quickley | SG: Trey Murphy III | SF: Isaiah Joe | PF: Miles Bridges | C: Khaman Maluach | G: Jalen Suggs | F: Wendell Carter Jr. | UTIL: Jeremiah Fears
#20  $50000  mean  239.1  p90  279.2  p98  308.3  own   89%  PG: Immanuel Quickley | SG: Trey Murphy III | SF: Norman Powell | PF: Miles Bridges | C: Wendell Carter Jr. | G: Jeremiah Fears | F: Anthony Black | UTIL: Duncan Robinson
```

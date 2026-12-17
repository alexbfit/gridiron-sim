# NBA 2026-12-16 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-16.csv` (70 rows, 2 games)
- Sources: odds api 2 games / 12 credits (28 players), kalshi (178 players)
- Projected: 48 players (0 full props, 28 partial, 20 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| GSW@IND | -10.5 | 231.5 |
| CLE@ORL | 13.5 | 220.5 |
| PHX@DET | 9.0 | 217.5 |
| LAC@CHA | -7.5 | 200.5 |
| WAS@BOS | -11.0 | 237.5 |
| DAL@BKN | 8.5 | 215.25 |
| SAS@TOR | 3.25 | 211.5 |
| SAC@OKC | -13.5 | 227.75 |
| UTA@CHI | -1.25 | 237.0 |
| MIA@MEM | 3.5 | 229.5 |
| NYK@NOP | 7.0 | 235.5 |
| MIL@HOU | -16.0 | 231.5 |
| LAL@MIN | 1.0 | 224.0 |

- Double-double check vs Kalshi: 22 players, mean |dP| 0.047

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Luka Doncic | LAL | PG/G/UTIL | 11700 | 57.7 | 73.0 | 96.25 | 0.399 | 4.93 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9500 | 49.5 | 64.25 | 85.75 | 0.578 | 5.21 |
| Amen Thompson | HOU | PG/SG/G/UTIL | 7500 | 42.9 | 56.75 | 77.5 | 0.574 | 5.72 |
| LaMelo Ball | MIN | PG/G/UTIL | 7900 | 40.2 | 53.0 | 73.25 | 0.233 | 5.09 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 8200 | 38.7 | 50.75 | 70.5 | 0.105 | 4.72 |
| Kevin Durant | HOU | SF/F/UTIL | 7700 | 38.1 | 50.25 | 68.75 | 0.117 | 4.95 |
| Tyler Herro | MIL | PG/SG/G/UTIL | 7700 | 36.1 | 47.75 | 66.0 | 0.088 | 4.69 |
| Walker Kessler | LAL | C/UTIL | 7800 | 34.9 | 47.0 | 64.75 | 0.423 | 4.48 |
| Jaden McDaniels | MIN | SF/PF/F/UTIL | 7600 | 34.5 | 46.0 | 64.25 | 0.141 | 4.54 |
| Kel'el Ware | MIL | PF/C/F/UTIL | 6900 | 32.4 | 44.0 | 61.5 | 0.377 | 4.70 |
| Rudy Gobert | MIN | C/UTIL | 6500 | 31.5 | 42.75 | 60.25 | 0.342 | 4.84 |
| Ayo Dosunmu | MIN | SG/SF/F/G/UTIL | 8000 | 31.2 | 42.0 | 60.25 | 0.06 | 3.90 |
| Ryan Rollins | MIL | PG/G/UTIL | 6200 | 29.8 | 40.5 | 58.5 | 0.083 | 4.81 |
| Jonathan Kuminga | MIN | SF/PF/F/UTIL | 6700 | 28.9 | 39.25 | 56.25 | 0.097 | 4.31 |
| Jabari Smith Jr. | HOU | SF/PF/F/UTIL | 6300 | 28.4 | 38.75 | 55.75 | 0.212 | 4.50 |

## Lineups

```
#1   $50000  mean  249.7  p90  297.5  p98  361.0  own  339%  PG: Ryan Rollins | SG: Amen Thompson | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Alperen Sengun | G: Brayden Burries | F: Ousmane Dieng | UTIL: Sandro Mamukelashvili
#2   $50000  mean  246.3  p90  291.8  p98  355.9  own  298%  PG: Tyler Herro | SG: Amen Thompson | SF: Tari Eason | PF: Kel'el Ware | C: Alperen Sengun | G: Brayden Burries | F: Ousmane Dieng | UTIL: Joan Beringer
#3   $50000  mean  252.0  p90  298.2  p98  355.5  own  316%  PG: Ryan Rollins | SG: Amen Thompson | SF: Ousmane Dieng | PF: Alperen Sengun | C: Kel'el Ware | G: Brayden Burries | F: Trey Lyles | UTIL: Rudy Gobert
#4   $50000  mean  247.4  p90  293.7  p98  354.7  own  320%  PG: Amen Thompson | SG: Tyler Herro | SF: Kevin Durant | PF: Trey Lyles | C: Alperen Sengun | G: Ryan Rollins | F: Ousmane Dieng | UTIL: Ziaire Williams
#5   $49900  mean  244.4  p90  291.9  p98  351.4  own  310%  PG: Ryan Rollins | SG: Amen Thompson | SF: Kevin Durant | PF: Kel'el Ware | C: Alperen Sengun | G: Marcus Smart | F: Jake LaRavia | UTIL: Ousmane Dieng
#6   $50000  mean  244.5  p90  289.3  p98  347.8  own  295%  PG: Ryan Rollins | SG: Amen Thompson | SF: Kevin Durant | PF: Alperen Sengun | C: Joan Beringer | G: Fred VanVleet | F: Ziaire Williams | UTIL: Brayden Burries
#7   $50000  mean  247.9  p90  293.5  p98  346.1  own  321%  PG: Amen Thompson | SG: Austin Reaves | SF: Kevin Durant | PF: Kel'el Ware | C: Joan Beringer | G: Ryan Rollins | F: Ousmane Dieng | UTIL: Brayden Burries
#8   $50000  mean  244.7  p90  289.1  p98  326.1  own  297%  PG: LaMelo Ball | SG: Tyler Herro | SF: Ousmane Dieng | PF: Alperen Sengun | C: Rudy Gobert | G: Ryan Rollins | F: Trey Lyles | UTIL: Joan Beringer
#9   $50000  mean  238.2  p90  280.6  p98  316.3  own  269%  PG: LaMelo Ball | SG: Tyler Herro | SF: Kevin Durant | PF: Kel'el Ware | C: Rudy Gobert | G: Brayden Burries | F: Trey Lyles | UTIL: Sandro Mamukelashvili
#10  $50000  mean  236.5  p90  277.9  p98  311.9  own  271%  PG: LaMelo Ball | SG: Austin Reaves | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Rudy Gobert | G: Brayden Burries | F: Trey Lyles | UTIL: Caris LeVert
#11  $50000  mean  232.5  p90  273.5  p98  306.8  own  218%  PG: LaMelo Ball | SG: Austin Reaves | SF: Jabari Smith Jr. | PF: Kel'el Ware | C: Rudy Gobert | G: Fred VanVleet | F: Trey Lyles | UTIL: Marcus Smart
#12  $50000  mean  232.7  p90  275.3  p98  307.1  own  209%  PG: LaMelo Ball | SG: Tyler Herro | SF: Jonathan Kuminga | PF: Kel'el Ware | C: Rudy Gobert | G: Fred VanVleet | F: Trey Lyles | UTIL: Joan Beringer
#13  $49800  mean  229.0  p90  271.3  p98  304.5  own  208%  PG: LaMelo Ball | SG: Tyler Herro | SF: Jabari Smith Jr. | PF: Jaden McDaniels | C: Rudy Gobert | G: Fred VanVleet | F: Caris LeVert | UTIL: Joan Beringer
#14  $50000  mean  226.7  p90  267.3  p98  300.7  own  205%  PG: LaMelo Ball | SG: Austin Reaves | SF: Jaden McDaniels | PF: Jabari Smith Jr. | C: Joan Beringer | G: Tyler Herro | F: Matisse Thybulle | UTIL: Reed Sheppard
#15  $50000  mean  222.2  p90  261.2  p98  292.8  own  180%  PG: Luka Doncic | SG: Austin Reaves | SF: Tari Eason | PF: Jaden McDaniels | C: Pete Nance | G: Fred VanVleet | F: Caris LeVert | UTIL: Marcus Smart
#16  $49900  mean  222.9  p90  262.1  p98  291.2  own  180%  PG: Luka Doncic | SG: Austin Reaves | SF: Jabari Smith Jr. | PF: Jonathan Kuminga | C: Pete Nance | G: Fred VanVleet | F: Caris LeVert | UTIL: Sandro Mamukelashvili
#17  $49900  mean  221.5  p90  260.2  p98  291.7  own  178%  PG: Luka Doncic | SG: Austin Reaves | SF: Jaden McDaniels | PF: Jabari Smith Jr. | C: Pete Nance | G: Marcus Smart | F: Matisse Thybulle | UTIL: Reed Sheppard
#18  $50000  mean  218.9  p90  258.9  p98  291.9  own  158%  PG: Luka Doncic | SG: Marcus Smart | SF: Jaden McDaniels | PF: Tari Eason | C: Walker Kessler | G: Fred VanVleet | F: Matisse Thybulle | UTIL: Reed Sheppard
#19  $50000  mean  218.2  p90  257.0  p98  296.5  own  154%  PG: Luka Doncic | SG: Reed Sheppard | SF: Jonathan Kuminga | PF: Jaden McDaniels | C: Walker Kessler | G: Caris LeVert | F: Tari Eason | UTIL: Sandro Mamukelashvili
#20  $49800  mean  217.1  p90  256.9  p98  301.7  own  151%  PG: Luka Doncic | SG: Marcus Smart | SF: Jonathan Kuminga | PF: Jaden McDaniels | C: Walker Kessler | G: Caris LeVert | F: Jake LaRavia | UTIL: Pete Nance
```

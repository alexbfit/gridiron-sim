# NBA 2026-12-12 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-12.csv` (209 rows, 6 games)
- Sources: odds api 6 games / 36 credits (78 players), kalshi (109 players)
- Projected: 134 players (0 full props, 81 partial, 53 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| MIL@MEM | -8.25 | 227.0 |
| CHA@WAS | 1.0 | 214.5 |
| ORL@PHI | -2.5 | 213.5 |
| GSW@CLE | -3.0 | 234.0 |
| NYK@MIA | -2.5 | 221.5 |
| MIN@PHX | 1.5 | 216.5 |
| DEN@UTA | 6.0 | 236.0 |
| ATL@POR | -1.5 | 227.5 |

- Double-double check vs Kalshi: 62 players, mean |dP| 0.019

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11600 | 64.1 | 81.0 | 104.75 | 0.82 | 5.53 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 10900 | 56.6 | 71.5 | 94.25 | 0.75 | 5.20 |
| Karl-Anthony Towns | NY | C/UTIL | 9000 | 48.6 | 62.5 | 83.25 | 0.695 | 5.40 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9200 | 46.5 | 60.0 | 80.75 | 0.576 | 5.06 |
| Franz Wagner | ORL | SF/PF/F/UTIL | 9300 | 46.4 | 60.0 | 82.0 | 0.294 | 4.99 |
| Joel Embiid | PHI | C/UTIL | 8700 | 44.2 | 57.75 | 78.5 | 0.385 | 5.08 |
| Jalen Brunson | NY | PG/G/UTIL | 8500 | 43.5 | 56.25 | 76.25 | 0.174 | 5.12 |
| Jamal Murray | DEN | PG/G/UTIL | 8400 | 42.2 | 55.0 | 74.75 | 0.139 | 5.02 |
| Stephen Curry | GS | PG/G/UTIL | 8200 | 41.4 | 53.75 | 72.75 | 0.086 | 5.05 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8600 | 40.7 | 53.25 | 72.5 | 0.118 | 4.74 |
| Devin Booker | PHO | SG/G/UTIL | 8400 | 40.2 | 52.5 | 71.25 | 0.091 | 4.79 |
| LeBron James | PHI | PF/F/UTIL | 7500 | 39.6 | 52.5 | 72.25 | 0.294 | 5.28 |
| Bam Adebayo | MIA | C/UTIL | 8000 | 39.4 | 52.0 | 71.75 | 0.325 | 4.92 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8200 | 38.7 | 50.75 | 70.25 | 0.088 | 4.72 |
| James Harden | CLE | PG/G/UTIL | 7400 | 38.3 | 50.75 | 70.0 | 0.244 | 5.17 |

## Lineups

```
#1   $49900  mean  274.1  p90  321.9  p98  360.9  own  217%  PG: Trae Young | SG: Coby White | SF: DeMar DeRozan | PF: Naz Reid | C: Nikola Jokic | G: Grayson Allen | F: Andrew Wiggins | UTIL: Moussa Diabate
#2   $49900  mean  273.0  p90  317.9  p98  359.2  own  191%  PG: Trae Young | SG: Coby White | SF: AJ Dybantsa | PF: Anthony Davis | C: Karl-Anthony Towns | G: Ryan Conwell | F: Andrew Wiggins | UTIL: Khaman Maluach
#3   $50000  mean  274.9  p90  320.1  p98  356.6  own  199%  PG: Coby White | SG: Bones Hyland | SF: Andrew Wiggins | PF: Anthony Davis | C: Karl-Anthony Towns | G: Grayson Allen | F: Naz Reid | UTIL: Khaman Maluach
#4   $49700  mean  273.3  p90  318.0  p98  355.0  own  190%  PG: Jalen Brunson | SG: Coby White | SF: Dillon Brooks | PF: Anthony Davis | C: Moussa Diabate | G: Trae Young | F: Andrew Wiggins | UTIL: Khaman Maluach
#5   $50000  mean  274.9  p90  320.2  p98  354.8  own  212%  PG: Coby White | SG: Brandon Miller | SF: Dillon Brooks | PF: Naz Reid | C: Nikola Jokic | G: Ryan Conwell | F: Andrew Wiggins | UTIL: Moussa Diabate
#6   $50000  mean  274.8  p90  320.1  p98  354.4  own  210%  PG: Coby White | SG: Bones Hyland | SF: AJ Dybantsa | PF: Naz Reid | C: Nikola Jokic | G: Myron Gardner | F: Andrew Wiggins | UTIL: Moussa Diabate
#7   $50000  mean  273.8  p90  318.8  p98  353.0  own  215%  PG: Trae Young | SG: Coby White | SF: Andrew Wiggins | PF: Anthony Davis | C: Nikola Jokic | G: Grayson Allen | F: Mario Hezonja | UTIL: Khaman Maluach
#8   $50000  mean  267.6  p90  309.8  p98  338.8  own  165%  PG: Bones Hyland | SG: Grayson Allen | SF: Dillon Brooks | PF: LeBron James | C: Nikola Jokic | G: Ryan Conwell | F: Naz Reid | UTIL: Khaman Maluach
#9   $50000  mean  265.7  p90  307.9  p98  335.6  own  151%  PG: James Harden | SG: Grayson Allen | SF: Myron Gardner | PF: LeBron James | C: Karl-Anthony Towns | G: Trae Young | F: Naz Reid | UTIL: Khaman Maluach
#10  $49900  mean  265.4  p90  308.7  p98  340.1  own  144%  PG: Jalen Brunson | SG: Grayson Allen | SF: Dillon Brooks | PF: LeBron James | C: Moussa Diabate | G: Trae Young | F: Naz Reid | UTIL: Khaman Maluach
#11  $50000  mean  264.9  p90  305.2  p98  332.3  own  164%  PG: Ryan Conwell | SG: Grayson Allen | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Myron Gardner | F: LeBron James | UTIL: Moussa Diabate
#12  $50000  mean  263.5  p90  303.8  p98  329.1  own  162%  PG: Bones Hyland | SG: Ryan Conwell | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Nikola Jokic | G: Brandon Williams | F: Myron Gardner | UTIL: Moussa Diabate
#13  $50000  mean  261.4  p90  301.6  p98  330.1  own  145%  PG: James Harden | SG: Bones Hyland | SF: Dillon Brooks | PF: LeBron James | C: Nikola Jokic | G: Ryan Conwell | F: Dominick Barlow | UTIL: Goga Bitadze
#14  $50000  mean  259.9  p90  300.3  p98  324.9  own  121%  PG: Jalen Brunson | SG: Ryan Conwell | SF: Myron Gardner | PF: Giannis Antetokounmpo | C: Charles Bassey | G: Trae Young | F: LeBron James | UTIL: Goga Bitadze
#15  $49900  mean  258.4  p90  300.0  p98  328.9  own  129%  PG: Jalen Brunson | SG: Bones Hyland | SF: Landry Shamet | PF: LeBron James | C: Karl-Anthony Towns | G: James Harden | F: Myron Gardner | UTIL: Goga Bitadze
#16  $50000  mean  256.7  p90  297.7  p98  325.6  own  127%  PG: Jalen Brunson | SG: Bones Hyland | SF: Mikal Bridges | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Julian Strawther | F: Myron Gardner | UTIL: Goga Bitadze
#17  $50000  mean  253.4  p90  296.3  p98  328.0  own  112%  PG: Jalen Brunson | SG: Landry Shamet | SF: Mikal Bridges | PF: AJ Dybantsa | C: Karl-Anthony Towns | G: James Harden | F: DeMar DeRozan | UTIL: Charles Bassey
#18  $50000  mean  252.6  p90  292.3  p98  319.0  own   95%  PG: James Harden | SG: Josh Hart | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Charles Bassey | G: Landry Shamet | F: Mikal Bridges | UTIL: Goga Bitadze
#19  $50000  mean  253.2  p90  292.9  p98  319.4  own   99%  PG: Jalen Brunson | SG: Landry Shamet | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Rudy Gobert | G: Brandon Williams | F: Mikal Bridges | UTIL: Goga Bitadze
#20  $50000  mean  251.9  p90  292.7  p98  322.5  own   85%  PG: James Harden | SG: Kyshawn George | SF: AJ Dybantsa | PF: Anthony Davis | C: Rudy Gobert | G: Landry Shamet | F: Mikal Bridges | UTIL: Goga Bitadze
```

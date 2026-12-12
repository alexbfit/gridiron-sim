# NBA 2026-12-12 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-12.csv` (209 rows, 6 games)
- Sources: odds api 6 games / 36 credits (79 players), kalshi (106 players)
- Projected: 135 players (0 full props, 79 partial, 56 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| MIL@MEM | -9.0 | 226.25 |
| CHA@WAS | -0.75 | 217.25 |
| ORL@PHI | -3.5 | 215.0 |
| GSW@CLE | -3.0 | 233.5 |
| NYK@MIA | -2.5 | 224.0 |
| MIN@PHX | 2.5 | 216.0 |
| DEN@UTA | 5.5 | 235.5 |
| ATL@POR | -1.5 | 228.0 |

- Double-double check vs Kalshi: 61 players, mean |dP| 0.02

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11600 | 64.3 | 81.25 | 105.0 | 0.822 | 5.54 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 10900 | 56.1 | 71.0 | 93.5 | 0.744 | 5.15 |
| Karl-Anthony Towns | NY | C/UTIL | 9000 | 49.2 | 63.0 | 84.0 | 0.735 | 5.46 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9200 | 47.0 | 60.5 | 81.25 | 0.609 | 5.10 |
| Franz Wagner | ORL | SF/PF/F/UTIL | 9300 | 46.1 | 59.75 | 81.5 | 0.289 | 4.96 |
| Joel Embiid | PHI | C/UTIL | 8700 | 44.3 | 57.75 | 78.25 | 0.395 | 5.10 |
| Jalen Brunson | NY | PG/G/UTIL | 8500 | 43.4 | 56.0 | 75.75 | 0.177 | 5.10 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8600 | 42.1 | 54.75 | 74.25 | 0.121 | 4.89 |
| Jamal Murray | DEN | PG/G/UTIL | 8400 | 41.5 | 54.0 | 73.75 | 0.135 | 4.94 |
| Bam Adebayo | MIA | C/UTIL | 8000 | 40.3 | 53.0 | 73.0 | 0.379 | 5.04 |
| Devin Booker | PHO | SG/G/UTIL | 8400 | 40.0 | 52.0 | 71.0 | 0.089 | 4.76 |
| Stephen Curry | GS | PG/G/UTIL | 8200 | 39.9 | 52.0 | 70.75 | 0.075 | 4.87 |
| LeBron James | PHI | PF/F/UTIL | 7500 | 39.1 | 52.0 | 71.75 | 0.274 | 5.22 |
| James Harden | CLE | PG/G/UTIL | 7400 | 38.4 | 51.0 | 70.25 | 0.245 | 5.19 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8200 | 38.4 | 50.25 | 69.75 | 0.084 | 4.68 |

## Lineups

```
#1   $50000  mean  272.9  p90  317.3  p98  366.5  own  200%  PG: Coby White | SG: Kyshawn George | SF: AJ Dybantsa | PF: Naz Reid | C: Karl-Anthony Towns | G: Grayson Allen | F: Andrew Wiggins | UTIL: Moussa Diabate
#2   $50000  mean  271.0  p90  317.2  p98  363.7  own  178%  PG: James Harden | SG: Coby White | SF: Brandon Miller | PF: Naz Reid | C: Jarrett Allen | G: Trae Young | F: Andrew Wiggins | UTIL: Moussa Diabate
#3   $50000  mean  275.9  p90  321.7  p98  360.8  own  204%  PG: Trae Young | SG: Coby White | SF: Andrew Wiggins | PF: Anthony Davis | C: Karl-Anthony Towns | G: Ryan Conwell | F: Naz Reid | UTIL: Khaman Maluach
#4   $49800  mean  274.0  p90  320.0  p98  359.5  own  222%  PG: Trae Young | SG: Coby White | SF: DeMar DeRozan | PF: AJ Dybantsa | C: Nikola Jokic | G: Grayson Allen | F: Andrew Wiggins | UTIL: Moussa Diabate
#5   $50000  mean  274.1  p90  320.3  p98  358.9  own  197%  PG: Trae Young | SG: Coby White | SF: Franz Wagner | PF: Anthony Davis | C: Moussa Diabate | G: Grayson Allen | F: Andrew Wiggins | UTIL: Khaman Maluach
#6   $50000  mean  279.0  p90  323.7  p98  358.5  own  229%  PG: Trae Young | SG: Coby White | SF: Dillon Brooks | PF: Naz Reid | C: Nikola Jokic | G: Grayson Allen | F: Andrew Wiggins | UTIL: Khaman Maluach
#7   $49900  mean  272.0  p90  317.7  p98  358.0  own  195%  PG: Trae Young | SG: Grayson Allen | SF: AJ Dybantsa | PF: Anthony Davis | C: Karl-Anthony Towns | G: Ryan Conwell | F: Andrew Wiggins | UTIL: Moussa Diabate
#8   $50000  mean  268.0  p90  310.6  p98  342.0  own  183%  PG: Coby White | SG: Grayson Allen | SF: AJ Dybantsa | PF: LeBron James | C: Nikola Jokic | G: Julian Strawther | F: Dillon Brooks | UTIL: Khaman Maluach
#9   $50000  mean  264.8  p90  308.0  p98  337.4  own  163%  PG: Trae Young | SG: Grayson Allen | SF: AJ Dybantsa | PF: LeBron James | C: Nikola Jokic | G: Ryan Conwell | F: Dominick Barlow | UTIL: Khaman Maluach
#10  $50000  mean  263.9  p90  303.9  p98  333.0  own  160%  PG: James Harden | SG: DeMar DeRozan | SF: Dillon Brooks | PF: LeBron James | C: Nikola Jokic | G: Julian Strawther | F: Naz Reid | UTIL: Khaman Maluach
#11  $50000  mean  262.4  p90  304.0  p98  333.0  own  152%  PG: Ryan Conwell | SG: DeMar DeRozan | SF: AJ Dybantsa | PF: Anthony Davis | C: Nikola Jokic | G: Julian Strawther | F: LeBron James | UTIL: Khaman Maluach
#12  $49900  mean  261.4  p90  302.3  p98  329.1  own  158%  PG: James Harden | SG: Ryan Conwell | SF: Dillon Brooks | PF: Anthony Davis | C: Nikola Jokic | G: Julian Strawther | F: DeMar DeRozan | UTIL: Moussa Diabate
#13  $49900  mean  260.3  p90  301.9  p98  328.5  own  141%  PG: James Harden | SG: Klay Thompson | SF: AJ Dybantsa | PF: Naz Reid | C: Karl-Anthony Towns | G: Ryan Conwell | F: Dillon Brooks | UTIL: Moussa Diabate
#14  $50000  mean  259.7  p90  300.2  p98  327.6  own  137%  PG: Jalen Brunson | SG: Ryan Conwell | SF: Dillon Brooks | PF: LeBron James | C: Karl-Anthony Towns | G: James Harden | F: Dominick Barlow | UTIL: Goga Bitadze
#15  $49900  mean  257.9  p90  298.8  p98  328.4  own  130%  PG: Jalen Brunson | SG: Julian Strawther | SF: Dillon Brooks | PF: Naz Reid | C: Karl-Anthony Towns | G: James Harden | F: Mikal Bridges | UTIL: Goga Bitadze
#16  $50000  mean  255.2  p90  296.3  p98  325.6  own  124%  PG: James Harden | SG: Landry Shamet | SF: Mikal Bridges | PF: Anthony Davis | C: Karl-Anthony Towns | G: Julian Strawther | F: LeBron James | UTIL: Goga Bitadze
#17  $50000  mean  252.1  p90  293.5  p98  320.3  own  103%  PG: Jalen Brunson | SG: Landry Shamet | SF: Mikal Bridges | PF: Giannis Antetokounmpo | C: Jarrett Allen | G: Julian Strawther | F: LeBron James | UTIL: Goga Bitadze
#18  $50000  mean  249.6  p90  290.1  p98  321.0  own   84%  PG: Jalen Brunson | SG: Brandon Miller | SF: Josh Hart | PF: Anthony Davis | C: Jarrett Allen | G: DeMar DeRozan | F: Mikal Bridges | UTIL: Goga Bitadze
#19  $50000  mean  249.4  p90  291.2  p98  319.1  own   91%  PG: Jalen Brunson | SG: Josh Hart | SF: Mikal Bridges | PF: Giannis Antetokounmpo | C: Jarrett Allen | G: Brandon Williams | F: Klay Thompson | UTIL: Goga Bitadze
#20  $50000  mean  248.4  p90  287.8  p98  317.0  own   81%  PG: Jalen Brunson | SG: Brandon Miller | SF: Franz Wagner | PF: Lauri Markkanen | C: Jarrett Allen | G: DeMar DeRozan | F: Dominick Barlow | UTIL: Goga Bitadze
```

# NBA 2026-12-25 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-25.csv` (71 rows, 2 games)
- Sources: odds api 2 games / 12 credits (28 players), kalshi (25 players)
- Projected: 51 players (0 full props, 29 partial, 22 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| SAS@NYK | 4.5 | 179.5 |
| MIA@BOS | -9.0 | 222.5 |
| PHI@LAL | -1.25 | 219.5 |
| OKC@MIN | -4.5 | 223.5 |
| DEN@GSW | 4.5 | 235.5 |

- Double-double check vs Kalshi: 21 players, mean |dP| 0.025

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 10900 | 62.0 | 78.5 | 102.25 | 0.787 | 5.69 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10000 | 49.1 | 62.5 | 83.75 | 0.131 | 4.91 |
| LaMelo Ball | MIN | PG/G/UTIL | 8400 | 44.9 | 58.25 | 79.5 | 0.317 | 5.34 |
| Jamal Murray | DEN | PG/G/UTIL | 8100 | 43.8 | 56.75 | 77.25 | 0.223 | 5.40 |
| Stephen Curry | GS | PG/G/UTIL | 8300 | 42.5 | 55.0 | 75.0 | 0.08 | 5.12 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 7900 | 38.5 | 51.0 | 70.75 | 0.259 | 4.87 |
| Jaden McDaniels | MIN | SF/PF/F/UTIL | 7600 | 36.4 | 48.25 | 66.75 | 0.154 | 4.79 |
| Isaiah Hartenstein | OKC | C/UTIL | 6500 | 34.3 | 46.25 | 64.5 | 0.378 | 5.28 |
| Ayo Dosunmu | MIN | SG/SF/F/G/UTIL | 7000 | 32.7 | 43.5 | 61.25 | 0.069 | 4.67 |
| Rudy Gobert | MIN | C/UTIL | 6400 | 32.4 | 44.0 | 61.25 | 0.415 | 5.06 |
| Aday Mara | OKC | PF/C/F/UTIL | 6100 | 32.3 | 43.75 | 61.75 | 0.283 | 5.30 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6700 | 31.9 | 42.75 | 60.5 | 0.113 | 4.75 |
| Jonathan Kuminga | MIN | SF/PF/F/UTIL | 6300 | 28.9 | 39.25 | 56.0 | 0.117 | 4.58 |
| Rui Hachimura | DEN | PF/F/UTIL | 5100 | 26.0 | 36.0 | 52.0 | 0.086 | 5.10 |
| Jared McCain | OKC | PG/SG/G/UTIL | 5500 | 24.8 | 34.0 | 49.25 | 0.014 | 4.50 |

## Lineups

```
#1   $49900  mean  262.2  p90  311.0  p98  362.8  own  282%  PG: Jamal Murray | SG: Brandin Podziemski | SF: Cameron Johnson | PF: Rui Hachimura | C: Nikola Jokic | G: Julian Strawther | F: Trey Lyles | UTIL: Isaiah Hartenstein
#2   $49800  mean  263.5  p90  311.2  p98  362.8  own  297%  PG: Stephen Curry | SG: Jaylen Clark | SF: Cameron Johnson | PF: Draymond Green | C: Nikola Jokic | G: Jamal Murray | F: Julian Strawther | UTIL: Rudy Gobert
#3   $49600  mean  263.2  p90  310.5  p98  360.8  own  316%  PG: Stephen Curry | SG: Jaylen Clark | SF: Christian Braun | PF: Aday Mara | C: Nikola Jokic | G: Jamal Murray | F: Rui Hachimura | UTIL: Donte DiVincenzo
#4   $50000  mean  267.5  p90  315.0  p98  359.8  own  321%  PG: Stephen Curry | SG: Jaylen Clark | SF: Gui Santos | PF: Draymond Green | C: Nikola Jokic | G: Jamal Murray | F: Trey Lyles | UTIL: Isaiah Hartenstein
#5   $49900  mean  267.5  p90  314.4  p98  359.1  own  328%  PG: LaMelo Ball | SG: Jaylen Clark | SF: Jaden McDaniels | PF: Aday Mara | C: Nikola Jokic | G: Donte DiVincenzo | F: Trey Lyles | UTIL: Isaiah Hartenstein
#6   $49900  mean  263.4  p90  311.1  p98  358.7  own  302%  PG: Stephen Curry | SG: Jaylen Clark | SF: Jonathan Kuminga | PF: Rui Hachimura | C: Nikola Jokic | G: Jamal Murray | F: Draymond Green | UTIL: Kris Dunn
#7   $50000  mean  263.2  p90  311.7  p98  357.4  own  295%  PG: LaMelo Ball | SG: Christian Braun | SF: Cameron Johnson | PF: Rui Hachimura | C: Nikola Jokic | G: Jamal Murray | F: Draymond Green | UTIL: Kris Dunn
#8   $50000  mean  261.6  p90  309.9  p98  344.5  own  332%  PG: LaMelo Ball | SG: Jaylen Clark | SF: Gui Santos | PF: Aday Mara | C: Isaiah Hartenstein | G: Stephen Curry | F: Rui Hachimura | UTIL: Jamal Murray
#9   $50000  mean  258.5  p90  304.5  p98  343.6  own  290%  PG: LaMelo Ball | SG: Jaylen Clark | SF: Jaden McDaniels | PF: Rui Hachimura | C: Isaiah Hartenstein | G: Stephen Curry | F: Draymond Green | UTIL: Rudy Gobert
#10  $50000  mean  258.5  p90  308.7  p98  351.4  own  281%  PG: LaMelo Ball | SG: Julian Strawther | SF: Jaden McDaniels | PF: Aday Mara | C: Isaiah Hartenstein | G: Stephen Curry | F: Rui Hachimura | UTIL: Trey Lyles
#11  $50000  mean  257.2  p90  305.4  p98  360.2  own  268%  PG: Shai Gilgeous-Alexander | SG: Cameron Johnson | SF: Julian Strawther | PF: Aday Mara | C: Isaiah Hartenstein | G: LaMelo Ball | F: Trey Lyles | UTIL: Rudy Gobert
#12  $49900  mean  253.7  p90  300.3  p98  345.5  own  248%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Ayo Dosunmu | PF: Aday Mara | C: Draymond Green | G: LaMelo Ball | F: Trey Lyles | UTIL: Donte DiVincenzo
#13  $49800  mean  250.0  p90  294.4  p98  335.6  own  218%  PG: Shai Gilgeous-Alexander | SG: Cameron Johnson | SF: Jaden McDaniels | PF: Yaxel Lendeborg | C: Rudy Gobert | G: Donte DiVincenzo | F: Aday Mara | UTIL: Trey Lyles
#14  $49900  mean  246.7  p90  290.8  p98  324.2  own  186%  PG: Shai Gilgeous-Alexander | SG: Ayo Dosunmu | SF: Jaden McDaniels | PF: Yaxel Lendeborg | C: Rudy Gobert | G: Kris Dunn | F: Draymond Green | UTIL: Donte DiVincenzo
#15  $49900  mean  243.5  p90  287.7  p98  321.2  own  177%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Ayo Dosunmu | PF: Yaxel Lendeborg | C: Rudy Gobert | G: Julian Strawther | F: Cameron Johnson | UTIL: Kris Dunn
#16  $49900  mean  243.1  p90  286.8  p98  321.6  own  172%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Jaden McDaniels | PF: Yaxel Lendeborg | C: Rudy Gobert | G: Julian Strawther | F: Kenrich Williams | UTIL: Donte DiVincenzo
#17  $50000  mean  236.8  p90  278.3  p98  314.3  own  162%  PG: Shai Gilgeous-Alexander | SG: Ayo Dosunmu | SF: Jaden McDaniels | PF: Yaxel Lendeborg | C: Marvin Bagley III | G: Cameron Johnson | F: Jonathan Kuminga | UTIL: Donte DiVincenzo
#18  $48200  mean  217.8  p90  259.4  p98  291.8  own  121%  PG: Brandin Podziemski | SG: Ayo Dosunmu | SF: Jonathan Kuminga | PF: Yaxel Lendeborg | C: Charles Bassey | G: Jared McCain | F: Christian Braun | UTIL: Kenrich Williams
#19  $46400  mean  209.5  p90  249.1  p98  279.5  own  114%  PG: Brandin Podziemski | SG: Ayo Dosunmu | SF: Jonathan Kuminga | PF: Yaxel Lendeborg | C: Marvin Bagley III | G: Jared McCain | F: Alex Caruso | UTIL: Gui Santos
#20  $43300  mean  193.2  p90  229.9  p98  257.8  own  109%  PG: Brandin Podziemski | SG: Ayo Dosunmu | SF: Alex Caruso | PF: Jonathan Kuminga | C: Charles Bassey | G: Jared McCain | F: Julian Strawther | UTIL: Kris Dunn
```

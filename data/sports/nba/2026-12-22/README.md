# NBA 2026-12-22 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-22.csv` (107 rows, 3 games)
- Sources: odds api 3 games / 18 credits (42 players), kalshi (38 players)
- Projected: 72 players (0 full props, 42 partial, 30 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
## Info
- [book_unmatched] sportsbook line for 'ron holland' (DET@OKC) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| TOR@WAS | -1.0 | 221.0 |
| DET@OKC | -1.5 | 219.0 |
| DAL@GSW | -3.5 | 227.5 |

- Double-double check vs Kalshi: 35 players, mean |dP| 0.017

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11100 | 57.0 | 72.5 | 95.75 | 0.518 | 5.14 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 48.6 | 62.0 | 83.0 | 0.134 | 4.67 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9700 | 47.3 | 60.75 | 81.0 | 0.626 | 4.87 |
| Stephen Curry | GS | PG/G/UTIL | 8500 | 41.0 | 53.25 | 72.75 | 0.084 | 4.82 |
| RJ Barrett | TOR | SF/F/UTIL | 8000 | 40.9 | 53.75 | 73.5 | 0.217 | 5.12 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 8200 | 38.3 | 50.75 | 70.25 | 0.244 | 4.67 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7800 | 37.4 | 49.5 | 68.25 | 0.245 | 4.80 |
| Trae Young | WAS | PG/G/UTIL | 7500 | 36.4 | 48.29 | 66.5 | 0.327 | 4.85 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7100 | 35.9 | 48.5 | 68.75 | 0.292 | 5.06 |
| AJ Dybantsa | WAS | SF/PF/F/UTIL | 7300 | 34.3 | 45.75 | 63.5 | 0.224 | 4.69 |
| Isaiah Hartenstein | OKC | C/UTIL | 6300 | 33.3 | 45.0 | 64.0 | 0.313 | 5.29 |
| Kyshawn George | WAS | SG/G/UTIL | 7000 | 31.9 | 43.0 | 61.75 | 0.094 | 4.55 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6700 | 31.5 | 42.5 | 60.5 | 0.111 | 4.71 |
| Aday Mara | OKC | PF/C/F/UTIL | 6500 | 30.4 | 41.5 | 58.75 | 0.262 | 4.68 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 5400 | 30.2 | 41.25 | 58.0 | 0.163 | 5.59 |

## Lineups

```
#1   $49900  mean  256.9  p90  303.0  p98  346.6  own  266%  PG: Cooper Flagg | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Collin Murray-Boyles | C: Aday Mara | G: Duncan Robinson | F: John Collins | UTIL: Morez Johnson
#2   $49900  mean  256.2  p90  304.3  p98  345.7  own  254%  PG: Jamal Shead | SG: Ja'Kobe Walter | SF: RJ Barrett | PF: Anthony Davis | C: Isaiah Hartenstein | G: Kevin Huerter | F: Ausar Thompson | UTIL: Collin Murray-Boyles
#3   $50000  mean  258.0  p90  304.5  p98  344.4  own  265%  PG: Cooper Flagg | SG: Ja'Kobe Walter | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Trae Young | F: Gui Santos | UTIL: Morez Johnson
#4   $50000  mean  263.0  p90  309.6  p98  344.0  own  317%  PG: Cooper Flagg | SG: Jamal Shead | SF: RJ Barrett | PF: Ausar Thompson | C: Collin Murray-Boyles | G: Ja'Kobe Walter | F: John Collins | UTIL: Morez Johnson
#5   $50000  mean  255.6  p90  303.8  p98  343.5  own  264%  PG: Immanuel Quickley | SG: Isaiah Joe | SF: RJ Barrett | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Jamal Shead | F: Collin Murray-Boyles | UTIL: John Collins
#6   $49900  mean  257.4  p90  307.0  p98  343.3  own  269%  PG: Trae Young | SG: Daniss Jenkins | SF: RJ Barrett | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Ja'Kobe Walter | F: Collin Murray-Boyles | UTIL: John Collins
#7   $50000  mean  258.3  p90  305.2  p98  342.8  own  270%  PG: Immanuel Quickley | SG: Jamal Shead | SF: Cooper Flagg | PF: Collin Murray-Boyles | C: Alexandre Sarr | G: Caleb Martin | F: RJ Barrett | UTIL: Morez Johnson
#8   $49900  mean  256.9  p90  302.5  p98  341.4  own  260%  PG: Trae Young | SG: Jamal Shead | SF: RJ Barrett | PF: Anthony Davis | C: Isaiah Hartenstein | G: Ja'Kobe Walter | F: John Collins | UTIL: Morez Johnson
#9   $49900  mean  256.9  p90  302.1  p98  337.5  own  272%  PG: Daniss Jenkins | SG: Jamal Shead | SF: Cooper Flagg | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Ja'Kobe Walter | F: John Collins | UTIL: Morez Johnson
#10  $49900  mean  259.0  p90  302.1  p98  333.5  own  276%  PG: Cooper Flagg | SG: Jamal Shead | SF: Ausar Thompson | PF: John Collins | C: Isaiah Hartenstein | G: Trae Young | F: Allen Graves | UTIL: Morez Johnson
#11  $50000  mean  254.0  p90  295.8  p98  325.2  own  222%  PG: Cooper Flagg | SG: Ja'Kobe Walter | SF: Gui Santos | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Trae Young | F: Allen Graves | UTIL: Alexandre Sarr
#12  $50000  mean  245.7  p90  286.3  p98  316.5  own  153%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Gui Santos | PF: Anthony Davis | C: Alexandre Sarr | G: Immanuel Quickley | F: Allen Graves | UTIL: Duncan Robinson
#13  $50000  mean  243.9  p90  286.3  p98  323.5  own  139%  PG: Trae Young | SG: Daniss Jenkins | SF: AJ Dybantsa | PF: Aday Mara | C: Anthony Davis | G: Caleb Martin | F: Allen Graves | UTIL: Alexandre Sarr
#14  $49900  mean  244.9  p90  286.1  p98  313.6  own  146%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Kevin Huerter | PF: Anthony Davis | C: Alexandre Sarr | G: Trae Young | F: Santi Aldama | UTIL: Duncan Robinson
#15  $49800  mean  244.2  p90  284.6  p98  313.0  own  146%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Allen Graves | PF: Yaxel Lendeborg | C: Anthony Davis | G: Caleb Martin | F: Santi Aldama | UTIL: Alexandre Sarr
#16  $50000  mean  243.5  p90  287.6  p98  321.4  own  135%  PG: Stephen Curry | SG: Brandin Podziemski | SF: Zaccharie Risacher | PF: Santi Aldama | C: Anthony Davis | G: Immanuel Quickley | F: Gui Santos | UTIL: Allen Graves
#17  $50000  mean  241.8  p90  282.1  p98  311.3  own  131%  PG: Shai Gilgeous-Alexander | SG: Caleb Martin | SF: Gui Santos | PF: Santi Aldama | C: Aday Mara | G: Stephen Curry | F: Allen Graves | UTIL: Immanuel Quickley
#18  $50000  mean  240.1  p90  283.1  p98  317.2  own  128%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Gui Santos | PF: Yaxel Lendeborg | C: Santi Aldama | G: Stephen Curry | F: Kevin Huerter | UTIL: Duncan Robinson
#19  $50000  mean  240.0  p90  283.0  p98  313.2  own  125%  PG: Stephen Curry | SG: Jared McCain | SF: AJ Dybantsa | PF: Yaxel Lendeborg | C: Santi Aldama | G: Immanuel Quickley | F: Zaccharie Risacher | UTIL: Caleb Martin
#20  $50000  mean  239.6  p90  281.7  p98  313.9  own  119%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Santi Aldama | G: Immanuel Quickley | F: Kevin Huerter | UTIL: Caleb Martin
```

# NBA 2026-12-22 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-22.csv` (107 rows, 3 games)
- Sources: odds api 3 games / 18 credits (42 players), kalshi (39 players)
- Projected: 72 players (0 full props, 43 partial, 29 fallback)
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
| DET@OKC | -1.0 | 218.5 |
| DAL@GSW | -3.0 | 227.5 |

- Double-double check vs Kalshi: 33 players, mean |dP| 0.018

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11100 | 58.1 | 74.0 | 97.5 | 0.547 | 5.24 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 48.4 | 61.75 | 82.5 | 0.13 | 4.65 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9700 | 47.0 | 60.5 | 80.5 | 0.638 | 4.85 |
| RJ Barrett | TOR | SF/F/UTIL | 8000 | 41.0 | 53.75 | 73.25 | 0.229 | 5.12 |
| Stephen Curry | GS | PG/G/UTIL | 8500 | 40.9 | 53.0 | 73.0 | 0.079 | 4.81 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 8200 | 38.1 | 50.5 | 70.0 | 0.24 | 4.65 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7800 | 38.0 | 50.25 | 69.25 | 0.251 | 4.87 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7100 | 36.6 | 49.25 | 69.0 | 0.3 | 5.15 |
| Trae Young | WAS | PG/G/UTIL | 7500 | 34.8 | 46.5 | 64.25 | 0.281 | 4.64 |
| AJ Dybantsa | WAS | SF/PF/F/UTIL | 7300 | 34.6 | 46.25 | 64.0 | 0.243 | 4.74 |
| Isaiah Hartenstein | OKC | C/UTIL | 6300 | 32.9 | 44.5 | 63.25 | 0.295 | 5.23 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6700 | 31.8 | 42.75 | 60.75 | 0.117 | 4.74 |
| Kyshawn George | WAS | SG/G/UTIL | 7000 | 31.6 | 42.75 | 61.0 | 0.09 | 4.51 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 5400 | 30.7 | 42.0 | 59.0 | 0.152 | 5.69 |
| Aday Mara | OKC | PF/C/F/UTIL | 6500 | 30.3 | 41.25 | 58.75 | 0.257 | 4.66 |

## Lineups

```
#1   $50000  mean  261.1  p90  309.3  p98  349.8  own  294%  PG: Cooper Flagg | SG: Jamal Shead | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Morez Johnson | G: Stephen Curry | F: Gui Santos | UTIL: Caleb Martin
#2   $49900  mean  260.6  p90  306.8  p98  346.6  own  287%  PG: Daniss Jenkins | SG: Jared McCain | SF: Cooper Flagg | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Duncan Robinson | F: Collin Murray-Boyles | UTIL: Morez Johnson
#3   $50000  mean  258.9  p90  306.8  p98  346.1  own  279%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: RJ Barrett | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Jamal Shead | F: Collin Murray-Boyles | UTIL: Paul Reed
#4   $49900  mean  260.7  p90  308.6  p98  345.4  own  288%  PG: Cooper Flagg | SG: Jamal Shead | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Santi Aldama | G: Immanuel Quickley | F: Zaccharie Risacher | UTIL: Morez Johnson
#5   $50000  mean  264.3  p90  310.1  p98  343.8  own  320%  PG: Cooper Flagg | SG: Daniss Jenkins | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Isaiah Hartenstein | G: Jamal Shead | F: Ja'Kobe Walter | UTIL: Morez Johnson
#6   $50000  mean  260.1  p90  305.9  p98  343.4  own  280%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: RJ Barrett | PF: Collin Murray-Boyles | C: Isaiah Hartenstein | G: Bennett Stirtz | F: Gui Santos | UTIL: Morez Johnson
#7   $50000  mean  260.0  p90  306.4  p98  342.6  own  288%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: RJ Barrett | PF: Collin Murray-Boyles | C: John Collins | G: Jamal Shead | F: Morez Johnson | UTIL: Alexandre Sarr
#8   $49900  mean  258.6  p90  303.4  p98  340.0  own  259%  PG: Cooper Flagg | SG: Daniss Jenkins | SF: RJ Barrett | PF: Ausar Thompson | C: Paul Reed | G: Zaccharie Risacher | F: Gui Santos | UTIL: Morez Johnson
#9   $49900  mean  252.8  p90  296.1  p98  329.7  own  208%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Santi Aldama | C: Anthony Davis | G: Jamal Shead | F: Allen Graves | UTIL: Isaiah Hartenstein
#10  $50000  mean  251.9  p90  297.2  p98  330.8  own  189%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Anthony Davis | C: Isaiah Hartenstein | G: Caleb Martin | F: Gui Santos | UTIL: Paul Reed
#11  $50000  mean  252.2  p90  294.7  p98  325.1  own  208%  PG: Stephen Curry | SG: Jamal Shead | SF: Ausar Thompson | PF: Anthony Davis | C: Isaiah Hartenstein | G: Ja'Kobe Walter | F: Gui Santos | UTIL: Paul Reed
#12  $50000  mean  249.2  p90  291.8  p98  318.7  own  163%  PG: Stephen Curry | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Anthony Davis | C: Alexandre Sarr | G: Zaccharie Risacher | F: Santi Aldama | UTIL: Paul Reed
#13  $49900  mean  246.2  p90  288.4  p98  321.3  own  146%  PG: Stephen Curry | SG: Ja'Kobe Walter | SF: Gui Santos | PF: Anthony Davis | C: Alexandre Sarr | G: Immanuel Quickley | F: John Collins | UTIL: Paul Reed
#14  $50000  mean  245.8  p90  288.4  p98  320.6  own  141%  PG: Stephen Curry | SG: Brandin Podziemski | SF: Gui Santos | PF: Anthony Davis | C: Paul Reed | G: Immanuel Quickley | F: Allen Graves | UTIL: Caleb Martin
#15  $50000  mean  245.2  p90  286.8  p98  317.3  own  135%  PG: Shai Gilgeous-Alexander | SG: Ja'Kobe Walter | SF: Allen Graves | PF: Anthony Davis | C: Alexandre Sarr | G: Immanuel Quickley | F: Santi Aldama | UTIL: Caleb Martin
#16  $50000  mean  242.9  p90  282.9  p98  312.4  own  133%  PG: Shai Gilgeous-Alexander | SG: Duncan Robinson | SF: AJ Dybantsa | PF: John Collins | C: Alexandre Sarr | G: Stephen Curry | F: Ja'Kobe Walter | UTIL: Santi Aldama
#17  $50000  mean  242.5  p90  284.3  p98  315.1  own  130%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: AJ Dybantsa | PF: Allen Graves | C: Santi Aldama | G: Stephen Curry | F: Ja'Kobe Walter | UTIL: Caleb Martin
#18  $50000  mean  240.8  p90  281.3  p98  307.2  own  128%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: AJ Dybantsa | PF: Yaxel Lendeborg | C: John Collins | G: Ja'Kobe Walter | F: Allen Graves | UTIL: Alexandre Sarr
#19  $50000  mean  240.6  p90  279.7  p98  307.9  own  119%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: AJ Dybantsa | PF: Santi Aldama | C: John Collins | G: Trae Young | F: Zaccharie Risacher | UTIL: Allen Graves
#20  $50000  mean  240.0  p90  281.7  p98  313.5  own  120%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Allen Graves | PF: Yaxel Lendeborg | C: Aday Mara | G: Caleb Martin | F: John Collins | UTIL: Alexandre Sarr
```

# NBA 2026-12-22 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-22.csv` (107 rows, 3 games)
- Sources: odds api 3 games / 18 credits (41 players), kalshi (39 players)
- Projected: 70 players (0 full props, 42 partial, 28 fallback)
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
| DET@OKC | -1.25 | 218.5 |
| DAL@GSW | 2.0 | 222.0 |

- Double-double check vs Kalshi: 33 players, mean |dP| 0.019

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11100 | 58.1 | 73.75 | 97.5 | 0.548 | 5.23 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 48.2 | 61.5 | 82.25 | 0.124 | 4.63 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9700 | 47.4 | 60.75 | 81.0 | 0.631 | 4.88 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 8200 | 41.3 | 54.25 | 75.25 | 0.285 | 5.04 |
| RJ Barrett | TOR | SF/F/UTIL | 8000 | 41.0 | 53.75 | 73.25 | 0.233 | 5.12 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7800 | 38.1 | 50.5 | 69.75 | 0.256 | 4.88 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7100 | 36.4 | 49.0 | 69.0 | 0.292 | 5.13 |
| Trae Young | WAS | PG/G/UTIL | 7500 | 35.5 | 47.25 | 65.0 | 0.325 | 4.73 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6700 | 35.0 | 46.75 | 66.25 | 0.155 | 5.23 |
| AJ Dybantsa | WAS | SF/PF/F/UTIL | 7300 | 34.5 | 46.25 | 64.25 | 0.243 | 4.73 |
| Isaiah Hartenstein | OKC | C/UTIL | 6300 | 32.9 | 44.5 | 62.75 | 0.295 | 5.23 |
| Kyshawn George | WAS | SG/G/UTIL | 7000 | 31.6 | 42.75 | 60.75 | 0.09 | 4.52 |
| Collin Murray-Boyles | TOR | PF/C/F/UTIL | 5400 | 31.0 | 42.25 | 60.25 | 0.149 | 5.74 |
| Aday Mara | OKC | PF/C/F/UTIL | 6500 | 30.4 | 41.5 | 58.5 | 0.262 | 4.68 |
| Daniss Jenkins | DET | PG/SG/G/UTIL | 5900 | 30.1 | 40.75 | 58.5 | 0.076 | 5.10 |

## Lineups

```
#1   $50000  mean  265.7  p90  314.0  p98  363.7  own  309%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Ja'Kobe Walter | PF: Yaxel Lendeborg | C: Collin Murray-Boyles | G: Jamal Shead | F: Gui Santos | UTIL: Charles Bassey
#2   $50000  mean  264.3  p90  312.9  p98  362.1  own  287%  PG: Cooper Flagg | SG: Caleb Martin | SF: Gui Santos | PF: Yaxel Lendeborg | C: Collin Murray-Boyles | G: Immanuel Quickley | F: Morez Johnson | UTIL: Charles Bassey
#3   $49900  mean  262.6  p90  309.3  p98  362.1  own  263%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Gui Santos | PF: Anthony Davis | C: Charles Bassey | G: Caleb Martin | F: Morez Johnson | UTIL: Paul Reed
#4   $50000  mean  264.5  p90  312.3  p98  360.6  own  295%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Collin Murray-Boyles | G: Jared McCain | F: Morez Johnson | UTIL: Paul Reed
#5   $50000  mean  262.3  p90  308.3  p98  359.1  own  276%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Gui Santos | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Brandon Williams | F: Collin Murray-Boyles | UTIL: Santi Aldama
#6   $49900  mean  262.8  p90  308.5  p98  358.5  own  260%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Allen Graves | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Caleb Martin | F: Collin Murray-Boyles | UTIL: Morez Johnson
#7   $50000  mean  266.4  p90  314.8  p98  358.1  own  305%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Gui Santos | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Caleb Martin | F: Collin Murray-Boyles | UTIL: Charles Bassey
#8   $50000  mean  262.0  p90  308.5  p98  345.4  own  255%  PG: Immanuel Quickley | SG: Brandin Podziemski | SF: RJ Barrett | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Jamal Shead | F: Collin Murray-Boyles | UTIL: Morez Johnson
#9   $50000  mean  259.4  p90  303.8  p98  335.9  own  233%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: RJ Barrett | PF: Yaxel Lendeborg | C: Morez Johnson | G: Jamal Shead | F: Ausar Thompson | UTIL: Gui Santos
#10  $49800  mean  257.1  p90  301.6  p98  334.9  own  221%  PG: Daniss Jenkins | SG: Jamal Shead | SF: RJ Barrett | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Ja'Kobe Walter | F: Ausar Thompson | UTIL: Charles Bassey
#11  $49900  mean  256.6  p90  300.3  p98  334.1  own  196%  PG: Daniss Jenkins | SG: Jamal Shead | SF: RJ Barrett | PF: Anthony Davis | C: Isaiah Hartenstein | G: Kevin Huerter | F: Ausar Thompson | UTIL: Morez Johnson
#12  $50000  mean  256.6  p90  302.2  p98  339.0  own  212%  PG: Daniss Jenkins | SG: Duncan Robinson | SF: RJ Barrett | PF: Anthony Davis | C: Charles Bassey | G: Jamal Shead | F: Ausar Thompson | UTIL: Paul Reed
#13  $49700  mean  254.8  p90  302.8  p98  346.6  own  203%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: RJ Barrett | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Jamal Shead | F: John Collins | UTIL: Paul Reed
#14  $50000  mean  254.3  p90  297.9  p98  331.3  own  183%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: RJ Barrett | PF: Anthony Davis | C: Charles Bassey | G: Kevin Huerter | F: Santi Aldama | UTIL: Paul Reed
#15  $50000  mean  248.7  p90  294.1  p98  329.9  own  146%  PG: Immanuel Quickley | SG: Daniss Jenkins | SF: Allen Graves | PF: Anthony Davis | C: Alexandre Sarr | G: Trae Young | F: John Collins | UTIL: Paul Reed
#16  $50000  mean  247.4  p90  289.1  p98  321.9  own  138%  PG: Shai Gilgeous-Alexander | SG: Kevin Huerter | SF: Ja'Kobe Walter | PF: Anthony Davis | C: Paul Reed | G: Immanuel Quickley | F: Santi Aldama | UTIL: Caleb Martin
#17  $50000  mean  244.4  p90  284.8  p98  313.9  own  119%  PG: Shai Gilgeous-Alexander | SG: Ja'Kobe Walter | SF: Kevin Huerter | PF: John Collins | C: Anthony Davis | G: Trae Young | F: Santi Aldama | UTIL: Allen Graves
#18  $50000  mean  240.6  p90  283.5  p98  314.9  own  108%  PG: Shai Gilgeous-Alexander | SG: Kevin Huerter | SF: AJ Dybantsa | PF: Aday Mara | C: Alexandre Sarr | G: Trae Young | F: John Collins | UTIL: Caleb Martin
#19  $49800  mean  240.4  p90  283.1  p98  311.7  own  113%  PG: Shai Gilgeous-Alexander | SG: Ja'Kobe Walter | SF: AJ Dybantsa | PF: Santi Aldama | C: Aday Mara | G: Trae Young | F: Allen Graves | UTIL: Alexandre Sarr
#20  $49900  mean  239.8  p90  284.0  p98  316.2  own  116%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: AJ Dybantsa | PF: John Collins | C: Alexandre Sarr | G: Trae Young | F: Ja'Kobe Walter | UTIL: Duncan Robinson
```

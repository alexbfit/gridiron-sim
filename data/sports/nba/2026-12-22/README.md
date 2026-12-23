# NBA 2026-12-22 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-22.csv` (72 rows, 2 games)
- Sources: odds api 2 games / 12 credits (28 players), kalshi (26 players)
- Projected: 46 players (0 full props, 29 partial, 17 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [book_unmatched] sportsbook line for 'ron holland' (DET@OKC) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| TOR@WAS | -4.0 | 218.5 |
| DET@OKC | -1.0 | 217.5 |
| DAL@GSW | 3.0 | 221.5 |

- Double-double check vs Kalshi: 26 players, mean |dP| 0.017

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 11100 | 58.5 | 74.25 | 97.75 | 0.541 | 5.27 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 49.3 | 62.75 | 83.75 | 0.129 | 4.74 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 8200 | 41.3 | 54.25 | 75.25 | 0.288 | 5.04 |
| Ausar Thompson | DET | SF/PF/F/UTIL | 7100 | 36.5 | 49.25 | 69.75 | 0.3 | 5.14 |
| Brandin Podziemski | GS | PG/SG/G/UTIL | 6700 | 35.0 | 46.75 | 65.5 | 0.149 | 5.22 |
| Isaiah Hartenstein | OKC | C/UTIL | 6300 | 33.3 | 45.0 | 63.25 | 0.302 | 5.28 |
| Aday Mara | OKC | PF/C/F/UTIL | 6500 | 31.0 | 42.25 | 59.5 | 0.273 | 4.77 |
| Daniss Jenkins | DET | PG/SG/G/UTIL | 5900 | 30.9 | 41.75 | 59.0 | 0.08 | 5.24 |
| Daniel Gafford | DAL | C/UTIL | 6400 | 27.5 | 38.0 | 54.0 | 0.159 | 4.30 |
| Charles Bassey | GS | C/UTIL | 5100 | 26.7 | 37.0 | 53.25 | 0.245 | 5.23 |
| Isaiah Joe | DET | SG/SF/F/G/UTIL | 5700 | 25.9 | 35.75 | 51.25 | 0.02 | 4.54 |
| Jared McCain | OKC | PG/SG/G/UTIL | 5300 | 25.5 | 34.75 | 50.75 | 0.012 | 4.80 |
| John Collins | DET | PF/C/F/UTIL | 5100 | 25.2 | 34.75 | 50.75 | 0.105 | 4.94 |
| Gui Santos | GS | SF/F/UTIL | 4300 | 23.9 | 33.25 | 50.25 | 0.051 | 5.56 |
| Brandon Williams | GS | PG/G/UTIL | 3600 | 23.5 | 32.75 | 48.5 | 0.022 | 6.54 |

## Lineups

```
#1   $49900  mean  261.4  p90  308.1  p98  375.3  own  343%  PG: Cooper Flagg | SG: Brandin Podziemski | SF: Zaccharie Risacher | PF: Yaxel Lendeborg | C: Charles Bassey | G: Daniss Jenkins | F: Gui Santos | UTIL: Morez Johnson
#2   $49700  mean  262.5  p90  310.8  p98  368.6  own  344%  PG: Shai Gilgeous-Alexander | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Santi Aldama | C: Charles Bassey | G: Brandon Williams | F: Gui Santos | UTIL: Morez Johnson
#3   $50000  mean  265.2  p90  313.2  p98  366.0  own  380%  PG: Brandon Williams | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Duncan Robinson | F: Gui Santos | UTIL: Charles Bassey
#4   $49900  mean  267.3  p90  318.0  p98  361.5  own  403%  PG: Daniss Jenkins | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Brandon Williams | F: Morez Johnson | UTIL: Charles Bassey
#5   $49900  mean  263.5  p90  311.7  p98  361.3  own  349%  PG: Brandon Williams | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Yaxel Lendeborg | C: Santi Aldama | G: Duncan Robinson | F: Ausar Thompson | UTIL: Morez Johnson
#6   $49900  mean  258.8  p90  306.3  p98  360.4  own  318%  PG: Brandon Williams | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Yaxel Lendeborg | C: John Collins | G: Isaiah Joe | F: Santi Aldama | UTIL: Charles Bassey
#7   $50000  mean  262.9  p90  309.8  p98  358.5  own  357%  PG: Daniss Jenkins | SG: Brandin Podziemski | SF: Cooper Flagg | PF: Yaxel Lendeborg | C: John Collins | G: Jared McCain | F: Morez Johnson | UTIL: Brandon Williams
#8   $50000  mean  260.5  p90  308.3  p98  347.3  own  343%  PG: Shai Gilgeous-Alexander | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Isaiah Hartenstein | G: Brandon Williams | F: Santi Aldama | UTIL: Morez Johnson
#9   $49800  mean  254.6  p90  301.9  p98  340.2  own  307%  PG: Shai Gilgeous-Alexander | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Yaxel Lendeborg | C: Charles Bassey | G: Duncan Robinson | F: Gui Santos | UTIL: Morez Johnson
#10  $49800  mean  252.1  p90  298.4  p98  359.5  own  289%  PG: Shai Gilgeous-Alexander | SG: Daniss Jenkins | SF: Gui Santos | PF: Ausar Thompson | C: Isaiah Hartenstein | G: Kevin Huerter | F: Aday Mara | UTIL: Charles Bassey
#11  $50000  mean  249.0  p90  295.3  p98  362.3  own  253%  PG: Shai Gilgeous-Alexander | SG: Daniss Jenkins | SF: Ausar Thompson | PF: Aday Mara | C: Isaiah Hartenstein | G: Duncan Robinson | F: John Collins | UTIL: Caleb Martin
#12  $50000  mean  248.0  p90  293.3  p98  351.2  own  246%  PG: Shai Gilgeous-Alexander | SG: Isaiah Joe | SF: Ausar Thompson | PF: Aday Mara | C: Isaiah Hartenstein | G: Jared McCain | F: Santi Aldama | UTIL: Gui Santos
#13  $49400  mean  239.1  p90  282.3  p98  337.7  own  215%  PG: Shai Gilgeous-Alexander | SG: Isaiah Joe | SF: Gui Santos | PF: Aday Mara | C: Daniel Gafford | G: Duncan Robinson | F: John Collins | UTIL: Isaiah Hartenstein
#14  $43300  mean  203.4  p90  242.4  p98  274.6  own  140%  PG: Jared McCain | SG: De'Anthony Melton | SF: Isaiah Joe | PF: Aday Mara | C: Daniel Gafford | G: Duncan Robinson | F: John Collins | UTIL: Santi Aldama
#15  $43100  mean  199.5  p90  237.0  p98  270.6  own  126%  PG: Jared McCain | SG: Isaiah Joe | SF: Kenrich Williams | PF: Aday Mara | C: Daniel Gafford | G: Zaccharie Risacher | F: John Collins | UTIL: Paul Reed
#16  $42100  mean  195.6  p90  231.7  p98  265.2  own  126%  PG: Jared McCain | SG: Duncan Robinson | SF: Isaiah Joe | PF: Aday Mara | C: Daniel Gafford | G: Zaccharie Risacher | F: Naji Marshall | UTIL: Kevin Huerter
#17  $39700  mean  189.2  p90  225.2  p98  253.1  own  128%  PG: Jared McCain | SG: Zaccharie Risacher | SF: Isaiah Joe | PF: John Collins | C: Daniel Gafford | G: Kevin Huerter | F: Santi Aldama | UTIL: Bennett Stirtz
#18  $40000  mean  180.4  p90  215.3  p98  240.0  own  101%  PG: Jared McCain | SG: De'Anthony Melton | SF: Kenrich Williams | PF: Naji Marshall | C: Daniel Gafford | G: Zaccharie Risacher | F: Kevin Huerter | UTIL: Paul Reed
#19  $37300  mean  168.8  p90  201.5  p98  224.2  own   90%  PG: De'Anthony Melton | SG: Bennett Stirtz | SF: Zaccharie Risacher | PF: Kenrich Williams | C: Daniel Gafford | G: Caleb Martin | F: Ronald Holland II | UTIL: Paul Reed
#20  $35200  mean  162.0  p90  192.8  p98  214.6  own   93%  PG: De'Anthony Melton | SG: Zaccharie Risacher | SF: Kenrich Williams | PF: Naji Marshall | C: Al Horford | G: Bennett Stirtz | F: Kevin Huerter | UTIL: Caleb Martin
```

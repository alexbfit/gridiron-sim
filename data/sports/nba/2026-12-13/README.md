# NBA 2026-12-13 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-13.csv` (140 rows, 4 games)
- Sources: odds api 4 games / 24 credits (55 players), kalshi (78 players)
- Projected: 88 players (0 full props, 56 partial, 32 fallback)
- Builder: rank p98, game stack 3, max exposure 1.0, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| BOS@BKN | 7.5 | 214.5 |
| TOR@OKC | -3.5 | 222.5 |
| DET@IND | -2.0 | 218.0 |
| HOU@CHI | 10.5 | 227.0 |
| LAC@SAS | -7.5 | 220.5 |
| NOP@SAC | 4.5 | 230.5 |

- Double-double check vs Kalshi: 46 players, mean |dP| 0.019

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Alperen Sengun | HOU | PF/C/F/UTIL | 10000 | 48.7 | 63.0 | 85.0 | 0.569 | 4.87 |
| Stephon Castle | SA | SG/G/UTIL | 8100 | 47.5 | 61.5 | 83.75 | 0.443 | 5.86 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 9200 | 44.4 | 57.5 | 77.75 | 0.274 | 4.82 |
| Domantas Sabonis | SAC | C/UTIL | 8600 | 41.4 | 54.25 | 75.0 | 0.617 | 4.81 |
| Zion Williamson | NO | PF/F/UTIL | 7900 | 40.1 | 52.5 | 71.75 | 0.149 | 5.07 |
| Brandon Ingram | LAC | SG/G/UTIL | 6900 | 37.1 | 49.0 | 68.5 | 0.158 | 5.38 |
| Ausar Thompson | DET | PF/F/UTIL | 7500 | 37.1 | 49.75 | 69.75 | 0.3 | 4.94 |
| Josh Giddey | CHI | PG/G/UTIL | 7300 | 36.3 | 48.75 | 69.25 | 0.357 | 4.97 |
| Kevin Durant | HOU | SF/F/UTIL | 7700 | 36.1 | 47.75 | 65.75 | 0.109 | 4.69 |
| Michael Porter Jr. | NO | SF/F/UTIL | 7600 | 35.3 | 47.0 | 64.75 | 0.174 | 4.65 |
| Pascal Siakam | IND | PF/F/UTIL | 7400 | 35.2 | 46.75 | 64.75 | 0.13 | 4.75 |
| Darius Garland | LAC | PG/G/UTIL | 7200 | 34.8 | 46.5 | 64.25 | 0.184 | 4.84 |
| Amen Thompson | HOU | PG/SG/G/UTIL | 7100 | 33.5 | 44.79 | 63.0 | 0.205 | 4.72 |
| Tyrese Haliburton | IND | PG/G/UTIL | 7800 | 32.8 | 44.0 | 62.5 | 0.185 | 4.20 |
| Ivica Zubac | IND | C/UTIL | 6200 | 32.0 | 43.25 | 61.0 | 0.442 | 5.16 |

## Lineups

```
#1   $50000  mean  275.5  p90  320.8  p98  373.4  own  348%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#2   $49800  mean  271.8  p90  321.3  p98  371.2  own  326%  PG: Darius Garland | SG: Stephon Castle | SF: Kevin Durant | PF: Devin Vassell | C: Alperen Sengun | G: Julian Champagnie | F: Maliq Brown | UTIL: Luke Kornet
#3   $49700  mean  276.5  p90  323.6  p98  369.1  own  368%  PG: Josh Giddey | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Ivica Zubac | G: Brandon Ingram | F: Devin Vassell | UTIL: Maliq Brown
#4   $49900  mean  272.5  p90  317.8  p98  365.4  own  342%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Ausar Thompson | C: Derik Queen | G: Brandon Ingram | F: Devin Vassell | UTIL: Maliq Brown
#5   $50000  mean  271.5  p90  320.9  p98  365.1  own  326%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: Ausar Thompson | C: Ivica Zubac | G: Brandon Ingram | F: Matas Buzelis | UTIL: Maliq Brown
#6   $49900  mean  269.2  p90  316.8  p98  364.9  own  312%  PG: Josh Giddey | SG: Stephon Castle | SF: Isaiah Joe | PF: Devin Vassell | C: John Collins | G: Darius Garland | F: Maliq Brown | UTIL: Brandon Ingram
#7   $49800  mean  272.7  p90  320.0  p98  363.3  own  344%  PG: Daniss Jenkins | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Alperen Sengun | G: Brandon Ingram | F: Maliq Brown | UTIL: Jalen Green
#8   $49900  mean  268.2  p90  315.2  p98  363.1  own  315%  PG: Josh Giddey | SG: Stephon Castle | SF: Kevin Durant | PF: Maliq Brown | C: Derik Queen | G: Darius Garland | F: Julian Champagnie | UTIL: Brandon Ingram
#9   $50000  mean  270.3  p90  316.0  p98  363.0  own  326%  PG: Amen Thompson | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Andrew Nembhard
#10  $50000  mean  268.9  p90  314.8  p98  362.6  own  309%  PG: Darius Garland | SG: Stephon Castle | SF: Tari Eason | PF: Devin Vassell | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Ivica Zubac
#11  $50000  mean  274.7  p90  321.8  p98  362.5  own  344%  PG: Josh Giddey | SG: Stephon Castle | SF: Isaiah Joe | PF: Alperen Sengun | C: Luke Kornet | G: Brandon Ingram | F: Julian Champagnie | UTIL: Maliq Brown
#12  $50000  mean  269.1  p90  317.9  p98  362.4  own  318%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: John Collins | C: Alperen Sengun | G: Brandon Ingram | F: Tari Eason | UTIL: Maliq Brown
#13  $49800  mean  268.3  p90  314.8  p98  360.9  own  306%  PG: Darius Garland | SG: Stephon Castle | SF: Michael Porter Jr. | PF: Pascal Siakam | C: Ivica Zubac | G: Julian Champagnie | F: Devin Vassell | UTIL: Maliq Brown
#14  $49900  mean  266.9  p90  314.3  p98  360.3  own  302%  PG: Josh Giddey | SG: Stephon Castle | SF: Julian Champagnie | PF: Ausar Thompson | C: Luke Kornet | G: Brandon Ingram | F: Devin Vassell | UTIL: Daniss Jenkins
#15  $49900  mean  270.2  p90  320.7  p98  360.3  own  318%  PG: Daniss Jenkins | SG: Stephon Castle | SF: Isaiah Joe | PF: Ausar Thompson | C: Ivica Zubac | G: Brandon Ingram | F: Devin Vassell | UTIL: Maliq Brown
#16  $50000  mean  274.1  p90  319.0  p98  359.7  own  332%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Domantas Sabonis | G: Josh Giddey | F: Maliq Brown | UTIL: Luke Kornet
#17  $50000  mean  268.4  p90  314.5  p98  359.0  own  319%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Rui Hachimura | C: Ivica Zubac | G: Brandon Ingram | F: Maliq Brown | UTIL: Daniss Jenkins
#18  $50000  mean  272.3  p90  317.4  p98  358.9  own  329%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Pascal Siakam | C: Luke Kornet | G: Amen Thompson | F: Maliq Brown | UTIL: Brandon Ingram
#19  $49900  mean  270.9  p90  316.1  p98  358.8  own  316%  PG: Darius Garland | SG: Stephon Castle | SF: Duncan Robinson | PF: Alperen Sengun | C: Ivica Zubac | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#20  $50000  mean  273.2  p90  317.9  p98  358.7  own  329%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Michael Porter Jr. | PF: Devin Vassell | C: Ivica Zubac | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
```

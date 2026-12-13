# NBA 2026-12-13 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-13.csv` (140 rows, 4 games)
- Sources: odds api 4 games / 24 credits (54 players), kalshi (73 players)
- Projected: 88 players (0 full props, 56 partial, 32 fallback)
- Builder: rank mean, game stack 3, max exposure 1.0, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| BOS@BKN | 8.5 | 212.5 |
| TOR@OKC | -4.5 | 223.5 |
| DET@IND | -1.5 | 218.0 |
| HOU@CHI | 10.5 | 226.5 |
| LAC@SAS | -6.5 | 222.5 |
| NOP@SAC | 3.5 | 231.0 |

- Double-double check vs Kalshi: 31 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12000 | 56.5 | 71.25 | 94.25 | 0.624 | 4.71 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 10000 | 48.8 | 63.25 | 84.75 | 0.581 | 4.88 |
| Stephon Castle | SA | SG/G/UTIL | 8100 | 46.7 | 60.75 | 82.0 | 0.397 | 5.77 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 9200 | 45.4 | 58.75 | 79.25 | 0.304 | 4.93 |
| Domantas Sabonis | SAC | C/UTIL | 8600 | 41.8 | 55.25 | 75.75 | 0.616 | 4.86 |
| Zion Williamson | NO | PF/F/UTIL | 7900 | 39.6 | 52.0 | 71.0 | 0.151 | 5.02 |
| Brandon Ingram | LAC | SG/G/UTIL | 6900 | 38.0 | 50.0 | 69.5 | 0.169 | 5.50 |
| Josh Giddey | CHI | PG/G/UTIL | 7300 | 36.5 | 49.25 | 68.75 | 0.375 | 5.00 |
| Kevin Durant | HOU | SF/F/UTIL | 7700 | 36.4 | 48.0 | 67.0 | 0.113 | 4.72 |
| Darius Garland | LAC | PG/G/UTIL | 7200 | 36.1 | 48.0 | 66.5 | 0.229 | 5.02 |
| Pascal Siakam | IND | PF/F/UTIL | 7400 | 34.9 | 46.25 | 65.25 | 0.129 | 4.71 |
| Michael Porter Jr. | NO | SF/F/UTIL | 7600 | 34.8 | 46.25 | 63.75 | 0.162 | 4.57 |
| Ausar Thompson | DET | PF/F/UTIL | 7500 | 33.8 | 45.75 | 65.25 | 0.316 | 4.50 |
| Amen Thompson | HOU | PG/SG/G/UTIL | 7100 | 33.1 | 44.25 | 62.25 | 0.199 | 4.66 |
| Tyrese Haliburton | IND | PG/G/UTIL | 7800 | 32.8 | 44.25 | 62.0 | 0.216 | 4.20 |

## Lineups

```
#1   $49800  mean  278.4  p90  325.6  p98  366.5  own  352%  PG: Josh Giddey | SG: Stephon Castle | SF: Julian Champagnie | PF: Alperen Sengun | C: Ivica Zubac | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#2   $50000  mean  278.2  p90  323.7  p98  377.3  own  351%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#3   $50000  mean  275.5  p90  318.5  p98  354.1  own  342%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Ivica Zubac | G: Brandon Ingram | F: Obi Toppin | UTIL: Maliq Brown
#4   $50000  mean  275.0  p90  319.7  p98  358.3  own  323%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Domantas Sabonis | G: Josh Giddey | F: Maliq Brown | UTIL: Luke Kornet
#5   $50000  mean  274.5  p90  320.4  p98  360.3  own  330%  PG: Josh Giddey | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Ivica Zubac | G: Darius Garland | F: Devin Vassell | UTIL: Maliq Brown
#6   $50000  mean  274.0  p90  319.2  p98  360.7  own  332%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: Pascal Siakam | C: Luke Kornet | G: Amen Thompson | F: Maliq Brown | UTIL: Brandon Ingram
#7   $50000  mean  273.2  p90  322.1  p98  375.5  own  334%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Alperen Sengun | G: Brandon Ingram | F: Tari Eason | UTIL: Maliq Brown
#8   $49900  mean  273.0  p90  318.0  p98  355.4  own  320%  PG: Josh Giddey | SG: Stephon Castle | SF: Kevin Durant | PF: Zion Williamson | C: Luke Kornet | G: Brandon Ingram | F: Devin Vassell | UTIL: Maliq Brown
#9   $50000  mean  273.0  p90  316.9  p98  353.9  own  314%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Michael Porter Jr. | PF: Devin Vassell | C: Ivica Zubac | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#10  $49700  mean  272.9  p90  317.4  p98  356.8  own  320%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Kevin Durant | PF: Maliq Brown | C: Ivica Zubac | G: Darius Garland | F: Julian Champagnie | UTIL: Luke Kornet
#11  $49900  mean  272.6  p90  321.1  p98  375.7  own  323%  PG: Jalen Green | SG: Stephon Castle | SF: Isaiah Joe | PF: Maliq Brown | C: Victor Wembanyama | G: Brandon Ingram | F: Julian Champagnie | UTIL: Luke Kornet
#12  $50000  mean  272.5  p90  321.6  p98  367.5  own  327%  PG: Darius Garland | SG: Stephon Castle | SF: Isaiah Joe | PF: Pascal Siakam | C: Ivica Zubac | G: Brandon Ingram | F: Julian Champagnie | UTIL: Maliq Brown
#13  $50000  mean  272.1  p90  316.6  p98  355.2  own  321%  PG: Josh Giddey | SG: Stephon Castle | SF: Kevin Durant | PF: Maliq Brown | C: Domantas Sabonis | G: Brandon Ingram | F: Julian Champagnie | UTIL: Tolu Smith
#14  $49800  mean  272.0  p90  317.1  p98  359.7  own  331%  PG: Jeremiah Fears | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Ivica Zubac
#15  $49600  mean  271.8  p90  317.4  p98  357.7  own  331%  PG: Jalen Green | SG: Stephon Castle | SF: Julian Champagnie | PF: Zion Williamson | C: Alperen Sengun | G: Brandon Ingram | F: Maliq Brown | UTIL: Isaiah Jackson
#16  $49900  mean  271.7  p90  317.4  p98  353.4  own  328%  PG: Josh Giddey | SG: Stephon Castle | SF: Isaiah Joe | PF: Zion Williamson | C: John Collins | G: Brandon Ingram | F: Julian Champagnie | UTIL: Maliq Brown
#17  $50000  mean  271.6  p90  318.2  p98  359.5  own  301%  PG: Darius Garland | SG: Stephon Castle | SF: Kevin Durant | PF: Alperen Sengun | C: Tolu Smith | G: Brandon Ingram | F: Maliq Brown | UTIL: Luke Kornet
#18  $49800  mean  271.4  p90  317.1  p98  357.2  own  319%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Julian Champagnie | PF: John Collins | C: Domantas Sabonis | G: Brandon Ingram | F: Maliq Brown | UTIL: Isaiah Jackson
#19  $50000  mean  270.8  p90  320.8  p98  378.9  own  306%  PG: Darius Garland | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Victor Wembanyama | G: De'Andre Hunter | F: Maliq Brown | UTIL: Luke Kornet
#20  $50000  mean  270.7  p90  312.0  p98  340.5  own  290%  PG: Darius Acuff Jr. | SG: Stephon Castle | SF: Aaron Nesmith | PF: Zion Williamson | C: Ivica Zubac | G: Josh Giddey | F: Maliq Brown | UTIL: Luke Kornet
```

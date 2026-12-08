# NBA 2026-12-08 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-08.csv` (71 rows, 2 games)
- Sources: odds api 1 games / 8 credits (17 players), kalshi (29 players)
- Projected: 30 players (0 full props, 30 partial, 0 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims

- Double-double check vs Kalshi: 25 players, mean |dP| 0.02

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 11800 | 62.7 | 78.25 | 101.5 | 0.754 | 5.31 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10000 | 50.5 | 65.0 | 87.0 | 0.42 | 5.05 |
| Jalen Johnson | ATL | PF/F/UTIL | 8700 | 46.6 | 60.5 | 82.25 | 0.55 | 5.36 |
| Stephon Castle | SA | SG/G/UTIL | 8000 | 36.8 | 49.0 | 69.25 | 0.244 | 4.59 |
| Cam Spencer | MEM | PG/SG/G/UTIL | 5600 | 35.5 | 47.25 | 66.0 | 0.245 | 6.33 |
| Paul George | BOS | SF/PF/F/UTIL | 7500 | 35.4 | 47.0 | 65.5 | 0.107 | 4.72 |
| Dylan Harper | SA | PG/SF/F/G/UTIL | 7000 | 34.4 | 45.75 | 63.5 | 0.108 | 4.91 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 7100 | 34.1 | 46.0 | 66.0 | 0.224 | 4.81 |
| De'Aaron Fox | SA | PG/G/UTIL | 6000 | 30.3 | 41.25 | 59.0 | 0.126 | 5.05 |
| Nickeil Alexander-Walker | ATL | PG/SG/G/UTIL | 6600 | 30.1 | 40.5 | 57.0 | 0.018 | 4.57 |
| Onyeka Okongwu | ATL | C/UTIL | 6300 | 29.2 | 40.0 | 56.75 | 0.197 | 4.64 |
| Derrick White | BOS | PG/SG/G/UTIL | 5700 | 28.6 | 39.25 | 56.75 | 0.072 | 5.02 |
| Payton Pritchard | BOS | PG/SG/G/UTIL | 5000 | 26.6 | 36.5 | 53.0 | 0.055 | 5.32 |
| Aaron Wiggins | ATL | PG/SF/F/G/UTIL | 4500 | 25.2 | 35.0 | 51.0 | 0.029 | 5.61 |
| Neemias Queta | BOS | C/UTIL | 4800 | 25.1 | 35.0 | 51.0 | 0.159 | 5.23 |

## Lineups

```
#1   $50000  mean  268.2  p90  308.2  PG: Cam Spencer | SG: Derrick White | SF: Aaron Wiggins | PF: Jalen Johnson | C: Victor Wembanyama | G: Payton Pritchard | F: Isaiah Stewart | UTIL: Zach Edey
#2   $49900  mean  264.5  p90  305.1  PG: De'Aaron Fox | SG: Derrick White | SF: Jayson Tatum | PF: Jalen Johnson | C: Neemias Queta | G: Cam Spencer | F: Aaron Wiggins | UTIL: Zach Edey
#3   $50000  mean  266.6  p90  306.7  PG: De'Aaron Fox | SG: Cam Spencer | SF: Aaron Wiggins | PF: Jalen Johnson | C: Victor Wembanyama | G: Payton Pritchard | F: Corey Kispert | UTIL: Neemias Queta
#4   $49900  mean  264.7  p90  304.6  PG: Payton Pritchard | SG: Cam Spencer | SF: Jaylen Wells | PF: Jayson Tatum | C: Victor Wembanyama | G: Aaron Wiggins | F: Isaiah Stewart | UTIL: Neemias Queta
#5   $50000  mean  264.6  p90  304.8  PG: Payton Pritchard | SG: Cam Spencer | SF: Dylan Harper | PF: Jayson Tatum | C: Neemias Queta | G: Aaron Wiggins | F: Jalen Johnson | UTIL: Kingston Flemings
#6   $49900  mean  261.2  p90  301.5  PG: De'Aaron Fox | SG: Derrick White | SF: Dyson Daniels | PF: Jalen Johnson | C: Neemias Queta | G: Cam Spencer | F: Dylan Harper | UTIL: Payton Pritchard
#7   $49600  mean  263.4  p90  302.9  PG: Cam Spencer | SG: Derrick White | SF: Aaron Wiggins | PF: Jalen Johnson | C: Victor Wembanyama | G: Kingston Flemings | F: Jaylen Wells | UTIL: Neemias Queta
#8   $50000  mean  257.4  p90  296.6  PG: Dylan Harper | SG: Payton Pritchard | SF: Aaron Wiggins | PF: Jalen Johnson | C: Victor Wembanyama | G: Keldon Johnson | F: Isaiah Stewart | UTIL: Neemias Queta
#9   $50000  mean  252.7  p90  292.3  PG: De'Aaron Fox | SG: Payton Pritchard | SF: Jayson Tatum | PF: Isaiah Stewart | C: Victor Wembanyama | G: Kingston Flemings | F: Jaylen Wells | UTIL: Zach Edey
#10  $49900  mean  248.0  p90  286.7  PG: De'Aaron Fox | SG: Dyson Daniels | SF: Dylan Harper | PF: Isaiah Stewart | C: Victor Wembanyama | G: Derrick White | F: Taylor Hendricks | UTIL: Kingston Flemings
#11  $50000  mean  245.5  p90  285.5  PG: Dylan Harper | SG: Dyson Daniels | SF: Jayson Tatum | PF: Devin Vassell | C: Zach Edey | G: De'Aaron Fox | F: Isaiah Stewart | UTIL: Derrick White
#12  $50000  mean  243.4  p90  281.6  PG: De'Aaron Fox | SG: Stephon Castle | SF: Jayson Tatum | PF: Paul George | C: Zach Edey | G: Derrick White | F: Jaylen Wells | UTIL: Isaiah Stewart
#13  $49900  mean  239.5  p90  278.1  PG: Dylan Harper | SG: Dyson Daniels | SF: Paul George | PF: Jayson Tatum | C: Zach Edey | G: Kingston Flemings | F: Devin Vassell | UTIL: Taylor Hendricks
#14  $49900  mean  234.3  p90  271.5  PG: Dylan Harper | SG: Stephon Castle | SF: Dyson Daniels | PF: Paul George | C: Onyeka Okongwu | G: Kingston Flemings | F: Devin Vassell | UTIL: Jaylen Wells
#15  $49800  mean  231.1  p90  268.5  PG: Nickeil Alexander-Walker | SG: Stephon Castle | SF: Paul George | PF: Devin Vassell | C: Onyeka Okongwu | G: Dyson Daniels | F: Kris Murray | UTIL: Zach Edey
#16  $48400  mean  222.3  p90  258.4  PG: Nickeil Alexander-Walker | SG: Stephon Castle | SF: Paul George | PF: Julian Champagnie | C: Onyeka Okongwu | G: Dyson Daniels | F: Taylor Hendricks | UTIL: Kingston Flemings
#17  $46800  mean  210.7  p90  246.2  PG: Nickeil Alexander-Walker | SG: Stephon Castle | SF: Paul George | PF: Devin Vassell | C: Onyeka Okongwu | G: Keldon Johnson | F: Julian Champagnie | UTIL: Jaylen Wells
#18  $45100  mean  204.4  p90  239.0  PG: Nickeil Alexander-Walker | SG: Stephon Castle | SF: Paul George | PF: Devin Vassell | C: Onyeka Okongwu | G: Corey Kispert | F: Taylor Hendricks | UTIL: Mitchell Robinson
#19  $42700  mean  186.6  p90  219.7  PG: Nickeil Alexander-Walker | SG: Stephon Castle | SF: Taylor Hendricks | PF: Devin Vassell | C: Onyeka Okongwu | G: Jordan Walsh | F: Julian Champagnie | UTIL: Kris Murray
#20  $37400  mean  163.4  p90  193.3  PG: Nickeil Alexander-Walker | SG: Keldon Johnson | SF: Jaylen Wells | PF: Julian Champagnie | C: Onyeka Okongwu | G: Corey Kispert | F: Kris Murray | UTIL: Taylor Hendricks
```

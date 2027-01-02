# NBA 2027-01-01 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2027-01-01.csv` (70 rows, 2 games)
- Sources: odds api 2 games / 12 credits (27 players), kalshi (26 players)
- Projected: 48 players (0 full props, 27 partial, 21 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [vs_last10] Naji Marshall projected 29.1 vs last-10 DK avg 17.1 (props_partial)

## Game lines

| game | home spread | total |
|---|---|---|
| ORL@DET | -6.5 | 212.5 |
| LAC@TOR | -9.5 | 219.75 |
| PHI@MIL | 11.5 | 229.5 |
| DAL@HOU | -13.5 | 219.5 |
| BOS@UTA | 8.5 | 223.5 |

- Double-double check vs Kalshi: 26 players, mean |dP| 0.02

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Alperen Sengun | HOU | PF/C/F/UTIL | 10200 | 47.9 | 62.0 | 84.0 | 0.519 | 4.70 |
| Paul George | BOS | SF/PF/F/UTIL | 7300 | 42.2 | 55.0 | 75.25 | 0.148 | 5.79 |
| Keyonte George | UTA | PG/G/UTIL | 7800 | 37.9 | 50.25 | 69.25 | 0.277 | 4.85 |
| Derrick White | BOS | PG/G/UTIL | 6000 | 35.9 | 47.75 | 67.0 | 0.162 | 5.99 |
| Kevin Durant | HOU | SF/F/UTIL | 8200 | 34.7 | 46.0 | 64.25 | 0.067 | 4.24 |
| Lauri Markkanen | UTA | SF/PF/F/UTIL | 7000 | 34.6 | 46.0 | 63.75 | 0.179 | 4.94 |
| Payton Pritchard | BOS | PG/SG/G/UTIL | 5800 | 34.5 | 46.0 | 64.0 | 0.117 | 5.95 |
| Amen Thompson | HOU | PG/SG/G/UTIL | 7600 | 33.1 | 44.5 | 63.5 | 0.207 | 4.36 |
| Neemias Queta | BOS | C/UTIL | 5300 | 31.1 | 42.25 | 59.5 | 0.306 | 5.86 |
| Santi Aldama | DAL | PF/C/F/UTIL | 4700 | 29.4 | 40.0 | 57.25 | 0.123 | 6.26 |
| Morez Johnson | DAL | PF/C/F/UTIL | 5300 | 29.1 | 39.75 | 57.25 | 0.228 | 5.50 |
| Naji Marshall | DAL | SF/PF/F/UTIL | 4500 | 29.1 | 39.5 | 57.0 | 0.05 | 6.47 |
| Jabari Smith Jr. | HOU | SF/PF/F/UTIL | 6400 | 26.7 | 37.0 | 52.5 | 0.11 | 4.17 |
| Fred VanVleet | HOU | PG/G/UTIL | 5700 | 25.2 | 35.0 | 51.5 | 0.055 | 4.41 |
| Zaccharie Risacher | DAL | SG/SF/F/G/UTIL | 5100 | 24.7 | 34.25 | 50.25 | 0.053 | 4.84 |

## Lineups

```
#1   $49600  mean  270.8  p90  319.6  p98  378.5  own  399%  PG: Keyonte George | SG: Payton Pritchard | SF: Paul George | PF: Lauri Markkanen | C: Neemias Queta | G: Derrick White | F: Santi Aldama | UTIL: Fred VanVleet
#2   $50000  mean  275.9  p90  325.0  p98  375.4  own  396%  PG: Derrick White | SG: Payton Pritchard | SF: Paul George | PF: Lauri Markkanen | C: Alperen Sengun | G: Cam Thomas | F: Naji Marshall | UTIL: Neemias Queta
#3   $50000  mean  260.4  p90  308.9  p98  370.9  own  308%  PG: Keyonte George | SG: Amen Thompson | SF: Paul George | PF: Lauri Markkanen | C: Neemias Queta | G: Derrick White | F: Brice Sensabaugh | UTIL: Mitchell Robinson
#4   $49600  mean  273.0  p90  323.4  p98  369.3  own  403%  PG: Keyonte George | SG: Amen Thompson | SF: Paul George | PF: Morez Johnson | C: Neemias Queta | G: Derrick White | F: Naji Marshall | UTIL: Payton Pritchard
#5   $49900  mean  263.4  p90  311.2  p98  368.7  own  346%  PG: Keyonte George | SG: Payton Pritchard | SF: Paul George | PF: Lauri Markkanen | C: Jaren Jackson Jr. | G: Derrick White | F: Jabari Smith Jr. | UTIL: Naji Marshall
#6   $49000  mean  258.8  p90  305.7  p98  367.4  own  322%  PG: Keyonte George | SG: Payton Pritchard | SF: Paul George | PF: Lauri Markkanen | C: Morez Johnson | G: Derrick White | F: Tari Eason | UTIL: Baylor Scheierman
#7   $49500  mean  269.1  p90  317.9  p98  367.2  own  358%  PG: Derrick White | SG: Payton Pritchard | SF: Paul George | PF: Lauri Markkanen | C: Alperen Sengun | G: Baylor Scheierman | F: Santi Aldama | UTIL: Mitchell Robinson
#8   $50000  mean  265.0  p90  313.3  p98  352.1  own  336%  PG: Keyonte George | SG: Payton Pritchard | SF: Lauri Markkanen | PF: Alperen Sengun | C: Neemias Queta | G: Cam Thomas | F: Morez Johnson | UTIL: Santi Aldama
#9   $49800  mean  259.9  p90  307.6  p98  354.6  own  319%  PG: Keyonte George | SG: Amen Thompson | SF: Naji Marshall | PF: Alperen Sengun | C: Neemias Queta | G: Baylor Scheierman | F: Morez Johnson | UTIL: Santi Aldama
#10  $50000  mean  250.9  p90  296.0  p98  360.4  own  279%  PG: Amen Thompson | SG: Max Christie | SF: Kevin Durant | PF: Alperen Sengun | C: Neemias Queta | G: Fred VanVleet | F: Santi Aldama | UTIL: Naji Marshall
#11  $49500  mean  248.6  p90  293.2  p98  366.6  own  259%  PG: Amen Thompson | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Morez Johnson | C: Alperen Sengun | G: Cam Thomas | F: Santi Aldama | UTIL: Naji Marshall
#12  $50000  mean  243.7  p90  288.0  p98  348.1  own  210%  PG: Amen Thompson | SG: Baylor Scheierman | SF: Kevin Durant | PF: Alperen Sengun | C: Morez Johnson | G: Fred VanVleet | F: Naji Marshall | UTIL: Mitchell Robinson
#13  $47900  mean  226.2  p90  268.1  p98  328.1  own  189%  PG: Amen Thompson | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Morez Johnson | G: Fred VanVleet | F: Brice Sensabaugh | UTIL: Santi Aldama
#14  $45200  mean  201.4  p90  240.3  p98  269.5  own  110%  PG: Fred VanVleet | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Jaren Jackson Jr. | G: Baylor Scheierman | F: Tari Eason | UTIL: Brice Sensabaugh
#15  $43300  mean  198.5  p90  236.3  p98  268.1  own  124%  PG: Fred VanVleet | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Mitchell Robinson | G: Caleb Martin | F: Brice Sensabaugh | UTIL: Cam Thomas
#16  $42500  mean  196.0  p90  232.4  p98  261.5  own  122%  PG: Fred VanVleet | SG: Zaccharie Risacher | SF: Kevin Durant | PF: Jabari Smith Jr. | C: Jaren Jackson Jr. | G: Marcus Smart | F: Max Christie | UTIL: Mitchell Robinson
#17  $37700  mean  182.4  p90  218.9  p98  248.7  own  133%  PG: Cam Thomas | SG: Zaccharie Risacher | SF: Baylor Scheierman | PF: Jabari Smith Jr. | C: Jaren Jackson Jr. | G: Max Christie | F: Brice Sensabaugh | UTIL: Mitchell Robinson
#18  $40100  mean  182.4  p90  216.2  p98  241.7  own  109%  PG: Marcus Smart | SG: Zaccharie Risacher | SF: Jabari Smith Jr. | PF: Tari Eason | C: Jaren Jackson Jr. | G: Caleb Martin | F: Brice Sensabaugh | UTIL: Mitchell Robinson
#19  $35900  mean  171.5  p90  205.6  p98  231.6  own  125%  PG: Cam Thomas | SG: Caleb Martin | SF: Tari Eason | PF: Brice Sensabaugh | C: Jaren Jackson Jr. | G: Baylor Scheierman | F: Max Christie | UTIL: Sam Hauser
#20  $35700  mean  162.5  p90  193.8  p98  215.6  own   91%  PG: Reed Sheppard | SG: Caleb Martin | SF: Tari Eason | PF: Jaren Jackson Jr. | C: Mo Bamba | G: Marcus Smart | F: Max Christie | UTIL: Cam Thomas
```

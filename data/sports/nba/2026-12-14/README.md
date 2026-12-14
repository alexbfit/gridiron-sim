# NBA 2026-12-14 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-14.csv` (281 rows, 8 games)
- Sources: odds api 8 games / 48 credits (96 players), kalshi (92 players)
- Projected: 178 players (0 full props, 97 partial, 81 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| BKN@DET | -8.5 | 212.5 |
| TOR@CHA | 1.5 | 210.5 |
| PHI@ORL | 2.5 | 210.5 |
| WAS@BOS | -10.5 | 213.5 |
| MIA@CHI | 7.5 | 234.75 |
| MIL@DAL | -7.5 | 231.5 |
| GSW@MEM | 1.25 | 223.5 |
| NYK@HOU | -4.25 | 212.5 |
| ATL@PHX | -2.5 | 222.5 |
| MIN@UTA | 4.5 | 224.5 |
| NOP@LAL | -6.5 | 228.25 |

- Double-double check vs Kalshi: 47 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 58.6 | 73.75 | 97.0 | 0.755 | 5.32 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 9700 | 53.8 | 68.75 | 91.75 | 0.435 | 5.55 |
| Karl-Anthony Towns | NY | C/UTIL | 8800 | 50.5 | 64.75 | 86.0 | 0.707 | 5.74 |
| Scottie Barnes | TOR | PG/SF/F/G/UTIL | 9900 | 47.1 | 60.75 | 82.25 | 0.28 | 4.76 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9500 | 44.8 | 58.75 | 80.5 | 0.502 | 4.71 |
| Joel Embiid | PHI | C/UTIL | 8500 | 44.7 | 58.25 | 78.75 | 0.441 | 5.26 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9100 | 42.2 | 55.0 | 74.25 | 0.571 | 4.64 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 42.0 | 54.75 | 73.75 | 0.182 | 4.88 |
| Bam Adebayo | MIA | C/UTIL | 8000 | 41.7 | 54.5 | 74.0 | 0.41 | 5.21 |
| Stephen Curry | GS | PG/G/UTIL | 8100 | 38.9 | 50.75 | 70.25 | 0.056 | 4.81 |
| Cedric Coward | MEM | SG/G/UTIL | 7200 | 38.8 | 51.0 | 71.5 | 0.27 | 5.38 |
| Tyler Herro | MIL | PG/SG/G/UTIL | 7500 | 38.5 | 50.5 | 70.5 | 0.133 | 5.13 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8300 | 38.4 | 50.25 | 69.0 | 0.08 | 4.63 |
| Paul George | BOS | SF/PF/F/UTIL | 7700 | 38.3 | 50.5 | 70.25 | 0.131 | 4.98 |
| Yaxel Lendeborg | GS | SF/PF/F/UTIL | 8200 | 38.1 | 50.5 | 69.75 | 0.273 | 4.65 |

## Lineups

```
#1   $50000  mean  295.3  p90  340.8  p98  371.5  own  267%  PG: Cam Spencer | SG: Coby White | SF: Cooper Flagg | PF: PJ Washington | C: Karl-Anthony Towns | G: Payton Pritchard | F: Naji Marshall | UTIL: Andrew Wiggins
#2   $49900  mean  289.6  p90  335.7  p98  369.0  own  238%  PG: Derrick White | SG: Cam Spencer | SF: Cooper Flagg | PF: PJ Washington | C: Bam Adebayo | G: Payton Pritchard | F: Andrew Wiggins | UTIL: Daniel Gafford
#3   $49900  mean  291.5  p90  336.0  p98  368.9  own  240%  PG: Cooper Flagg | SG: Cedric Coward | SF: Andrew Wiggins | PF: PJ Washington | C: Karl-Anthony Towns | G: Payton Pritchard | F: Javonte Green | UTIL: Daniel Gafford
#4   $49600  mean  292.9  p90  337.3  p98  368.0  own  265%  PG: Cooper Flagg | SG: Cam Spencer | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: Daniel Gafford | G: Payton Pritchard | F: Javonte Green | UTIL: Andrew Wiggins
#5   $49200  mean  293.2  p90  337.0  p98  367.9  own  275%  PG: Derrick White | SG: Cam Spencer | SF: Cooper Flagg | PF: Javonte Green | C: Karl-Anthony Towns | G: Payton Pritchard | F: Andrew Wiggins | UTIL: Neemias Queta
#6   $49600  mean  290.1  p90  335.9  p98  367.5  own  250%  PG: Cooper Flagg | SG: Coby White | SF: Jaime Jaquez Jr. | PF: Javonte Green | C: Karl-Anthony Towns | G: Cam Spencer | F: Andrew Wiggins | UTIL: Daniel Gafford
#7   $49700  mean  285.8  p90  329.7  p98  366.3  own  234%  PG: Derrick White | SG: Cam Spencer | SF: Cooper Flagg | PF: PJ Washington | C: Karl-Anthony Towns | G: Kevin Porter Jr. | F: Jaime Jaquez Jr. | UTIL: Andrew Wiggins
#8   $49800  mean  284.0  p90  326.8  p98  358.5  own  208%  PG: Derrick White | SG: Cam Spencer | SF: AJ Dybantsa | PF: Javonte Green | C: Karl-Anthony Towns | G: Payton Pritchard | F: Naji Marshall | UTIL: Joel Embiid
#9   $49800  mean  280.9  p90  324.9  p98  355.7  own  185%  PG: Coby White | SG: Cedric Coward | SF: Paul George | PF: Javonte Green | C: Karl-Anthony Towns | G: Derrick White | F: Naji Marshall | UTIL: Payton Pritchard
#10  $49500  mean  275.0  p90  317.5  p98  347.0  own  157%  PG: Coby White | SG: Cedric Coward | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: PJ Washington | G: Derrick White | F: Javonte Green | UTIL: Daniel Gafford
#11  $50000  mean  269.9  p90  311.8  p98  338.7  own  128%  PG: Derrick White | SG: Isaiah Joe | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: Joel Embiid | G: Marcus Smart | F: PJ Washington | UTIL: Daniel Gafford
#12  $49900  mean  268.0  p90  311.5  p98  344.1  own  114%  PG: Tyler Herro | SG: Cedric Coward | SF: Mikal Bridges | PF: PJ Washington | C: Joel Embiid | G: Coby White | F: Naji Marshall | UTIL: Daniel Gafford
#13  $50000  mean  263.6  p90  303.6  p98  331.7  own  109%  PG: Coby White | SG: Kevin Porter Jr. | SF: Isaiah Joe | PF: Giannis Antetokounmpo | C: Joel Embiid | G: Marcus Smart | F: Jaime Jaquez Jr. | UTIL: Goga Bitadze
#14  $50000  mean  262.0  p90  302.0  p98  328.0  own   95%  PG: Coby White | SG: Cedric Coward | SF: Desmond Bane | PF: Ausar Thompson | C: Joel Embiid | G: Kevin Porter Jr. | F: Mikal Bridges | UTIL: Marcus Smart
#15  $49800  mean  262.0  p90  302.2  p98  329.1  own  109%  PG: Kevin Porter Jr. | SG: Cedric Coward | SF: Mikal Bridges | PF: Giannis Antetokounmpo | C: Joel Embiid | G: Marcus Smart | F: Duncan Robinson | UTIL: Goga Bitadze
#16  $49800  mean  261.7  p90  303.6  p98  330.9  own  105%  PG: Anthony Black | SG: Cedric Coward | SF: Desmond Bane | PF: Giannis Antetokounmpo | C: Neemias Queta | G: Marcus Smart | F: Mikal Bridges | UTIL: Goga Bitadze
#17  $49800  mean  260.6  p90  299.8  p98  329.7  own   99%  PG: Anthony Black | SG: Kevin Porter Jr. | SF: Isaiah Joe | PF: Giannis Antetokounmpo | C: Joel Embiid | G: Marcus Smart | F: Mikal Bridges | UTIL: Neemias Queta
#18  $50000  mean  257.2  p90  299.2  p98  328.0  own   77%  PG: Tyler Herro | SG: Anthony Black | SF: Desmond Bane | PF: Ausar Thompson | C: Bam Adebayo | G: Marcus Smart | F: Isaiah Joe | UTIL: Goga Bitadze
#19  $50000  mean  256.2  p90  296.7  p98  323.9  own   75%  PG: Tyler Herro | SG: Desmond Bane | SF: Mikal Bridges | PF: Paul George | C: Bam Adebayo | G: Kevin Porter Jr. | F: Jaime Jaquez Jr. | UTIL: Goga Bitadze
#20  $50000  mean  255.6  p90  296.8  p98  326.2  own   74%  PG: Tyler Herro | SG: Isaiah Joe | SF: Mikal Bridges | PF: Ausar Thompson | C: Bam Adebayo | G: Mikel Brown Jr. | F: Jaime Jaquez Jr. | UTIL: Goga Bitadze
```

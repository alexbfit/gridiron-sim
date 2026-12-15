# NBA 2026-12-14 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-14.csv` (281 rows, 8 games)
- Sources: odds api 8 games / 48 credits (101 players), kalshi (133 players)
- Projected: 174 players (0 full props, 104 partial, 70 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| BKN@DET | -9.0 | 212.5 |
| TOR@CHA | 1.0 | 211.0 |
| PHI@ORL | 2.0 | 210.5 |
| WAS@BOS | -7.75 | 212.5 |
| MIA@CHI | 8.5 | 233.5 |
| MIL@DAL | -7.0 | 232.0 |
| GSW@MEM | 0.25 | 224.75 |
| NYK@HOU | -3.25 | 213.5 |
| ATL@PHX | -1.5 | 222.5 |
| MIN@UTA | 4.25 | 225.5 |
| NOP@LAL | -6.5 | 226.5 |

- Double-double check vs Kalshi: 83 players, mean |dP| 0.018

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 58.3 | 73.25 | 96.5 | 0.75 | 5.30 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 9700 | 55.6 | 71.0 | 94.0 | 0.462 | 5.73 |
| Scottie Barnes | TOR | PG/SF/F/G/UTIL | 9900 | 48.1 | 62.0 | 83.75 | 0.267 | 4.86 |
| Karl-Anthony Towns | NY | C/UTIL | 8800 | 47.6 | 61.25 | 81.75 | 0.684 | 5.41 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9500 | 44.6 | 58.75 | 80.25 | 0.481 | 4.70 |
| Paul George | BOS | SF/PF/F/UTIL | 7700 | 43.9 | 57.0 | 78.0 | 0.184 | 5.71 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9100 | 43.8 | 57.0 | 76.5 | 0.561 | 4.81 |
| Joel Embiid | PHI | C/UTIL | 8500 | 42.8 | 56.0 | 76.0 | 0.409 | 5.04 |
| Bam Adebayo | MIA | C/UTIL | 8000 | 41.2 | 54.0 | 73.5 | 0.464 | 5.15 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 40.2 | 52.5 | 71.0 | 0.155 | 4.67 |
| Julius Randle | BKN | PF/F/UTIL | 7600 | 39.5 | 52.0 | 71.75 | 0.182 | 5.20 |
| Stephen Curry | GS | PG/G/UTIL | 8100 | 38.9 | 50.75 | 70.0 | 0.063 | 4.80 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8300 | 38.4 | 50.25 | 69.0 | 0.081 | 4.63 |
| Cedric Coward | MEM | SG/G/UTIL | 7200 | 38.3 | 50.25 | 70.75 | 0.266 | 5.31 |
| Kyshawn George | WAS | SG/G/UTIL | 6700 | 38.2 | 50.25 | 70.5 | 0.21 | 5.70 |

## Lineups

```
#1   $50000  mean  296.4  p90  345.6  p98  385.2  own  228%  PG: Cooper Flagg | SG: Kyshawn George | SF: Paul George | PF: AJ Dybantsa | C: Daniel Gafford | G: Derrick White | F: Javonte Green | UTIL: Andrew Wiggins
#2   $49900  mean  297.9  p90  346.2  p98  380.2  own  244%  PG: Cooper Flagg | SG: Kyshawn George | SF: Paul George | PF: PJ Washington | C: Daniel Gafford | G: Cam Spencer | F: Andrew Wiggins | UTIL: Neemias Queta
#3   $50000  mean  291.3  p90  338.0  p98  377.9  own  216%  PG: Cooper Flagg | SG: Kyshawn George | SF: Mikal Bridges | PF: Paul George | C: Neemias Queta | G: Derrick White | F: Andrew Wiggins | UTIL: Mikel Brown Jr.
#4   $49800  mean  299.1  p90  344.7  p98  377.8  own  258%  PG: Cooper Flagg | SG: Cedric Coward | SF: Paul George | PF: Javonte Green | C: Neemias Queta | G: Cam Spencer | F: Andrew Wiggins | UTIL: Derrick White
#5   $49900  mean  290.0  p90  336.3  p98  376.6  own  196%  PG: Coby White | SG: Kyshawn George | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Neemias Queta | G: Derrick White | F: Javonte Green | UTIL: Andrew Wiggins
#6   $49800  mean  296.3  p90  341.9  p98  375.8  own  225%  PG: Cooper Flagg | SG: Kyshawn George | SF: Andrew Wiggins | PF: PJ Washington | C: Karl-Anthony Towns | G: Derrick White | F: Javonte Green | UTIL: Neemias Queta
#7   $49800  mean  289.5  p90  336.0  p98  375.4  own  210%  PG: Cam Spencer | SG: Kyshawn George | SF: Paul George | PF: Julius Randle | C: Kel'el Ware | G: Derrick White | F: Andrew Wiggins | UTIL: Neemias Queta
#8   $49600  mean  289.4  p90  335.9  p98  371.4  own  208%  PG: Cam Spencer | SG: Kyshawn George | SF: Cooper Flagg | PF: Kel'el Ware | C: Daniel Gafford | G: Derrick White | F: Javonte Green | UTIL: Neemias Queta
#9   $49700  mean  289.6  p90  333.6  p98  364.7  own  208%  PG: Cooper Flagg | SG: Cam Spencer | SF: Paul George | PF: PJ Washington | C: Karl-Anthony Towns | G: Marcus Smart | F: Javonte Green | UTIL: Naji Marshall
#10  $50000  mean  284.8  p90  326.5  p98  359.5  own  179%  PG: Tyler Herro | SG: Cam Spencer | SF: Paul George | PF: Giannis Antetokounmpo | C: Daniel Gafford | G: Kevin Porter Jr. | F: Javonte Green | UTIL: Naji Marshall
#11  $50000  mean  279.8  p90  323.4  p98  354.8  own  150%  PG: Coby White | SG: Cam Spencer | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Marcus Smart | F: PJ Washington | UTIL: Daniel Gafford
#12  $49800  mean  277.2  p90  320.3  p98  350.9  own  131%  PG: Kevin Porter Jr. | SG: Cedric Coward | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Marcus Smart | F: PJ Washington | UTIL: Daniel Gafford
#13  $49900  mean  273.6  p90  315.0  p98  343.2  own  123%  PG: Coby White | SG: Zaccharie Risacher | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Marcus Smart | F: Naji Marshall | UTIL: Daniel Gafford
#14  $49800  mean  272.3  p90  313.7  p98  343.6  own  116%  PG: Coby White | SG: Anthony Black | SF: Naji Marshall | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Kevin Porter Jr. | F: PJ Washington | UTIL: Ousmane Dieng
#15  $50000  mean  271.5  p90  313.1  p98  341.7  own  107%  PG: Coby White | SG: Cedric Coward | SF: Naji Marshall | PF: Julius Randle | C: Karl-Anthony Towns | G: Marcus Smart | F: Kel'el Ware | UTIL: PJ Washington
#16  $49900  mean  268.6  p90  310.1  p98  337.8  own  105%  PG: Kevin Porter Jr. | SG: Josh Hart | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Marcus Smart | F: Mikal Bridges | UTIL: Ousmane Dieng
#17  $50000  mean  264.5  p90  306.2  p98  334.9  own   84%  PG: Anthony Black | SG: Cedric Coward | SF: Kevin Durant | PF: Julius Randle | C: Joel Embiid | G: Kevin Porter Jr. | F: Mikal Bridges | UTIL: Marcus Smart
#18  $50000  mean  263.6  p90  305.0  p98  334.5  own   79%  PG: Coby White | SG: Anthony Black | SF: Mikal Bridges | PF: Julius Randle | C: Joel Embiid | G: Kevin Porter Jr. | F: Ousmane Dieng | UTIL: Bam Adebayo
#19  $50000  mean  263.1  p90  304.3  p98  330.6  own   77%  PG: Coby White | SG: Cedric Coward | SF: AJ Dybantsa | PF: Kel'el Ware | C: Joel Embiid | G: Kevin Porter Jr. | F: Mikal Bridges | UTIL: Goga Bitadze
#20  $49900  mean  260.0  p90  302.0  p98  330.5  own   73%  PG: Tyler Herro | SG: Cedric Coward | SF: Mikal Bridges | PF: Julius Randle | C: Kel'el Ware | G: Anthony Black | F: Ousmane Dieng | UTIL: Moussa Diabate
```

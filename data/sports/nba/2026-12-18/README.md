# NBA 2026-12-18 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-18.csv` (422 rows, 12 games)
- Sources: odds api 12 games / 72 credits (169 players), kalshi (163 players)
- Projected: 301 players (0 full props, 173 partial, 128 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
## Info
- [book_unmatched] sportsbook line for 'herb jones' (SAC@NO) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| OKC@CHA | 3.5 | 211.5 |
| GSW@TOR | 3.0 | 225.5 |
| NYK@WAS | 9.5 | 219.5 |
| UTA@BOS | -11.5 | 225.5 |
| ORL@BKN | 3.5 | 213.5 |
| CLE@DET | -1.0 | 222.5 |
| CHI@SAS | -12.5 | 224.5 |
| HOU@MEM | 5.0 | 223.5 |
| LAC@MIA | -10.0 | 230.5 |
| LAL@MIN | -2.0 | 225.5 |
| PHX@MIL | 6.5 | 226.5 |
| SAC@NOP | -8.5 | 231.5 |

- Double-double check vs Kalshi: 148 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12000 | 60.4 | 75.5 | 98.5 | 0.725 | 5.04 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 58.4 | 73.75 | 97.0 | 0.765 | 5.31 |
| Luka Doncic | LAL | PG/G/UTIL | 11900 | 56.7 | 71.75 | 95.0 | 0.35 | 4.77 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10500 | 53.1 | 68.0 | 91.0 | 0.384 | 5.06 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9300 | 50.8 | 65.0 | 84.75 | 0.702 | 5.46 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10300 | 47.8 | 61.0 | 82.0 | 0.127 | 4.64 |
| Karl-Anthony Towns | NY | C/UTIL | 9000 | 47.4 | 61.0 | 81.25 | 0.738 | 5.27 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9700 | 45.8 | 59.75 | 81.25 | 0.474 | 4.72 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 8800 | 44.6 | 57.75 | 78.5 | 0.257 | 5.07 |
| Jalen Brunson | NY | PG/G/UTIL | 8700 | 43.2 | 56.0 | 76.0 | 0.185 | 4.96 |
| LaMelo Ball | MIN | PG/G/UTIL | 8200 | 43.1 | 56.25 | 77.25 | 0.28 | 5.25 |
| Bam Adebayo | MIA | C/UTIL | 7800 | 43.1 | 56.25 | 76.0 | 0.419 | 5.52 |
| Devin Booker | PHO | SG/G/UTIL | 8000 | 41.8 | 54.0 | 74.0 | 0.106 | 5.22 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 8500 | 40.9 | 53.25 | 73.0 | 0.13 | 4.81 |
| Zion Williamson | NO | PF/F/UTIL | 7500 | 39.8 | 52.0 | 71.25 | 0.14 | 5.31 |

## Lineups

```
#1   $50000  mean  277.1  p90  324.2  p98  373.3  own  130%  PG: Trae Young | SG: Jordan Goodwin | SF: AJ Dybantsa | PF: Anthony Davis | C: Karl-Anthony Towns | G: Keaton Wagler | F: Dillon Brooks | UTIL: Alexandre Sarr
#2   $50000  mean  278.5  p90  326.7  p98  370.8  own  141%  PG: Davion Mitchell | SG: Keaton Wagler | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Dillon Brooks | UTIL: Alexandre Sarr
#3   $50000  mean  276.0  p90  323.2  p98  368.8  own  120%  PG: Immanuel Quickley | SG: Kevin Porter Jr. | SF: AJ Dybantsa | PF: Anthony Davis | C: Goga Bitadze | G: Trae Young | F: OG Anunoby | UTIL: Alexandre Sarr
#4   $50000  mean  276.1  p90  322.5  p98  367.4  own  118%  PG: Immanuel Quickley | SG: Kyshawn George | SF: AJ Dybantsa | PF: Anthony Davis | C: Alexandre Sarr | G: Trae Young | F: Derik Queen | UTIL: Khaman Maluach
#5   $50000  mean  276.7  p90  323.9  p98  366.0  own  122%  PG: Trae Young | SG: Kyshawn George | SF: RJ Barrett | PF: Anthony Davis | C: Goga Bitadze | G: Keaton Wagler | F: AJ Dybantsa | UTIL: Alexandre Sarr
#6   $50000  mean  276.5  p90  323.5  p98  363.2  own  122%  PG: Trae Young | SG: Kyshawn George | SF: AJ Dybantsa | PF: Anthony Davis | C: Bam Adebayo | G: Kevin Porter Jr. | F: Pelle Larsson | UTIL: Alexandre Sarr
#7   $49900  mean  277.2  p90  324.5  p98  360.0  own  133%  PG: Trae Young | SG: Anthony Black | SF: AJ Dybantsa | PF: Anthony Davis | C: Goga Bitadze | G: Ryan Rollins | F: Dillon Brooks | UTIL: Alexandre Sarr
#8   $50000  mean  276.5  p90  321.0  p98  351.9  own  131%  PG: Davion Mitchell | SG: Keaton Wagler | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Goga Bitadze | G: Dennis Schroder | F: Anthony Davis | UTIL: Khaman Maluach
#9   $50000  mean  275.9  p90  318.9  p98  348.8  own  127%  PG: Immanuel Quickley | SG: Kevin Porter Jr. | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Derik Queen | UTIL: Goga Bitadze
#10  $49900  mean  275.1  p90  322.7  p98  360.3  own  124%  PG: Ryan Rollins | SG: Keaton Wagler | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Kel'el Ware | UTIL: Goga Bitadze
#11  $50000  mean  275.3  p90  319.3  p98  349.3  own  122%  PG: Trae Young | SG: Ryan Conwell | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Goga Bitadze | G: Davion Mitchell | F: Kel'el Ware | UTIL: Khaman Maluach
#12  $50000  mean  273.3  p90  318.8  p98  360.5  own  111%  PG: Davion Mitchell | SG: Kevin Porter Jr. | SF: Jordan Goodwin | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Keaton Wagler | F: Zion Williamson | UTIL: Khaman Maluach
#13  $50000  mean  272.6  p90  320.2  p98  365.3  own  105%  PG: Davion Mitchell | SG: Jalen Green | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Keaton Wagler | F: Kel'el Ware | UTIL: Khaman Maluach
#14  $50000  mean  271.7  p90  316.3  p98  345.8  own   98%  PG: LaMelo Ball | SG: Ryan Conwell | SF: RJ Barrett | PF: Kel'el Ware | C: Bam Adebayo | G: Davion Mitchell | F: Derik Queen | UTIL: Khaman Maluach
#15  $50000  mean  270.7  p90  313.6  p98  343.7  own   88%  PG: Immanuel Quickley | SG: Kevin Porter Jr. | SF: RJ Barrett | PF: Kel'el Ware | C: Karl-Anthony Towns | G: Davion Mitchell | F: Jordan Goodwin | UTIL: Khaman Maluach
#16  $50000  mean  269.0  p90  311.4  p98  341.0  own   84%  PG: Immanuel Quickley | SG: Kevin Porter Jr. | SF: RJ Barrett | PF: Zion Williamson | C: Karl-Anthony Towns | G: Ryan Conwell | F: Kel'el Ware | UTIL: Allen Graves
#17  $50000  mean  268.6  p90  310.3  p98  339.4  own   79%  PG: LaMelo Ball | SG: Kevin Porter Jr. | SF: Jordan Goodwin | PF: Kel'el Ware | C: Karl-Anthony Towns | G: Immanuel Quickley | F: Pelle Larsson | UTIL: Ryan Rollins
#18  $50000  mean  267.8  p90  310.5  p98  337.8  own   81%  PG: Immanuel Quickley | SG: Kyshawn George | SF: Jordan Goodwin | PF: Zion Williamson | C: Karl-Anthony Towns | G: Dejounte Murray | F: Derik Queen | UTIL: Jalen Green
#19  $50000  mean  267.0  p90  308.8  p98  339.3  own   78%  PG: LaMelo Ball | SG: Kyshawn George | SF: RJ Barrett | PF: Zion Williamson | C: Derik Queen | G: Ryan Rollins | F: Jordan Goodwin | UTIL: Jalen Green
#20  $50000  mean  267.6  p90  309.8  p98  341.4  own   80%  PG: Ryan Rollins | SG: Devin Booker | SF: Jordan Goodwin | PF: Zion Williamson | C: Karl-Anthony Towns | G: Kyshawn George | F: Derik Queen | UTIL: Ryan Conwell
```

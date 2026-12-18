# NBA 2026-12-18 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-18.csv` (422 rows, 12 games)
- Sources: odds api 12 games / 72 credits (169 players), kalshi (163 players)
- Projected: 303 players (0 full props, 171 partial, 132 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
## Info
- [book_unmatched] sportsbook line for 'herb jones' (SAC@NO) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| OKC@CHA | 4.0 | 212.5 |
| GSW@TOR | 2.5 | 224.5 |
| NYK@WAS | 7.0 | 219.5 |
| UTA@BOS | -12.5 | 223.5 |
| ORL@BKN | 4.0 | 212.0 |
| CLE@DET | -1.0 | 222.5 |
| CHI@SAS | -12.5 | 223.5 |
| HOU@MEM | 5.0 | 222.5 |
| LAC@MIA | -10.0 | 229.5 |
| LAL@MIN | -2.5 | 224.5 |
| PHX@MIL | 7.0 | 226.5 |
| SAC@NOP | -8.5 | 231.5 |

- Double-double check vs Kalshi: 145 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12000 | 60.7 | 76.0 | 98.75 | 0.727 | 5.06 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 59.5 | 75.0 | 98.5 | 0.778 | 5.41 |
| Luka Doncic | LAL | PG/G/UTIL | 11900 | 56.9 | 72.0 | 95.25 | 0.355 | 4.78 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10500 | 53.1 | 68.0 | 91.0 | 0.383 | 5.06 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10300 | 47.9 | 61.25 | 81.75 | 0.118 | 4.65 |
| Karl-Anthony Towns | NY | C/UTIL | 9000 | 47.3 | 60.75 | 81.25 | 0.739 | 5.26 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9300 | 47.3 | 60.75 | 79.75 | 0.664 | 5.08 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9700 | 45.8 | 59.75 | 81.0 | 0.472 | 4.72 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 8800 | 45.0 | 58.25 | 78.75 | 0.274 | 5.11 |
| Bam Adebayo | MIA | C/UTIL | 7800 | 44.0 | 57.25 | 77.25 | 0.442 | 5.64 |
| LaMelo Ball | MIN | PG/G/UTIL | 8200 | 43.3 | 56.5 | 77.25 | 0.28 | 5.28 |
| Jalen Brunson | NY | PG/G/UTIL | 8700 | 43.1 | 55.75 | 76.5 | 0.198 | 4.96 |
| Devin Booker | PHO | SG/G/UTIL | 8000 | 41.7 | 54.0 | 73.75 | 0.107 | 5.21 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 8500 | 41.3 | 53.75 | 73.5 | 0.135 | 4.86 |
| Zion Williamson | NO | PF/F/UTIL | 7500 | 40.4 | 52.5 | 72.25 | 0.145 | 5.38 |

## Lineups

```
#1   $50000  mean  274.5  p90  321.9  p98  365.6  own  143%  PG: Dejounte Murray | SG: Brandon Ingram | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Derik Queen | UTIL: Pelle Larsson
#2   $50000  mean  276.2  p90  321.4  p98  362.9  own  139%  PG: Immanuel Quickley | SG: Kevin Porter Jr. | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Keaton Wagler | F: Zion Williamson | UTIL: Ryan Conwell
#3   $49900  mean  274.8  p90  321.1  p98  362.8  own  135%  PG: Keaton Wagler | SG: Grayson Allen | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Ryan Conwell | F: Derik Queen | UTIL: Bam Adebayo
#4   $50000  mean  277.9  p90  323.8  p98  361.9  own  158%  PG: Jalen Green | SG: Keaton Wagler | SF: Dillon Brooks | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Zion Williamson | UTIL: Derik Queen
#5   $49900  mean  275.1  p90  321.1  p98  361.1  own  129%  PG: Immanuel Quickley | SG: Keaton Wagler | SF: RJ Barrett | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Dennis Schroder | F: Pelle Larsson | UTIL: Khaman Maluach
#6   $50000  mean  274.2  p90  319.4  p98  360.8  own  130%  PG: Keaton Wagler | SG: Max Strus | SF: RJ Barrett | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Kel'el Ware | UTIL: Derik Queen
#7   $50000  mean  275.0  p90  321.2  p98  358.6  own  129%  PG: Ryan Rollins | SG: Keaton Wagler | SF: AJ Dybantsa | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Ryan Conwell | F: Kel'el Ware | UTIL: Khaman Maluach
#8   $50000  mean  273.3  p90  317.7  p98  346.7  own  124%  PG: LaMelo Ball | SG: Ryan Conwell | SF: Dillon Brooks | PF: Zion Williamson | C: Kel'el Ware | G: Immanuel Quickley | F: Derik Queen | UTIL: Ryan Rollins
#9   $50000  mean  272.8  p90  314.0  p98  342.6  own  115%  PG: LaMelo Ball | SG: Keaton Wagler | SF: Dillon Brooks | PF: Kel'el Ware | C: Karl-Anthony Towns | G: Immanuel Quickley | F: Derik Queen | UTIL: Khaman Maluach
#10  $50000  mean  271.3  p90  313.9  p98  342.7  own  111%  PG: LaMelo Ball | SG: Darius Acuff Jr. | SF: RJ Barrett | PF: Kel'el Ware | C: Derik Queen | G: Dennis Schroder | F: Dillon Brooks | UTIL: Khaman Maluach
#11  $50000  mean  272.3  p90  314.0  p98  344.2  own  114%  PG: Immanuel Quickley | SG: Brandon Miller | SF: RJ Barrett | PF: Zion Williamson | C: Kel'el Ware | G: Kevin Porter Jr. | F: Dillon Brooks | UTIL: Khaman Maluach
#12  $50000  mean  271.9  p90  315.7  p98  350.3  own  113%  PG: Immanuel Quickley | SG: Devin Booker | SF: Dillon Brooks | PF: Zion Williamson | C: Naz Reid | G: Dennis Schroder | F: Kel'el Ware | UTIL: Khaman Maluach
#13  $49900  mean  269.3  p90  309.9  p98  344.1  own   96%  PG: LaMelo Ball | SG: Jalen Green | SF: RJ Barrett | PF: Zion Williamson | C: Khaman Maluach | G: Immanuel Quickley | F: Jordan Goodwin | UTIL: Ryan Rollins
#14  $50000  mean  268.1  p90  310.0  p98  337.9  own   91%  PG: LaMelo Ball | SG: Grayson Allen | SF: RJ Barrett | PF: Zion Williamson | C: Goga Bitadze | G: Ryan Rollins | F: Brandon Miller | UTIL: Dennis Schroder
#15  $49800  mean  267.2  p90  308.7  p98  336.1  own   90%  PG: LaMelo Ball | SG: Jalen Green | SF: RJ Barrett | PF: Naz Reid | C: Karl-Anthony Towns | G: Grayson Allen | F: Pelle Larsson | UTIL: Dennis Schroder
#16  $49900  mean  266.2  p90  308.7  p98  338.7  own   85%  PG: LaMelo Ball | SG: Grayson Allen | SF: Brandon Miller | PF: AJ Dybantsa | C: Karl-Anthony Towns | G: Ryan Rollins | F: Pelle Larsson | UTIL: Dennis Schroder
#17  $50000  mean  266.0  p90  306.6  p98  336.6  own   82%  PG: Ryan Rollins | SG: Grayson Allen | SF: Brandon Miller | PF: Jayson Tatum | C: Karl-Anthony Towns | G: Kevin Porter Jr. | F: Jordan Goodwin | UTIL: Dennis Schroder
#18  $50000  mean  264.9  p90  308.0  p98  334.1  own   74%  PG: Ryan Rollins | SG: Devin Booker | SF: AJ Dybantsa | PF: Naz Reid | C: Karl-Anthony Towns | G: Jordan Goodwin | F: Pelle Larsson | UTIL: Goga Bitadze
#19  $50000  mean  265.4  p90  307.6  p98  337.5  own   78%  PG: Jalen Green | SG: Grayson Allen | SF: Brandon Miller | PF: Julius Randle | C: Karl-Anthony Towns | G: Kevin Porter Jr. | F: Naz Reid | UTIL: Goga Bitadze
#20  $50000  mean  264.0  p90  304.9  p98  333.7  own   75%  PG: Jalen Green | SG: Devin Booker | SF: Brandon Ingram | PF: AJ Dybantsa | C: Naz Reid | G: Grayson Allen | F: Brandon Miller | UTIL: Kevin Porter Jr.
```

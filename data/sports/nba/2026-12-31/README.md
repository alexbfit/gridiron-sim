# NBA 2026-12-31 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-31.csv` (105 rows, 3 games)
- Sources: odds api 3 games / 18 credits (35 players), kalshi (40 players)
- Projected: 77 players (0 full props, 42 partial, 35 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| SAS@CHA | 13.5 | 202.5 |
| MIL@ATL | -11.5 | 228.5 |
| LAC@CLE | -10.5 | 230.5 |
| ORL@IND | -1.5 | 217.0 |
| DEN@MIN | 2.0 | 230.0 |
| BKN@SAC | 5.0 | 224.5 |
| LAL@NOP | 10.5 | 225.5 |
| MIA@OKC | -2.25 | 225.5 |
| NYK@PHX | 2.5 | 214.0 |

- Double-double check vs Kalshi: 26 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Luka Doncic | LAL | PG/G/UTIL | 11600 | 59.2 | 74.5 | 98.25 | 0.398 | 5.11 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11000 | 54.0 | 68.5 | 90.0 | 0.725 | 4.90 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10100 | 49.3 | 63.0 | 84.25 | 0.162 | 4.88 |
| Karl-Anthony Towns | NY | C/UTIL | 9600 | 48.5 | 62.25 | 83.5 | 0.758 | 5.05 |
| Devin Booker | PHO | SG/G/UTIL | 9000 | 42.1 | 54.5 | 73.75 | 0.077 | 4.68 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 41.7 | 54.25 | 73.0 | 0.159 | 4.85 |
| Bam Adebayo | MIA | C/UTIL | 7700 | 40.9 | 53.75 | 73.5 | 0.362 | 5.31 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 9000 | 40.7 | 53.0 | 73.0 | 0.148 | 4.52 |
| Jeremiah Fears | NO | PG/G/UTIL | 6500 | 34.8 | 46.5 | 65.25 | 0.147 | 5.35 |
| Isaiah Hartenstein | OKC | C/UTIL | 6600 | 34.3 | 46.25 | 64.25 | 0.388 | 5.20 |
| Walker Kessler | LAL | C/UTIL | 7100 | 34.2 | 46.0 | 63.25 | 0.388 | 4.82 |
| Miles Bridges | PHO | PF/F/UTIL | 6600 | 32.1 | 43.25 | 61.5 | 0.159 | 4.86 |
| Aday Mara | OKC | PF/C/F/UTIL | 6500 | 31.1 | 42.25 | 60.0 | 0.275 | 4.79 |
| Davion Mitchell | MIA | PG/G/UTIL | 6200 | 31.1 | 42.5 | 60.25 | 0.242 | 5.02 |
| OG Anunoby | NY | PF/F/UTIL | 6000 | 30.5 | 41.5 | 58.5 | 0.096 | 5.09 |

## Lineups

```
#1   $49900  mean  254.1  p90  299.6  p98  352.7  own  291%  PG: Luka Doncic | SG: Jalen Green | SF: Michael Porter Jr. | PF: Derik Queen | C: Bam Adebayo | G: Jeremiah Fears | F: Matisse Thybulle | UTIL: Sandro Mamukelashvili
#2   $50000  mean  251.7  p90  297.8  p98  350.2  own  241%  PG: Jeremiah Fears | SG: Jared McCain | SF: Mikal Bridges | PF: Aday Mara | C: Bam Adebayo | G: Davion Mitchell | F: Alex Caruso | UTIL: Isaiah Hartenstein
#3   $50000  mean  260.0  p90  306.5  p98  348.2  own  311%  PG: Luka Doncic | SG: Jalen Green | SF: Mikal Bridges | PF: OG Anunoby | C: Isaiah Hartenstein | G: Jeremiah Fears | F: Derik Queen | UTIL: Sandro Mamukelashvili
#4   $50000  mean  252.9  p90  299.0  p98  344.5  own  227%  PG: Davion Mitchell | SG: Jalen Green | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Landry Shamet | F: Derik Queen | UTIL: Isaiah Hartenstein
#5   $50000  mean  253.0  p90  298.1  p98  344.3  own  253%  PG: Luka Doncic | SG: Jalen Green | SF: Mikal Bridges | PF: Alex Caruso | C: Walker Kessler | G: Jeremiah Fears | F: Derik Queen | UTIL: Landry Shamet
#6   $49900  mean  253.2  p90  297.6  p98  343.0  own  274%  PG: Luka Doncic | SG: Jalen Green | SF: Landry Shamet | PF: Giannis Antetokounmpo | C: Derik Queen | G: Jeremiah Fears | F: Bennedict Mathurin | UTIL: Sandro Mamukelashvili
#7   $49900  mean  254.5  p90  299.2  p98  341.8  own  275%  PG: Luka Doncic | SG: Jalen Green | SF: Alex Caruso | PF: Miles Bridges | C: Aday Mara | G: Jeremiah Fears | F: Derik Queen | UTIL: Sandro Mamukelashvili
#8   $50000  mean  252.6  p90  297.9  p98  340.0  own  255%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Alex Caruso | PF: Aday Mara | C: Bam Adebayo | G: Jeremiah Fears | F: Derik Queen | UTIL: Sandro Mamukelashvili
#9   $50000  mean  253.9  p90  299.0  p98  332.7  own  240%  PG: Luka Doncic | SG: Jalen Green | SF: Pelle Larsson | PF: Aday Mara | C: Isaiah Hartenstein | G: Davion Mitchell | F: OG Anunoby | UTIL: Sandro Mamukelashvili
#10  $49900  mean  253.1  p90  295.3  p98  327.0  own  239%  PG: Luka Doncic | SG: Landry Shamet | SF: Mikal Bridges | PF: Miles Bridges | C: Bam Adebayo | G: Davion Mitchell | F: Alex Caruso | UTIL: Sandro Mamukelashvili
#11  $50000  mean  250.2  p90  295.5  p98  332.7  own  196%  PG: Davion Mitchell | SG: Josh Hart | SF: Mikal Bridges | PF: OG Anunoby | C: Karl-Anthony Towns | G: Landry Shamet | F: Alex Caruso | UTIL: Bam Adebayo
#12  $49900  mean  249.3  p90  294.6  p98  327.6  own  205%  PG: Jalen Brunson | SG: Josh Hart | SF: Mikal Bridges | PF: OG Anunoby | C: Bam Adebayo | G: Davion Mitchell | F: Bobby Portis | UTIL: Isaiah Hartenstein
#13  $50000  mean  248.3  p90  293.3  p98  329.4  own  179%  PG: Jalen Brunson | SG: Landry Shamet | SF: Alex Caruso | PF: OG Anunoby | C: Karl-Anthony Towns | G: Davion Mitchell | F: Pelle Larsson | UTIL: Isaiah Hartenstein
#14  $49900  mean  246.4  p90  291.5  p98  343.4  own  180%  PG: Jalen Brunson | SG: Landry Shamet | SF: Mikal Bridges | PF: Miles Bridges | C: Karl-Anthony Towns | G: Bennedict Mathurin | F: OG Anunoby | UTIL: Isaiah Hartenstein
#15  $50000  mean  240.8  p90  284.9  p98  323.2  own  138%  PG: Jalen Brunson | SG: Josh Hart | SF: Pelle Larsson | PF: Aday Mara | C: Karl-Anthony Towns | G: Klay Thompson | F: OG Anunoby | UTIL: Khaman Maluach
#16  $50000  mean  239.4  p90  281.5  p98  317.2  own  130%  PG: Jalen Brunson | SG: Josh Hart | SF: Pelle Larsson | PF: Miles Bridges | C: Karl-Anthony Towns | G: Klay Thompson | F: Bobby Portis | UTIL: Walker Kessler
#17  $50000  mean  239.5  p90  281.8  p98  312.8  own  132%  PG: Jalen Brunson | SG: Josh Hart | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Bennedict Mathurin | F: Bobby Portis | UTIL: Khaman Maluach
#18  $49900  mean  238.2  p90  280.9  p98  313.1  own  125%  PG: Jalen Brunson | SG: Jared McCain | SF: Pelle Larsson | PF: Miles Bridges | C: Karl-Anthony Towns | G: Collin Sexton | F: Aday Mara | UTIL: Khaman Maluach
#19  $49900  mean  235.8  p90  276.7  p98  307.3  own  120%  PG: Shai Gilgeous-Alexander | SG: Jared McCain | SF: Jake LaRavia | PF: Miles Bridges | C: Walker Kessler | G: Josh Hart | F: Aday Mara | UTIL: Bobby Portis
#20  $50000  mean  235.1  p90  274.8  p98  303.2  own  120%  PG: Jared McCain | SG: Klay Thompson | SF: Josh Hart | PF: Giannis Antetokounmpo | C: Walker Kessler | G: Collin Sexton | F: Miles Bridges | UTIL: Khaman Maluach
```

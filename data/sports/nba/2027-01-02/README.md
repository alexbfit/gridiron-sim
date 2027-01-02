# NBA 2027-01-02 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2027-01-02.csv` (211 rows, 6 games)
- Sources: odds api 6 games / 36 credits (77 players), kalshi (72 players)
- Projected: 151 players (0 full props, 78 partial, 73 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [unprojected] Kyrie Irving ($7300, DAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| CLE@CHA | 5.5 | 213.5 |
| NYK@DEN | -3.5 | 226.25 |
| MIN@IND | 4.0 | 226.0 |
| MIA@NOP | 6.5 | 231.5 |
| DAL@ATL | -5.5 | 224.5 |
| LAL@CHI | 8.0 | 230.75 |
| UTA@OKC | -11.5 | 227.5 |
| BKN@GSW | -6.5 | 227.5 |
| SAC@PHX | -13.0 | 225.5 |
| BOS@POR | 1.0 | 223.0 |

- Double-double check vs Kalshi: 62 players, mean |dP| 0.021

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Luka Doncic | LAL | PG/G/UTIL | 12200 | 61.2 | 76.75 | 100.75 | 0.44 | 5.02 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11200 | 57.7 | 72.75 | 96.0 | 0.734 | 5.15 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 12000 | 56.6 | 72.25 | 95.0 | 0.503 | 4.72 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 50.3 | 64.0 | 86.25 | 0.169 | 4.84 |
| Anthony Davis | GS | C/UTIL | 9900 | 45.8 | 59.25 | 79.25 | 0.577 | 4.63 |
| LaMelo Ball | MIN | PG/G/UTIL | 8700 | 41.6 | 54.5 | 74.5 | 0.259 | 4.79 |
| Julius Randle | BKN | PF/F/UTIL | 7600 | 40.8 | 53.5 | 73.75 | 0.188 | 5.37 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 9000 | 40.7 | 53.04 | 73.0 | 0.142 | 4.52 |
| Stephen Curry | GS | PG/G/UTIL | 8400 | 40.4 | 52.5 | 71.75 | 0.092 | 4.81 |
| Bam Adebayo | MIA | C/UTIL | 8000 | 39.8 | 52.5 | 72.5 | 0.366 | 4.97 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 8300 | 38.4 | 51.25 | 71.0 | 0.346 | 4.62 |
| Josh Giddey | CHI | PG/G/UTIL | 7200 | 37.7 | 50.5 | 71.0 | 0.404 | 5.24 |
| Keyonte George | UTA | PG/G/UTIL | 7700 | 37.3 | 49.25 | 68.25 | 0.272 | 4.84 |
| Nickeil Alexander-Walker | ATL | SG/SF/F/G/UTIL | 7800 | 36.9 | 48.5 | 67.0 | 0.043 | 4.73 |
| Rudy Gobert | MIN | C/UTIL | 6900 | 36.4 | 48.5 | 66.5 | 0.518 | 5.28 |

## Lineups

```
#1   $49900  mean  273.0  p90  317.9  p98  348.3  own  232%  PG: Josh Giddey | SG: Tre Jones | SF: Corey Kispert | PF: Giannis Antetokounmpo | C: Rudy Gobert | G: Myron Gardner | F: Derik Queen | UTIL: Ivica Zubac
#2   $49900  mean  272.7  p90  317.7  p98  349.2  own  246%  PG: Davion Mitchell | SG: Tre Jones | SF: Corey Kispert | PF: Giannis Antetokounmpo | C: Ivica Zubac | G: Cam Thomas | F: Julius Randle | UTIL: Derik Queen
#3   $49900  mean  272.4  p90  317.2  p98  347.6  own  238%  PG: Josh Giddey | SG: Tre Jones | SF: Corey Kispert | PF: Giannis Antetokounmpo | C: Derik Queen | G: CJ McCollum | F: Julius Randle | UTIL: Nic Claxton
#4   $50000  mean  271.6  p90  315.6  p98  349.3  own  216%  PG: Josh Giddey | SG: Tre Jones | SF: Corey Kispert | PF: Giannis Antetokounmpo | C: Walker Kessler | G: CJ McCollum | F: Obi Toppin | UTIL: Ivica Zubac
#5   $50000  mean  271.4  p90  316.6  p98  351.4  own  217%  PG: Luka Doncic | SG: Tre Jones | SF: Corey Kispert | PF: Derik Queen | C: Ivica Zubac | G: Josh Giddey | F: Morez Johnson | UTIL: Obi Toppin
#6   $49900  mean  271.4  p90  314.4  p98  345.7  own  232%  PG: Luka Doncic | SG: Tre Jones | SF: Corey Kispert | PF: Julius Randle | C: Rudy Gobert | G: Cam Thomas | F: Derik Queen | UTIL: Nic Claxton
#7   $49900  mean  271.1  p90  315.7  p98  348.7  own  241%  PG: Luka Doncic | SG: Tre Jones | SF: Corey Kispert | PF: Julius Randle | C: Ivica Zubac | G: Josh Giddey | F: Nikola Jovic | UTIL: Cam Thomas
#8   $50000  mean  261.0  p90  304.0  p98  329.6  own  182%  PG: Josh Giddey | SG: Cam Thomas | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Ivica Zubac | G: CJ McCollum | F: Julius Randle | UTIL: Derik Queen
#9   $50000  mean  260.9  p90  304.1  p98  333.2  own  155%  PG: Josh Giddey | SG: Cam Thomas | SF: Zaccharie Risacher | PF: Giannis Antetokounmpo | C: Rudy Gobert | G: CJ McCollum | F: Obi Toppin | UTIL: Ivica Zubac
#10  $49900  mean  258.4  p90  302.4  p98  335.8  own  160%  PG: Davion Mitchell | SG: Cam Thomas | SF: Danny Wolf | PF: Giannis Antetokounmpo | C: Rudy Gobert | G: CJ McCollum | F: Julius Randle | UTIL: Derik Queen
#11  $49900  mean  256.7  p90  297.9  p98  329.1  own  150%  PG: Luka Doncic | SG: Cam Thomas | SF: Danny Wolf | PF: Julius Randle | C: Rudy Gobert | G: Mikel Brown Jr. | F: Obi Toppin | UTIL: Nic Claxton
#12  $50000  mean  253.0  p90  295.6  p98  325.1  own  110%  PG: Luka Doncic | SG: Andrew Nembhard | SF: Svi Mykhailiuk | PF: Morez Johnson | C: Rudy Gobert | G: Davion Mitchell | F: Obi Toppin | UTIL: CJ McCollum
#13  $49900  mean  252.8  p90  293.9  p98  319.9  own  111%  PG: Luka Doncic | SG: Trey Murphy III | SF: Zaccharie Risacher | PF: Morez Johnson | C: Rudy Gobert | G: CJ McCollum | F: Obi Toppin | UTIL: Nic Claxton
#14  $50000  mean  251.1  p90  294.0  p98  325.6  own  100%  PG: Luka Doncic | SG: Andrew Nembhard | SF: Svi Mykhailiuk | PF: Morez Johnson | C: Walker Kessler | G: Kingston Flemings | F: Obi Toppin | UTIL: Nic Claxton
#15  $50000  mean  247.9  p90  287.6  p98  312.9  own   85%  PG: Shai Gilgeous-Alexander | SG: Myron Gardner | SF: Zaccharie Risacher | PF: Morez Johnson | C: Bam Adebayo | G: Mikel Brown Jr. | F: Zuby Ejiofor | UTIL: Walker Kessler
#16  $50000  mean  247.9  p90  290.0  p98  320.3  own   87%  PG: Shai Gilgeous-Alexander | SG: Zaccharie Risacher | SF: Svi Mykhailiuk | PF: Lauri Markkanen | C: Walker Kessler | G: Mikel Brown Jr. | F: Morez Johnson | UTIL: Nic Claxton
#17  $50000  mean  247.2  p90  288.0  p98  314.4  own   84%  PG: LaMelo Ball | SG: Zaccharie Risacher | SF: Lauri Markkanen | PF: Morez Johnson | C: Bam Adebayo | G: Davion Mitchell | F: Zuby Ejiofor | UTIL: Nic Claxton
#18  $50000  mean  245.5  p90  287.7  p98  318.6  own   78%  PG: Davion Mitchell | SG: Andrew Nembhard | SF: Svi Mykhailiuk | PF: Zion Williamson | C: Bam Adebayo | G: Kingston Flemings | F: Jaren Jackson Jr. | UTIL: Walker Kessler
#19  $50000  mean  246.6  p90  288.5  p98  324.3  own   81%  PG: Keyonte George | SG: Myron Gardner | SF: Zaccharie Risacher | PF: Zion Williamson | C: Bam Adebayo | G: Davion Mitchell | F: Zuby Ejiofor | UTIL: Walker Kessler
#20  $50000  mean  246.5  p90  287.0  p98  315.7  own   82%  PG: Shai Gilgeous-Alexander | SG: Zaccharie Risacher | SF: Svi Mykhailiuk | PF: Brice Sensabaugh | C: Bam Adebayo | G: Davion Mitchell | F: Zuby Ejiofor | UTIL: Walker Kessler
```

# NBA 2026-12-21 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-21.csv` (279 rows, 8 games)
- Sources: odds api 8 games / 48 credits (95 players), kalshi (84 players)
- Projected: 189 players (0 full props, 96 partial, 93 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 3 flags

## Flags (check before lock, nothing changed)
- [unprojected] Cameron Boozer ($8400, MEM) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0
- [vs_last10] Nikola Vucevic projected 28.0 vs last-10 DK avg 14.8 (props_partial)
- [vs_last10] Tyler Kolek projected 26.2 vs last-10 DK avg 10.2 (props_partial)
## Info
- [book_unmatched] sportsbook line for 'herb jones' (MEM@NO) matched no DK player - a DK player has the same initial + last name

## Game lines

| game | home spread | total |
|---|---|---|
| PHI@CHA | 1.5 | 214.5 |
| NYK@CLE | -1.5 | 219.5 |
| SAC@ORL | -11.75 | 217.0 |
| POR@BKN | 9.5 | 219.5 |
| CHI@MIA | -7.5 | 235.5 |
| MEM@NOP | 4.5 | 226.5 |
| MIL@SAS | -10.5 | 224.5 |
| PHX@MIN | -8.5 | 222.0 |
| IND@LAL | -10.0 | 229.5 |
| DEN@LAC | 9.75 | 234.0 |

- Double-double check vs Kalshi: 67 players, mean |dP| 0.024

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11200 | 59.3 | 74.5 | 98.0 | 0.767 | 5.30 |
| Karl-Anthony Towns | NY | C/UTIL | 9000 | 51.6 | 65.75 | 87.25 | 0.754 | 5.74 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9700 | 47.5 | 61.5 | 83.0 | 0.351 | 4.89 |
| Julius Randle | BKN | PF/F/UTIL | 7600 | 45.5 | 58.75 | 80.25 | 0.26 | 5.98 |
| Stephon Castle | SA | SG/G/UTIL | 8200 | 44.5 | 58.0 | 79.0 | 0.354 | 5.43 |
| Bam Adebayo | MIA | C/UTIL | 7700 | 44.1 | 57.25 | 78.0 | 0.463 | 5.73 |
| LaMelo Ball | MIN | PG/G/UTIL | 8300 | 43.9 | 57.25 | 78.0 | 0.275 | 5.29 |
| Devin Booker | PHO | SG/G/UTIL | 8000 | 42.9 | 55.5 | 75.0 | 0.087 | 5.36 |
| Dylan Harper | SA | PG/SG/G/UTIL | 7000 | 42.0 | 54.75 | 75.0 | 0.191 | 6.00 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8600 | 41.4 | 53.75 | 73.0 | 0.097 | 4.81 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8100 | 40.6 | 52.75 | 71.5 | 0.08 | 5.01 |
| Darius Acuff Jr. | SAC | PG/SG/G/UTIL | 8700 | 40.3 | 52.75 | 73.0 | 0.201 | 4.63 |
| Cedric Coward | MEM | SG/G/UTIL | 8100 | 38.7 | 51.0 | 70.0 | 0.295 | 4.78 |
| LeBron James | PHI | PF/F/UTIL | 7300 | 38.6 | 51.0 | 72.0 | 0.263 | 5.29 |
| Zion Williamson | NO | PF/F/UTIL | 7700 | 37.2 | 49.0 | 67.75 | 0.112 | 4.84 |

## Lineups

```
#1   $49500  mean  299.7  p90  344.9  p98  382.0  own  246%  PG: Tyler Kolek | SG: Stephon Castle | SF: Josh Hart | PF: Julius Randle | C: Karl-Anthony Towns | G: Egor Demin | F: Nikola Vucevic | UTIL: Bam Adebayo
#2   $49800  mean  298.7  p90  345.2  p98  381.8  own  258%  PG: Dylan Harper | SG: Egor Demin | SF: Josh Hart | PF: Julius Randle | C: Karl-Anthony Towns | G: Jalen Suggs | F: OG Anunoby | UTIL: Nikola Vucevic
#3   $49800  mean  300.0  p90  346.7  p98  381.3  own  271%  PG: Tyler Kolek | SG: Dylan Harper | SF: Mikal Bridges | PF: Julius Randle | C: Karl-Anthony Towns | G: Egor Demin | F: OG Anunoby | UTIL: Bam Adebayo
#4   $49900  mean  298.1  p90  345.2  p98  380.0  own  246%  PG: Jalen Suggs | SG: Dylan Harper | SF: Deni Avdija | PF: Julius Randle | C: Bam Adebayo | G: Tyler Kolek | F: Nikola Vucevic | UTIL: Egor Demin
#5   $50000  mean  297.1  p90  344.3  p98  379.2  own  233%  PG: Coby White | SG: Egor Demin | SF: Deni Avdija | PF: Julius Randle | C: Karl-Anthony Towns | G: Tyler Kolek | F: OG Anunoby | UTIL: Nikola Vucevic
#6   $50000  mean  296.6  p90  342.5  p98  377.9  own  224%  PG: Dylan Harper | SG: Egor Demin | SF: Josh Hart | PF: Giannis Antetokounmpo | C: Karl-Anthony Towns | G: Tyler Kolek | F: OG Anunoby | UTIL: Isaiah Stewart
#7   $49900  mean  296.1  p90  342.4  p98  377.6  own  247%  PG: Dylan Harper | SG: Stephon Castle | SF: Julian Champagnie | PF: Julius Randle | C: Karl-Anthony Towns | G: Dejounte Murray | F: Nikola Vucevic | UTIL: Egor Demin
#8   $49700  mean  294.5  p90  341.3  p98  376.5  own  214%  PG: Coby White | SG: Dylan Harper | SF: Josh Hart | PF: OG Anunoby | C: Karl-Anthony Towns | G: Tyler Kolek | F: Nikola Vucevic | UTIL: Bam Adebayo
#9   $49800  mean  291.8  p90  337.6  p98  367.2  own  228%  PG: Dylan Harper | SG: Stephon Castle | SF: Josh Hart | PF: Julius Randle | C: Bam Adebayo | G: Tyler Kolek | F: OG Anunoby | UTIL: Isaiah Stewart
#10  $49600  mean  282.2  p90  325.6  p98  356.9  own  152%  PG: Jalen Suggs | SG: Stephon Castle | SF: Josh Hart | PF: OG Anunoby | C: Bam Adebayo | G: Coby White | F: Nikola Vucevic | UTIL: Kevin Porter Jr.
#11  $49900  mean  274.5  p90  318.6  p98  350.5  own  122%  PG: Jalen Suggs | SG: Stephon Castle | SF: Josh Hart | PF: Derik Queen | C: Bam Adebayo | G: Brayden Burries | F: Julian Champagnie | UTIL: Dejounte Murray
#12  $49900  mean  271.4  p90  314.5  p98  344.4  own  108%  PG: Jalen Green | SG: Stephon Castle | SF: Norman Powell | PF: Giannis Antetokounmpo | C: Isaiah Stewart | G: Dejounte Murray | F: Derik Queen | UTIL: Kevin Porter Jr.
#13  $50000  mean  271.5  p90  312.4  p98  339.5  own  103%  PG: Coby White | SG: Devin Booker | SF: Julian Champagnie | PF: Giannis Antetokounmpo | C: Isaiah Stewart | G: Jalen Green | F: Derik Queen | UTIL: Kevin Porter Jr.
#14  $50000  mean  270.9  p90  314.2  p98  343.1  own  106%  PG: Jalen Suggs | SG: Devin Booker | SF: Pelle Larsson | PF: Giannis Antetokounmpo | C: Isaiah Stewart | G: Jalen Green | F: Derik Queen | UTIL: Dejounte Murray
#15  $50000  mean  270.4  p90  312.6  p98  341.4  own  104%  PG: Jalen Suggs | SG: Stephon Castle | SF: Julian Champagnie | PF: LeBron James | C: Isaiah Stewart | G: Devin Booker | F: Derik Queen | UTIL: Jalen Green
#16  $50000  mean  270.5  p90  312.5  p98  341.2  own  101%  PG: Coby White | SG: Kevin Porter Jr. | SF: Grayson Allen | PF: Giannis Antetokounmpo | C: Isaiah Stewart | G: Ryan Rollins | F: LeBron James | UTIL: Dejounte Murray
#17  $50000  mean  269.8  p90  312.3  p98  341.8  own  102%  PG: Jalen Suggs | SG: Jalen Green | SF: Norman Powell | PF: Giannis Antetokounmpo | C: Derik Queen | G: Coby White | F: Pelle Larsson | UTIL: Kevin Porter Jr.
#18  $50000  mean  268.6  p90  311.5  p98  343.2  own   94%  PG: Ryan Rollins | SG: Kevin Porter Jr. | SF: Norman Powell | PF: Giannis Antetokounmpo | C: Derik Queen | G: Dejounte Murray | F: LeBron James | UTIL: Pelle Larsson
#19  $50000  mean  267.0  p90  310.7  p98  340.5  own   87%  PG: LaMelo Ball | SG: Kevin Porter Jr. | SF: Brandon Miller | PF: LeBron James | C: Day'Ron Sharpe | G: Coby White | F: Julian Champagnie | UTIL: Dejounte Murray
#20  $50000  mean  264.1  p90  307.3  p98  337.8  own   78%  PG: Ryan Rollins | SG: Devin Booker | SF: Mikal Bridges | PF: LeBron James | C: Day'Ron Sharpe | G: Brayden Burries | F: Julian Champagnie | UTIL: Jalen Green
```

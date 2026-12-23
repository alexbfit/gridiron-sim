# NBA 2026-12-23 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-23.csv` (386 rows, 11 games)
- Sources: odds api 11 games / 66 credits (147 players), kalshi (135 players)
- Projected: 261 players (0 full props, 147 partial, 114 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 1 flags

## Flags (check before lock, nothing changed)
- [loose_match] Alexandre Sarr <- props name 'alex sarr' (not exact; team checked by kalshi)
## Info
- [no_props_out] Bones Hyland ($6300, MIN) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| DET@ATL | -2.5 | 219.0 |
| CHA@ORL | -3.5 | 208.0 |
| CLE@WAS | 8.5 | 224.5 |
| POR@BOS | -10.0 | 216.5 |
| SAS@BKN | 11.0 | 215.5 |
| CHI@MIA | -8.5 | 236.5 |
| HOU@PHI | 5.5 | 225.5 |
| UTA@NYK | -6.0 | 224.0 |
| TOR@MEM | -6.5 | 217.5 |
| MIN@MIL | 11.0 | 227.5 |
| OKC@NOP | 2.0 | 226.5 |
| IND@PHX | -2.5 | 224.5 |
| DAL@SAC | 7.5 | 227.75 |
| DEN@LAL | -3.5 | 234.25 |
| GSW@LAC | 4.5 | 229.5 |

- Double-double check vs Kalshi: 112 players, mean |dP| 0.022

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 12200 | 59.7 | 74.75 | 97.75 | 0.694 | 4.89 |
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11400 | 57.9 | 73.0 | 95.5 | 0.759 | 5.08 |
| Jayson Tatum | BOS | SF/PF/F/UTIL | 10700 | 52.1 | 66.5 | 89.5 | 0.377 | 4.87 |
| Karl-Anthony Towns | NY | C/UTIL | 9400 | 50.9 | 64.75 | 85.75 | 0.791 | 5.42 |
| Shai Gilgeous-Alexander | OKC | PG/G/UTIL | 10400 | 50.3 | 64.0 | 86.25 | 0.144 | 4.84 |
| Alperen Sengun | HOU | PF/C/F/UTIL | 9900 | 50.0 | 64.5 | 86.0 | 0.582 | 5.05 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9700 | 46.1 | 59.75 | 80.75 | 0.329 | 4.75 |
| Anthony Davis | WAS | PF/C/F/UTIL | 9800 | 45.5 | 59.0 | 78.25 | 0.596 | 4.64 |
| LaMelo Ball | MIN | PG/G/UTIL | 8500 | 45.1 | 58.5 | 80.0 | 0.293 | 5.30 |
| Bam Adebayo | MIA | C/UTIL | 7900 | 43.4 | 56.75 | 77.0 | 0.472 | 5.49 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8700 | 42.9 | 55.5 | 75.0 | 0.114 | 4.93 |
| Jalen Brunson | NY | PG/G/UTIL | 8600 | 42.6 | 55.25 | 75.0 | 0.135 | 4.95 |
| Tyrese Maxey | PHI | PG/G/UTIL | 8200 | 42.1 | 54.5 | 74.5 | 0.134 | 5.13 |
| Stephon Castle | SA | SG/G/UTIL | 8400 | 39.2 | 52.0 | 71.5 | 0.333 | 4.67 |
| Jaylen Brown | PHI | SG/SF/F/G/UTIL | 7000 | 39.1 | 51.25 | 71.5 | 0.13 | 5.59 |

## Lineups

```
#1   $50000  mean  283.9  p90  329.3  p98  363.2  own  192%  PG: Brayden Burries | SG: Jaylen Brown | SF: Michael Porter Jr. | PF: Collin Murray-Boyles | C: Bam Adebayo | G: Jalen Green | F: Derik Queen | UTIL: Jared McCain
#2   $49900  mean  282.1  p90  326.5  p98  357.6  own  187%  PG: Ryan Rollins | SG: Jaylen Brown | SF: Michael Porter Jr. | PF: Collin Murray-Boyles | C: Karl-Anthony Towns | G: Jared McCain | F: Derik Queen | UTIL: Isaiah Stewart
#3   $50000  mean  281.7  p90  327.3  p98  363.4  own  177%  PG: Jeremiah Fears | SG: Jalen Green | SF: Jaylen Brown | PF: Collin Murray-Boyles | C: Karl-Anthony Towns | G: Kingston Flemings | F: Derik Queen | UTIL: Jared McCain
#4   $50000  mean  281.1  p90  325.6  p98  358.6  own  173%  PG: LaMelo Ball | SG: Jalen Green | SF: Jaylen Brown | PF: OG Anunoby | C: Collin Murray-Boyles | G: Ryan Rollins | F: Derik Queen | UTIL: Jared McCain
#5   $50000  mean  280.9  p90  324.7  p98  355.4  own  171%  PG: Ryan Rollins | SG: VJ Edgecombe | SF: Jaylen Brown | PF: Collin Murray-Boyles | C: Bam Adebayo | G: Jeremiah Fears | F: Derik Queen | UTIL: Jared McCain
#6   $50000  mean  280.7  p90  324.7  p98  354.0  own  178%  PG: LaMelo Ball | SG: Jaylen Brown | SF: Michael Porter Jr. | PF: Collin Murray-Boyles | C: Evan Mobley | G: Jared McCain | F: Derik Queen | UTIL: Tobias Harris
#7   $50000  mean  280.5  p90  323.7  p98  352.8  own  177%  PG: Ryan Rollins | SG: Jalen Green | SF: Jaylen Brown | PF: Derik Queen | C: Karl-Anthony Towns | G: Jared McCain | F: Nikola Jovic | UTIL: Bam Adebayo
#8   $50000  mean  274.6  p90  317.7  p98  347.1  own  130%  PG: Ryan Rollins | SG: Jalen Green | SF: Michael Porter Jr. | PF: Evan Mobley | C: Bam Adebayo | G: Jeremiah Fears | F: Collin Murray-Boyles | UTIL: Pelle Larsson
#9   $50000  mean  271.3  p90  313.7  p98  343.2  own  113%  PG: Jeremiah Fears | SG: Brayden Burries | SF: Michael Porter Jr. | PF: Evan Mobley | C: Bam Adebayo | G: Jalen Green | F: OG Anunoby | UTIL: Isaiah Stewart
#10  $50000  mean  272.2  p90  315.2  p98  345.1  own  125%  PG: Ryan Rollins | SG: Brayden Burries | SF: Michael Porter Jr. | PF: Nikola Jovic | C: Karl-Anthony Towns | G: Jalen Green | F: Pelle Larsson | UTIL: Bam Adebayo
#11  $50000  mean  270.7  p90  312.4  p98  343.1  own  113%  PG: Jalen Suggs | SG: Brayden Burries | SF: Michael Porter Jr. | PF: Evan Mobley | C: Bam Adebayo | G: Ryan Rollins | F: Kyle Kuzma | UTIL: Ryan Kalkbrenner
#12  $50000  mean  267.8  p90  309.5  p98  339.3  own   93%  PG: Jeremiah Fears | SG: Brayden Burries | SF: Josh Hart | PF: Evan Mobley | C: Karl-Anthony Towns | G: Kingston Flemings | F: OG Anunoby | UTIL: Ryan Kalkbrenner
#13  $50000  mean  267.5  p90  310.2  p98  338.4  own   92%  PG: Jalen Suggs | SG: Brayden Burries | SF: Pelle Larsson | PF: Evan Mobley | C: Karl-Anthony Towns | G: Jeremiah Fears | F: Naz Reid | UTIL: Ryan Kalkbrenner
#14  $49900  mean  267.4  p90  309.7  p98  336.8  own   97%  PG: LaMelo Ball | SG: VJ Edgecombe | SF: Pelle Larsson | PF: Evan Mobley | C: Karl-Anthony Towns | G: Brayden Burries | F: Kyle Kuzma | UTIL: Ryan Kalkbrenner
#15  $49900  mean  263.2  p90  305.9  p98  334.8  own   75%  PG: LaMelo Ball | SG: VJ Edgecombe | SF: Josh Hart | PF: Naz Reid | C: Ryan Kalkbrenner | G: Jalen Suggs | F: OG Anunoby | UTIL: Kingston Flemings
#16  $50000  mean  263.3  p90  304.7  p98  333.4  own   75%  PG: LaMelo Ball | SG: VJ Edgecombe | SF: Brandon Miller | PF: OG Anunoby | C: Ryan Kalkbrenner | G: Jalen Suggs | F: Jrue Holiday | UTIL: Jeremiah Fears
#17  $50000  mean  262.6  p90  303.6  p98  330.7  own   72%  PG: LaMelo Ball | SG: VJ Edgecombe | SF: Luguentz Dort | PF: OG Anunoby | C: Isaiah Hartenstein | G: Jalen Suggs | F: John Collins | UTIL: Kingston Flemings
#18  $49900  mean  261.9  p90  303.8  p98  334.0  own   72%  PG: LaMelo Ball | SG: VJ Edgecombe | SF: Ausar Thompson | PF: OG Anunoby | C: Ryan Kalkbrenner | G: Josh Giddey | F: John Collins | UTIL: Kingston Flemings
#19  $50000  mean  261.2  p90  303.4  p98  328.6  own   68%  PG: Jalen Suggs | SG: VJ Edgecombe | SF: Norman Powell | PF: Giannis Antetokounmpo | C: John Collins | G: Kingston Flemings | F: Pelle Larsson | UTIL: Isaiah Stewart
#20  $50000  mean  260.3  p90  301.7  p98  332.4  own   59%  PG: Jalen Suggs | SG: Daniss Jenkins | SF: Josh Hart | PF: Alperen Sengun | C: Isaiah Hartenstein | G: Kingston Flemings | F: John Collins | UTIL: Isaiah Stewart
```

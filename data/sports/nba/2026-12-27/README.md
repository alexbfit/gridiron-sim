# NBA 2026-12-27 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-27.csv` (212 rows, 6 games)
- Sources: odds api 6 games / 36 credits (74 players), kalshi (71 players)
- Projected: 150 players (0 full props, 74 partial, 76 fallback)
- Builder: rank mean, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [no_props_out] Luka Doncic ($11700, LAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| OKC@HOU | -17.5 | 219.5 |
| BKN@NYK | -10.5 | 212.5 |
| CHA@MIA | -10.5 | 216.5 |
| WAS@CLE | -10.0 | 228.0 |
| MIL@ORL | -8.5 | 222.0 |
| UTA@SAC | 2.5 | 234.5 |
| ATL@SAS | -5.0 | 219.5 |
| POR@DET | -1.5 | 218.5 |
| IND@DEN | -10.5 | 233.5 |
| MIN@GSW | 1.0 | 230.0 |
| PHI@LAC | 9.5 | 221.5 |
| MEM@LAL | -2.5 | 222.25 |

- Double-double check vs Kalshi: 56 players, mean |dP| 0.024

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 10100 | 60.6 | 77.0 | 100.0 | 0.805 | 6.00 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 9100 | 47.1 | 60.5 | 81.75 | 0.207 | 5.18 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9800 | 45.7 | 59.5 | 81.0 | 0.359 | 4.67 |
| Jamal Murray | DEN | PG/G/UTIL | 8400 | 45.6 | 58.75 | 79.25 | 0.181 | 5.43 |
| LaMelo Ball | MIN | PG/G/UTIL | 8600 | 44.9 | 58.25 | 80.0 | 0.311 | 5.22 |
| Stephon Castle | SA | SG/G/UTIL | 8200 | 42.7 | 56.0 | 76.0 | 0.341 | 5.20 |
| Dylan Harper | SA | PG/SG/G/UTIL | 7300 | 41.8 | 54.5 | 74.25 | 0.197 | 5.72 |
| Stephen Curry | GS | PG/G/UTIL | 8500 | 41.6 | 54.0 | 72.75 | 0.066 | 4.89 |
| LeBron James | PHI | PF/F/UTIL | 7700 | 40.2 | 53.0 | 74.0 | 0.298 | 5.22 |
| Tyrese Maxey | PHI | PG/G/UTIL | 7900 | 40.0 | 52.25 | 71.75 | 0.075 | 5.07 |
| Pascal Siakam | IND | PF/F/UTIL | 7600 | 37.8 | 49.5 | 68.75 | 0.109 | 4.98 |
| Cedric Coward | MEM | SG/G/UTIL | 7400 | 37.5 | 49.75 | 68.25 | 0.254 | 5.07 |
| Yaxel Lendeborg | GS | PF/F/UTIL | 7900 | 37.2 | 49.25 | 68.5 | 0.259 | 4.71 |
| Walker Kessler | LAL | C/UTIL | 7700 | 36.7 | 49.0 | 67.25 | 0.488 | 4.77 |
| Ja Morant | POR | PG/G/UTIL | 7500 | 36.7 | 48.75 | 68.25 | 0.143 | 4.90 |

## Lineups

```
#1   $49900  mean  285.0  p90  331.4  p98  363.6  own  252%  PG: Jamal Murray | SG: Dylan Harper | SF: Julian Strawther | PF: Tobias Harris | C: Nikola Jokic | G: Cam Spencer | F: Derrick Jones Jr. | UTIL: Paul Reed
#2   $50000  mean  283.8  p90  328.5  p98  360.4  own  249%  PG: Jamal Murray | SG: Dylan Harper | SF: Devin Vassell | PF: Baba Miller | C: Nikola Jokic | G: Keaton Wagler | F: Derrick Jones Jr. | UTIL: Paul Reed
#3   $50000  mean  283.6  p90  327.9  p98  361.7  own  236%  PG: Dylan Harper | SG: Keaton Wagler | SF: Julian Strawther | PF: LeBron James | C: Nikola Jokic | G: Darius Garland | F: Derrick Jones Jr. | UTIL: Paul Reed
#4   $49900  mean  282.6  p90  325.6  p98  354.2  own  241%  PG: Austin Reaves | SG: Dylan Harper | SF: Cameron Johnson | PF: Tobias Harris | C: Nikola Jokic | G: Keaton Wagler | F: Derrick Jones Jr. | UTIL: Paul Reed
#5   $50000  mean  281.9  p90  326.3  p98  354.7  own  233%  PG: Austin Reaves | SG: Dylan Harper | SF: Quentin Grimes | PF: Baba Miller | C: Nikola Jokic | G: Julian Strawther | F: Derrick Jones Jr. | UTIL: Paul Reed
#6   $49900  mean  281.7  p90  328.8  p98  368.3  own  222%  PG: LaMelo Ball | SG: Keaton Wagler | SF: Cameron Johnson | PF: Derrick Jones Jr. | C: Nikola Jokic | G: Jamal Murray | F: Julian Strawther | UTIL: Paul Reed
#7   $50000  mean  281.3  p90  326.2  p98  361.7  own  239%  PG: Jamal Murray | SG: Dylan Harper | SF: Cameron Johnson | PF: Baba Miller | C: Nikola Jokic | G: VJ Edgecombe | F: Julian Strawther | UTIL: Paul Reed
#8   $50000  mean  272.2  p90  314.4  p98  344.2  own  196%  PG: LaMelo Ball | SG: Dylan Harper | SF: Julian Strawther | PF: LeBron James | C: Donovan Clingan | G: Jamal Murray | F: Derrick Jones Jr. | UTIL: Luke Kornet
#9   $49800  mean  266.6  p90  309.6  p98  339.1  own  159%  PG: LaMelo Ball | SG: Stephon Castle | SF: Julian Strawther | PF: LeBron James | C: Luke Kornet | G: Jamal Murray | F: Tobias Harris | UTIL: Keaton Wagler
#10  $49900  mean  264.5  p90  308.6  p98  340.4  own  143%  PG: Jamal Murray | SG: Stephon Castle | SF: Julian Champagnie | PF: LeBron James | C: Donovan Clingan | G: Keaton Wagler | F: Baba Miller | UTIL: Tobias Harris
#11  $50000  mean  263.8  p90  306.2  p98  335.6  own  134%  PG: Austin Reaves | SG: Keaton Wagler | SF: Cameron Johnson | PF: LeBron James | C: Onyeka Okongwu | G: LaMelo Ball | F: Tobias Harris | UTIL: Luke Kornet
#12  $50000  mean  262.6  p90  306.3  p98  338.5  own  115%  PG: Darius Garland | SG: Stephon Castle | SF: Quentin Grimes | PF: LeBron James | C: Donovan Clingan | G: Cam Spencer | F: Tobias Harris | UTIL: Luke Kornet
#13  $49900  mean  262.0  p90  303.6  p98  332.3  own  121%  PG: LaMelo Ball | SG: Stephon Castle | SF: Cameron Johnson | PF: LeBron James | C: Donovan Clingan | G: VJ Edgecombe | F: Tobias Harris | UTIL: Luke Kornet
#14  $50000  mean  261.8  p90  305.2  p98  337.4  own  123%  PG: LaMelo Ball | SG: Austin Reaves | SF: Quentin Grimes | PF: Baba Miller | C: Donovan Clingan | G: Cam Spencer | F: Julian Champagnie | UTIL: Luke Kornet
#15  $50000  mean  261.0  p90  304.9  p98  335.1  own  119%  PG: Austin Reaves | SG: Stephon Castle | SF: Quentin Grimes | PF: Baba Miller | C: Donovan Clingan | G: Cedric Coward | F: Cameron Johnson | UTIL: Luke Kornet
#16  $50000  mean  260.0  p90  303.6  p98  339.4  own  108%  PG: LaMelo Ball | SG: Stephon Castle | SF: Julian Champagnie | PF: Devin Vassell | C: Onyeka Okongwu | G: Cameron Johnson | F: Baba Miller | UTIL: Donovan Clingan
#17  $50000  mean  256.2  p90  300.3  p98  335.8  own   87%  PG: Darius Garland | SG: Stephon Castle | SF: Quentin Grimes | PF: Devin Vassell | C: Onyeka Okongwu | G: Duncan Robinson | F: Julian Champagnie | UTIL: Rudy Gobert
#18  $50000  mean  256.7  p90  299.0  p98  330.1  own   97%  PG: Austin Reaves | SG: Duncan Robinson | SF: Isaiah Joe | PF: Devin Vassell | C: Onyeka Okongwu | G: Cam Spencer | F: Julian Champagnie | UTIL: Rudy Gobert
#19  $50000  mean  257.4  p90  300.6  p98  333.3  own  103%  PG: Darius Garland | SG: Austin Reaves | SF: Quentin Grimes | PF: Devin Vassell | C: Onyeka Okongwu | G: Cam Spencer | F: Isaiah Joe | UTIL: Robert Williams
#20  $50000  mean  255.6  p90  298.7  p98  331.6  own   85%  PG: Darius Garland | SG: Cedric Coward | SF: Quentin Grimes | PF: Devin Vassell | C: Rudy Gobert | G: Cam Spencer | F: Isaiah Joe | UTIL: Julian Champagnie
```

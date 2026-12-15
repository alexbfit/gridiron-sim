# NBA 2026-12-15 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-15.csv` (68 rows, 2 games)
- Sources: odds api 2 games / 12 credits (26 players), kalshi (24 players)
- Projected: 44 players (0 full props, 26 partial, 18 fallback)
- Builder: rank mean, game stack 3, max exposure 1.0, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Game lines

| game | home spread | total |
|---|---|---|
| SAS@CLE | 4.5 | 224.5 |
| DEN@POR | 1.5 | 233.5 |

- Double-double check vs Kalshi: 19 players, mean |dP| 0.025

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Victor Wembanyama | SA | C/UTIL | 11700 | 63.2 | 78.75 | 102.0 | 0.771 | 5.41 |
| Nikola Jokic | DEN | C/UTIL | 11200 | 59.8 | 76.0 | 98.75 | 0.783 | 5.34 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9200 | 50.2 | 64.5 | 87.0 | 0.399 | 5.46 |
| Jamal Murray | DEN | PG/G/UTIL | 8200 | 42.6 | 55.25 | 75.25 | 0.127 | 5.19 |
| Donovan Mitchell | CLE | SG/G/UTIL | 8300 | 40.6 | 53.0 | 72.5 | 0.103 | 4.90 |
| Stephon Castle | SA | SG/G/UTIL | 8400 | 39.7 | 52.5 | 73.25 | 0.329 | 4.73 |
| Donovan Clingan | POR | C/UTIL | 7200 | 37.3 | 49.5 | 67.75 | 0.527 | 5.18 |
| Ja Morant | POR | PG/SG/G/UTIL | 6500 | 36.9 | 49.0 | 68.5 | 0.186 | 5.68 |
| James Harden | CLE | PG/G/UTIL | 7300 | 35.8 | 47.75 | 66.5 | 0.197 | 4.91 |
| Evan Mobley | CLE | PF/C/F/UTIL | 6700 | 33.9 | 45.5 | 64.0 | 0.265 | 5.06 |
| Dylan Harper | SA | PG/SF/F/G/UTIL | 6900 | 33.7 | 45.0 | 62.75 | 0.112 | 4.88 |
| Jarrett Allen | CLE | C/UTIL | 5800 | 26.1 | 36.25 | 52.25 | 0.197 | 4.50 |
| Devin Vassell | SA | PF/F/UTIL | 5500 | 26.0 | 36.0 | 52.5 | 0.042 | 4.72 |
| Toumani Camara | POR | SF/F/UTIL | 5300 | 24.8 | 34.25 | 50.0 | 0.051 | 4.68 |
| Scoot Henderson | POR | PG/SG/G/UTIL | 5100 | 24.6 | 34.25 | 49.75 | 0.018 | 4.83 |

## Lineups

```
#1   $49900  mean  257.5  p90  303.3  p98  352.4  own  360%  PG: Jamal Murray | SG: Ja Morant | SF: Deni Avdija | PF: Evan Mobley | C: Donovan Clingan | G: Sidy Cissoko | F: Julian Champagnie | UTIL: Julian Strawther
#2   $50000  mean  257.4  p90  303.2  p98  351.8  own  339%  PG: Ja Morant | SG: Sidy Cissoko | SF: Toumani Camara | PF: Deni Avdija | C: Nikola Jokic | G: DeMar DeRozan | F: Evan Mobley | UTIL: Julian Strawther
#3   $49900  mean  257.2  p90  298.9  p98  330.1  own  361%  PG: Ja Morant | SG: Sidy Cissoko | SF: Deni Avdija | PF: Evan Mobley | C: Victor Wembanyama | G: Julian Strawther | F: Devin Vassell | UTIL: Marvin Bagley III
#4   $50000  mean  257.1  p90  299.5  p98  342.5  own  344%  PG: Ja Morant | SG: Scoot Henderson | SF: Deni Avdija | PF: Evan Mobley | C: Nikola Jokic | G: Julian Strawther | F: Julian Champagnie | UTIL: Marvin Bagley III
#5   $49900  mean  256.6  p90  300.3  p98  341.0  own  379%  PG: Jamal Murray | SG: Ja Morant | SF: DeMar DeRozan | PF: Deni Avdija | C: Victor Wembanyama | G: Sidy Cissoko | F: Norchad Omier | UTIL: Julian Strawther
#6   $49900  mean  256.5  p90  300.1  p98  336.0  own  362%  PG: Ja Morant | SG: Scoot Henderson | SF: Toumani Camara | PF: Deni Avdija | C: Victor Wembanyama | G: Sidy Cissoko | F: Julian Champagnie | UTIL: Julian Strawther
#7   $50000  mean  256.2  p90  299.8  p98  335.3  own  357%  PG: Ja Morant | SG: Scoot Henderson | SF: Deni Avdija | PF: Devin Vassell | C: Victor Wembanyama | G: DeMar DeRozan | F: Aaron Gordon | UTIL: Julian Strawther
#8   $50000  mean  256.2  p90  302.4  p98  343.8  own  340%  PG: James Harden | SG: Ja Morant | SF: Deni Avdija | PF: Evan Mobley | C: Donovan Clingan | G: Scoot Henderson | F: Cameron Johnson | UTIL: Julian Strawther
#9   $50000  mean  256.2  p90  301.8  p98  353.0  own  360%  PG: Jamal Murray | SG: Ja Morant | SF: Deni Avdija | PF: Devin Vassell | C: Donovan Clingan | G: Scoot Henderson | F: Peyton Watson | UTIL: Julian Strawther
#10  $50000  mean  256.0  p90  301.9  p98  352.5  own  345%  PG: Ja Morant | SG: DeMar DeRozan | SF: Deni Avdija | PF: Devin Vassell | C: Nikola Jokic | G: Julian Strawther | F: Norchad Omier | UTIL: Donovan Clingan
#11  $49900  mean  255.9  p90  301.1  p98  357.2  own  357%  PG: Jamal Murray | SG: Ja Morant | SF: Deni Avdija | PF: Evan Mobley | C: Donovan Clingan | G: Scoot Henderson | F: DeMar DeRozan | UTIL: Marvin Bagley III
#12  $50000  mean  255.9  p90  302.1  p98  357.7  own  350%  PG: Jamal Murray | SG: Ja Morant | SF: Dylan Harper | PF: Deni Avdija | C: Donovan Clingan | G: DeMar DeRozan | F: Aaron Gordon | UTIL: Julian Strawther
#13  $49900  mean  255.6  p90  299.1  p98  330.4  own  355%  PG: Dylan Harper | SG: Ja Morant | SF: Toumani Camara | PF: Deni Avdija | C: Victor Wembanyama | G: Julian Strawther | F: DeMar DeRozan | UTIL: Marvin Bagley III
#14  $50000  mean  255.4  p90  301.4  p98  354.6  own  360%  PG: Jamal Murray | SG: Ja Morant | SF: Toumani Camara | PF: Deni Avdija | C: Nikola Jokic | G: Julian Strawther | F: Norchad Omier | UTIL: Marvin Bagley III
#15  $49900  mean  255.4  p90  303.3  p98  356.0  own  338%  PG: Ja Morant | SG: Scoot Henderson | SF: Deni Avdija | PF: Devin Vassell | C: Nikola Jokic | G: Sidy Cissoko | F: Christian Braun | UTIL: Julian Strawther
#16  $49900  mean  255.1  p90  297.9  p98  335.7  own  363%  PG: Ja Morant | SG: Julian Strawther | SF: Julian Champagnie | PF: Deni Avdija | C: Victor Wembanyama | G: Ryan Nembhard | F: DeMar DeRozan | UTIL: Donovan Clingan
#17  $50000  mean  254.9  p90  298.2  p98  339.6  own  357%  PG: Ja Morant | SG: Sidy Cissoko | SF: Deni Avdija | PF: Aaron Gordon | C: Victor Wembanyama | G: Julian Strawther | F: Trevon Brazile | UTIL: Donovan Clingan
#18  $50000  mean  254.9  p90  296.0  p98  333.8  own  309%  PG: Ja Morant | SG: DeMar DeRozan | SF: Christian Braun | PF: Evan Mobley | C: Victor Wembanyama | G: Julian Strawther | F: Devin Vassell | UTIL: Donovan Clingan
#19  $49900  mean  254.8  p90  296.7  p98  330.2  own  352%  PG: Ja Morant | SG: DeMar DeRozan | SF: Cameron Johnson | PF: Deni Avdija | C: Victor Wembanyama | G: Sam Merrill | F: Evan Mobley | UTIL: Julian Strawther
#20  $50000  mean  254.6  p90  299.4  p98  343.5  own  333%  PG: Ja Morant | SG: Scoot Henderson | SF: Dylan Harper | PF: Deni Avdija | C: Nikola Jokic | G: Sam Merrill | F: DeMar DeRozan | UTIL: Julian Strawther
```

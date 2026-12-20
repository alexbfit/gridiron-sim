# NBA 2026-12-19 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-19.csv` (143 rows, 4 games)
- Sources: odds api 4 games / 24 credits (54 players), kalshi (53 players)
- Projected: 97 players (0 full props, 55 partial, 42 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

No problems found.

## Game lines

| game | home spread | total |
|---|---|---|
| POR@CHA | 4.0 | 213.5 |
| ORL@ATL | -4.0 | 216.5 |
| CHI@DAL | -6.5 | 226.5 |
| LAL@DEN | -7.0 | 231.5 |

- Double-double check vs Kalshi: 44 players, mean |dP| 0.02

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11300 | 61.4 | 77.75 | 100.75 | 0.802 | 5.43 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10900 | 58.2 | 74.0 | 97.25 | 0.537 | 5.34 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 8400 | 48.7 | 62.5 | 84.5 | 0.278 | 5.80 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9600 | 46.8 | 60.5 | 82.5 | 0.326 | 4.87 |
| Jamal Murray | DEN | PG/G/UTIL | 8300 | 42.5 | 55.25 | 75.0 | 0.16 | 5.12 |
| Josh Giddey | CHI | PG/G/UTIL | 7600 | 38.9 | 52.0 | 71.75 | 0.432 | 5.12 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 7900 | 37.6 | 50.5 | 70.5 | 0.327 | 4.76 |
| Walker Kessler | LAL | C/UTIL | 7900 | 37.3 | 49.75 | 67.0 | 0.505 | 4.73 |
| Nickeil Alexander-Walker | ATL | PG/SG/G/UTIL | 7200 | 36.5 | 47.75 | 66.75 | 0.039 | 5.06 |
| Ja Morant | POR | PG/G/UTIL | 7500 | 35.7 | 47.25 | 65.75 | 0.143 | 4.76 |
| Jalen Suggs | ORL | PG/G/UTIL | 6200 | 34.4 | 46.25 | 65.0 | 0.155 | 5.55 |
| Desmond Bane | ORL | SG/SF/F/G/UTIL | 6900 | 34.0 | 45.25 | 63.25 | 0.059 | 4.93 |
| Onyeka Okongwu | ATL | C/UTIL | 6700 | 33.4 | 45.0 | 63.25 | 0.232 | 4.98 |
| Coby White | CHA | PG/G/UTIL | 6600 | 32.8 | 43.75 | 62.0 | 0.062 | 4.97 |
| Brandon Miller | CHA | SG/SF/F/G/UTIL | 6800 | 32.7 | 43.5 | 61.25 | 0.061 | 4.81 |

## Lineups

```
#1   $50000  mean  274.9  p90  323.7  p98  370.1  own  252%  PG: Josh Giddey | SG: Austin Reaves | SF: Cooper Flagg | PF: Luguentz Dort | C: Daniel Gafford | G: Collin Sexton | F: Santi Aldama | UTIL: Nic Claxton
#2   $49900  mean  273.8  p90  321.1  p98  363.6  own  250%  PG: Josh Giddey | SG: Austin Reaves | SF: Cooper Flagg | PF: Santi Aldama | C: Goga Bitadze | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Nic Claxton
#3   $50000  mean  277.3  p90  322.5  p98  362.2  own  283%  PG: Jalen Suggs | SG: Austin Reaves | SF: Quentin Grimes | PF: Luguentz Dort | C: Nikola Jokic | G: Kingston Flemings | F: Santi Aldama | UTIL: Collin Sexton
#4   $50000  mean  274.8  p90  320.8  p98  361.5  own  261%  PG: Jamal Murray | SG: Austin Reaves | SF: Tristan da Silva | PF: Luguentz Dort | C: Nikola Jokic | G: Collin Sexton | F: Santi Aldama | UTIL: Nic Claxton
#5   $49900  mean  272.4  p90  318.8  p98  359.8  own  250%  PG: Austin Reaves | SG: Collin Sexton | SF: Quentin Grimes | PF: Santi Aldama | C: Nikola Jokic | G: Coby White | F: Grayson Allen | UTIL: Nic Claxton
#6   $50000  mean  268.6  p90  315.4  p98  358.0  own  234%  PG: Josh Giddey | SG: Austin Reaves | SF: Desmond Bane | PF: Matas Buzelis | C: Daniel Gafford | G: Jalen Suggs | F: Santi Aldama | UTIL: Nic Claxton
#7   $49900  mean  276.6  p90  321.5  p98  357.8  own  281%  PG: Jalen Suggs | SG: Austin Reaves | SF: Cooper Flagg | PF: Matas Buzelis | C: Nic Claxton | G: Kingston Flemings | F: Santi Aldama | UTIL: Collin Sexton
#8   $49900  mean  271.7  p90  315.3  p98  345.5  own  231%  PG: Cooper Flagg | SG: Collin Sexton | SF: Zaccharie Risacher | PF: Luguentz Dort | C: Nikola Jokic | G: Jalen Suggs | F: Corey Kispert | UTIL: Nic Claxton
#9   $49900  mean  269.4  p90  312.7  p98  342.3  own  210%  PG: Kingston Flemings | SG: Zaccharie Risacher | SF: Cooper Flagg | PF: Naji Marshall | C: Nikola Jokic | G: Collin Sexton | F: Luguentz Dort | UTIL: Goga Bitadze
#10  $50000  mean  265.6  p90  310.2  p98  343.0  own  201%  PG: Josh Giddey | SG: Quentin Grimes | SF: Cooper Flagg | PF: Naji Marshall | C: Goga Bitadze | G: Jalen Suggs | F: Luguentz Dort | UTIL: Kingston Flemings
#11  $50000  mean  265.5  p90  308.9  p98  339.0  own  198%  PG: Jamal Murray | SG: Corey Kispert | SF: Cooper Flagg | PF: Naji Marshall | C: Daniel Gafford | G: Jalen Suggs | F: Luguentz Dort | UTIL: Kingston Flemings
#12  $49900  mean  265.0  p90  308.7  p98  341.9  own  202%  PG: Jalen Suggs | SG: Nickeil Alexander-Walker | SF: Quentin Grimes | PF: Naji Marshall | C: Nikola Jokic | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Goga Bitadze
#13  $50000  mean  261.3  p90  304.0  p98  330.9  own  170%  PG: Jamal Murray | SG: Grayson Allen | SF: Zaccharie Risacher | PF: Naji Marshall | C: Nikola Jokic | G: Josh Giddey | F: Corey Kispert | UTIL: Goga Bitadze
#14  $50000  mean  255.2  p90  298.8  p98  330.6  own  141%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Tristan da Silva | PF: Matas Buzelis | C: Daniel Gafford | G: Josh Giddey | F: Naji Marshall | UTIL: Goga Bitadze
#15  $50000  mean  255.2  p90  297.6  p98  326.9  own  139%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Quentin Grimes | PF: Naji Marshall | C: Daniel Gafford | G: Josh Giddey | F: Corey Kispert | UTIL: Anthony Black
#16  $49900  mean  254.2  p90  295.5  p98  324.9  own  135%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Quentin Grimes | PF: Matas Buzelis | C: Daniel Gafford | G: Coby White | F: Zaccharie Risacher | UTIL: Goga Bitadze
#17  $50000  mean  253.0  p90  295.3  p98  322.8  own  128%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Quentin Grimes | PF: Matas Buzelis | C: Onyeka Okongwu | G: Corey Kispert | F: Tristan da Silva | UTIL: Daniel Gafford
#18  $50000  mean  249.8  p90  291.1  p98  321.0  own  111%  PG: Nickeil Alexander-Walker | SG: Zaccharie Risacher | SF: Tristan da Silva | PF: Deni Avdija | C: Onyeka Okongwu | G: Coby White | F: Matas Buzelis | UTIL: Corey Kispert
#19  $49900  mean  247.9  p90  292.3  p98  326.2  own  107%  PG: Coby White | SG: Desmond Bane | SF: Tristan da Silva | PF: Deni Avdija | C: Onyeka Okongwu | G: Anthony Black | F: Grayson Allen | UTIL: Corey Kispert
#20  $50000  mean  246.9  p90  292.0  p98  336.1  own  106%  PG: Nickeil Alexander-Walker | SG: Anthony Black | SF: Dyson Daniels | PF: Tristan da Silva | C: Onyeka Okongwu | G: Coby White | F: Grayson Allen | UTIL: Moussa Diabate
```

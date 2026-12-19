# NBA 2026-12-19 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-19.csv` (143 rows, 4 games)
- Sources: odds api 4 games / 24 credits (51 players), kalshi (48 players)
- Projected: 97 players (0 full props, 52 partial, 45 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims, game-context correlation x0.0, ownership tie-break off

## Projection guard: 0 props lines quarantined, 0 flags

## Info
- [no_props_out] Quentin Grimes ($6100, LAL) has no projection and DK doesn't list him Out: no props and no recent games? He is treated as 0

## Game lines

| game | home spread | total |
|---|---|---|
| POR@CHA | 3.5 | 212.75 |
| ORL@ATL | -4.25 | 215.75 |
| CHI@DAL | -6.5 | 226.5 |
| LAL@DEN | -5.5 | 232.5 |

- Double-double check vs Kalshi: 41 players, mean |dP| 0.022

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Nikola Jokic | DEN | C/UTIL | 11300 | 61.0 | 77.5 | 100.25 | 0.793 | 5.40 |
| Cooper Flagg | DAL | PG/SF/F/G/UTIL | 10900 | 58.4 | 74.25 | 98.0 | 0.537 | 5.36 |
| Luka Doncic | LAL | PG/G/UTIL | 11900 | 57.8 | 73.0 | 96.5 | 0.37 | 4.86 |
| Deni Avdija | POR | SF/PF/F/UTIL | 9600 | 47.6 | 61.75 | 83.75 | 0.336 | 4.96 |
| Austin Reaves | LAL | PG/SG/G/UTIL | 8400 | 44.8 | 58.0 | 78.5 | 0.202 | 5.33 |
| Jamal Murray | DEN | PG/G/UTIL | 8300 | 42.5 | 55.25 | 75.25 | 0.162 | 5.12 |
| Josh Giddey | CHI | PG/G/UTIL | 7600 | 39.0 | 52.25 | 71.75 | 0.442 | 5.13 |
| Dyson Daniels | ATL | SG/SF/F/G/UTIL | 7900 | 37.4 | 50.25 | 69.75 | 0.322 | 4.74 |
| Walker Kessler | LAL | C/UTIL | 7900 | 36.5 | 48.75 | 66.75 | 0.478 | 4.62 |
| Nickeil Alexander-Walker | ATL | PG/SG/G/UTIL | 7200 | 36.5 | 48.0 | 65.75 | 0.041 | 5.07 |
| Ja Morant | POR | PG/G/UTIL | 7500 | 36.1 | 48.0 | 67.0 | 0.151 | 4.82 |
| Jalen Suggs | ORL | PG/G/UTIL | 6200 | 34.6 | 46.5 | 65.25 | 0.157 | 5.59 |
| Desmond Bane | ORL | SG/SF/F/G/UTIL | 6900 | 33.9 | 45.0 | 63.0 | 0.057 | 4.91 |
| Coby White | CHA | PG/G/UTIL | 6600 | 33.0 | 43.75 | 62.0 | 0.063 | 5.00 |
| Onyeka Okongwu | ATL | C/UTIL | 6700 | 32.9 | 44.5 | 62.75 | 0.23 | 4.91 |

## Lineups

```
#1   $50000  mean  266.8  p90  314.3  p98  368.7  own  208%  PG: Jamal Murray | SG: Zaccharie Risacher | SF: Cooper Flagg | PF: Luguentz Dort | C: Daniel Gafford | G: Josh Giddey | F: Santi Aldama | UTIL: Nic Claxton
#2   $49700  mean  266.4  p90  314.5  p98  366.6  own  230%  PG: Josh Giddey | SG: Anthony Black | SF: Cooper Flagg | PF: Naji Marshall | C: Daniel Gafford | G: Jalen Suggs | F: Santi Aldama | UTIL: Nic Claxton
#3   $50000  mean  265.9  p90  313.4  p98  364.1  own  214%  PG: Cooper Flagg | SG: Desmond Bane | SF: Luguentz Dort | PF: Matas Buzelis | C: Nic Claxton | G: Josh Giddey | F: Santi Aldama | UTIL: Kingston Flemings
#4   $49900  mean  270.5  p90  316.5  p98  358.5  own  247%  PG: Josh Giddey | SG: Austin Reaves | SF: Cooper Flagg | PF: Santi Aldama | C: Goga Bitadze | G: Kingston Flemings | F: Zaccharie Risacher | UTIL: Nic Claxton
#5   $49900  mean  267.4  p90  315.1  p98  357.8  own  245%  PG: Josh Giddey | SG: Norman Powell | SF: Cooper Flagg | PF: Luguentz Dort | C: Goga Bitadze | G: Jalen Suggs | F: Santi Aldama | UTIL: Kingston Flemings
#6   $49800  mean  272.7  p90  319.0  p98  357.2  own  272%  PG: Jalen Suggs | SG: Austin Reaves | SF: Cooper Flagg | PF: Luguentz Dort | C: Daniel Gafford | G: Kingston Flemings | F: Santi Aldama | UTIL: Nic Claxton
#7   $49900  mean  268.7  p90  314.3  p98  355.9  own  248%  PG: Jamal Murray | SG: Zaccharie Risacher | SF: Cooper Flagg | PF: Matas Buzelis | C: Nic Claxton | G: Jalen Suggs | F: Santi Aldama | UTIL: Kingston Flemings
#8   $50000  mean  269.1  p90  313.3  p98  343.0  own  250%  PG: Jalen Suggs | SG: Austin Reaves | SF: Grayson Allen | PF: Naji Marshall | C: Nikola Jokic | G: Kingston Flemings | F: Luguentz Dort | UTIL: Goga Bitadze
#9   $50000  mean  266.7  p90  309.1  p98  340.4  own  227%  PG: Austin Reaves | SG: Anthony Black | SF: Grayson Allen | PF: Naji Marshall | C: Nikola Jokic | G: Jalen Suggs | F: Zaccharie Risacher | UTIL: Nic Claxton
#10  $49900  mean  266.0  p90  308.2  p98  339.0  own  230%  PG: Jalen Suggs | SG: Austin Reaves | SF: Zaccharie Risacher | PF: Luguentz Dort | C: Nikola Jokic | G: Kingston Flemings | F: Corey Kispert | UTIL: Moussa Diabate
#11  $50000  mean  264.0  p90  306.9  p98  334.6  own  201%  PG: Austin Reaves | SG: Grayson Allen | SF: Zaccharie Risacher | PF: Luguentz Dort | C: Nikola Jokic | G: Josh Giddey | F: Corey Kispert | UTIL: Goga Bitadze
#12  $50000  mean  260.8  p90  303.8  p98  332.0  own  186%  PG: Austin Reaves | SG: Corey Kispert | SF: Naji Marshall | PF: Tristan da Silva | C: Nikola Jokic | G: Josh Giddey | F: DeMar DeRozan | UTIL: Goga Bitadze
#13  $50000  mean  259.0  p90  300.8  p98  328.5  own  174%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Grayson Allen | PF: Naji Marshall | C: Nikola Jokic | G: Kevin Porter Jr. | F: Zaccharie Risacher | UTIL: Goga Bitadze
#14  $50000  mean  258.9  p90  300.8  p98  328.6  own  172%  PG: Jamal Murray | SG: Desmond Bane | SF: Naji Marshall | PF: Tristan da Silva | C: Nikola Jokic | G: Grayson Allen | F: Corey Kispert | UTIL: Goga Bitadze
#15  $50000  mean  253.5  p90  295.1  p98  323.7  own  131%  PG: Jamal Murray | SG: Anthony Black | SF: Grayson Allen | PF: Deni Avdija | C: Daniel Gafford | G: Corey Kispert | F: Matas Buzelis | UTIL: Naji Marshall
#16  $50000  mean  252.0  p90  294.1  p98  322.9  own  128%  PG: Jamal Murray | SG: Anthony Black | SF: Tristan da Silva | PF: Matas Buzelis | C: Onyeka Okongwu | G: Coby White | F: Grayson Allen | UTIL: Daniel Gafford
#17  $50000  mean  252.3  p90  292.8  p98  322.1  own  128%  PG: Jamal Murray | SG: Nickeil Alexander-Walker | SF: Desmond Bane | PF: Tristan da Silva | C: Daniel Gafford | G: Coby White | F: Corey Kispert | UTIL: Moussa Diabate
#18  $50000  mean  250.1  p90  292.0  p98  321.6  own  115%  PG: Nickeil Alexander-Walker | SG: Anthony Black | SF: Brandon Miller | PF: Matas Buzelis | C: Onyeka Okongwu | G: Coby White | F: Corey Kispert | UTIL: Daniel Gafford
#19  $50000  mean  247.2  p90  291.5  p98  331.6  own  107%  PG: Ja Morant | SG: Nickeil Alexander-Walker | SF: Desmond Bane | PF: Tristan da Silva | C: Onyeka Okongwu | G: Coby White | F: DeMar DeRozan | UTIL: Anthony Black
#20  $49900  mean  246.5  p90  287.6  p98  318.2  own  100%  PG: Nickeil Alexander-Walker | SG: Anthony Black | SF: Deni Avdija | PF: Matas Buzelis | C: Onyeka Okongwu | G: Caleb Martin | F: DeMar DeRozan | UTIL: Moussa Diabate
```

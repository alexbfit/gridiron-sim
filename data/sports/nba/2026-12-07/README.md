# NBA 2026-12-07 - props projections + 20 DK lineups

- DK file: `DKSalaries_NBA_2026-12-07.csv` (140 rows, 4 games)
- Sources: odds api 3 games / 24 credits (40 players), kalshi (55 players)
- Projected: 59 players (0 full props, 59 partial, 0 fallback)
- Builder: rank p98, game stack 3, max exposure 0.35, min uniq 3, 5000 sims

- Double-double check vs Kalshi: 46 players, mean |dP| 0.023

## Top projections

| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |
|---|---|---|---|---|---|---|---|---|
| Giannis Antetokounmpo | MIA | PF/F/UTIL | 11200 | 61.4 | 77.0 | 100.5 | 0.818 | 5.48 |
| Bam Adebayo | MIA | C/UTIL | 8400 | 48.7 | 62.75 | 84.5 | 0.614 | 5.80 |
| Scottie Barnes | TOR | PG/SF/F/G/UTIL | 9700 | 46.9 | 60.5 | 81.75 | 0.25 | 4.83 |
| Julius Randle | BKN | PF/F/UTIL | 7400 | 42.0 | 54.75 | 75.5 | 0.22 | 5.68 |
| Pascal Siakam | IND | PF/F/UTIL | 7600 | 39.9 | 52.25 | 71.75 | 0.189 | 5.24 |
| Yaxel Lendeborg | GS | SF/PF/F/UTIL | 8700 | 38.9 | 51.25 | 70.75 | 0.253 | 4.47 |
| Josh Giddey | CHI | PG/G/UTIL | 7700 | 38.1 | 51.25 | 70.5 | 0.437 | 4.95 |
| Michael Porter Jr. | BKN | SG/SF/F/G/UTIL | 7300 | 38.0 | 50.0 | 68.75 | 0.225 | 5.21 |
| Zion Williamson | NO | PF/F/UTIL | 7900 | 37.8 | 49.75 | 69.0 | 0.139 | 4.79 |
| Davion Mitchell | MIA | PG/G/UTIL | 6900 | 36.4 | 48.54 | 67.0 | 0.364 | 5.28 |
| Immanuel Quickley | TOR | PG/G/UTIL | 7500 | 36.0 | 47.75 | 66.5 | 0.218 | 4.80 |
| Stephen Curry | GS | PG/G/UTIL | 8200 | 35.9 | 47.25 | 65.25 | 0.046 | 4.38 |
| Jeremiah Fears | NO | PG/G/UTIL | 7300 | 35.4 | 47.25 | 66.25 | 0.174 | 4.84 |
| RJ Barrett | TOR | SG/G/UTIL | 8000 | 34.6 | 46.25 | 64.25 | 0.137 | 4.33 |
| Matas Buzelis | CHI | PF/F/UTIL | 6500 | 34.0 | 45.0 | 63.5 | 0.109 | 5.24 |

## Lineups

```
#1   $50000  mean  272.5  p90  314.0  PG: Davion Mitchell | SG: Mikel Brown Jr. | SF: Klay Thompson | PF: Julius Randle | C: Bam Adebayo | G: Pelle Larsson | F: Matas Buzelis | UTIL: Jalen Smith
#2   $50000  mean  274.1  p90  314.3  PG: Tre Jones | SG: Mikel Brown Jr. | SF: Michael Porter Jr. | PF: Julius Randle | C: Bam Adebayo | G: Pelle Larsson | F: Jalen Smith | UTIL: Ivica Zubac
#3   $50000  mean  270.5  p90  309.9  PG: Mikel Brown Jr. | SG: Klay Thompson | SF: Aaron Nesmith | PF: Giannis Antetokounmpo | C: Bam Adebayo | G: Pelle Larsson | F: Julius Randle | UTIL: Al Horford
#4   $49800  mean  269.2  p90  309.3  PG: Davion Mitchell | SG: Pelle Larsson | SF: Aaron Nesmith | PF: Julius Randle | C: Bam Adebayo | G: Tre Jones | F: Jalen Smith | UTIL: Day'Ron Sharpe
#5   $50000  mean  270.4  p90  309.5  PG: Davion Mitchell | SG: Mikel Brown Jr. | SF: Aaron Nesmith | PF: Pascal Siakam | C: Bam Adebayo | G: Tre Jones | F: Jalen Smith | UTIL: Ivica Zubac
#6   $50000  mean  267.9  p90  309.6  PG: Josh Giddey | SG: Mikel Brown Jr. | SF: Danny Wolf | PF: Julius Randle | C: Bam Adebayo | G: Pelle Larsson | F: Jalen Smith | UTIL: Day'Ron Sharpe
#7   $50000  mean  268.4  p90  308.9  PG: Mikel Brown Jr. | SG: Michael Porter Jr. | SF: Aaron Nesmith | PF: Pascal Siakam | C: Bam Adebayo | G: Pelle Larsson | F: Jalen Smith | UTIL: Day'Ron Sharpe
#8   $49900  mean  267.3  p90  307.6  PG: Davion Mitchell | SG: Mikel Brown Jr. | SF: Michael Porter Jr. | PF: Julius Randle | C: Day'Ron Sharpe | G: Pelle Larsson | F: Matas Buzelis | UTIL: Ivica Zubac
#9   $50000  mean  265.7  p90  306.1  PG: Davion Mitchell | SG: Michael Porter Jr. | SF: Aaron Nesmith | PF: Julius Randle | C: Jalen Smith | G: Klay Thompson | F: Matas Buzelis | UTIL: Ivica Zubac
#10  $50000  mean  259.8  p90  299.2  PG: Davion Mitchell | SG: Michael Porter Jr. | SF: Klay Thompson | PF: Pascal Siakam | C: Day'Ron Sharpe | G: Tre Jones | F: Matas Buzelis | UTIL: Aaron Nesmith
#11  $49800  mean  259.8  p90  300.1  PG: Davion Mitchell | SG: Egor Demin | SF: Klay Thompson | PF: Giannis Antetokounmpo | C: Day'Ron Sharpe | G: Tre Jones | F: Aaron Nesmith | UTIL: Ivica Zubac
#12  $50000  mean  258.8  p90  297.6  PG: Tre Jones | SG: Klay Thompson | SF: Michael Porter Jr. | PF: Giannis Antetokounmpo | C: Ivica Zubac | G: Kelly Oubre Jr. | F: Matas Buzelis | UTIL: Al Horford
#13  $50000  mean  256.5  p90  296.7  PG: Josh Giddey | SG: Michael Porter Jr. | SF: Klay Thompson | PF: Pascal Siakam | C: Day'Ron Sharpe | G: Tre Jones | F: Danny Wolf | UTIL: Ivica Zubac
#14  $50000  mean  250.1  p90  288.2  PG: Egor Demin | SG: Buddy Hield | SF: Danny Wolf | PF: Giannis Antetokounmpo | C: Charles Bassey | G: Ja'Kobe Walter | F: Pascal Siakam | UTIL: Matas Buzelis
#15  $50000  mean  248.8  p90  287.7  PG: Josh Giddey | SG: Kelly Oubre Jr. | SF: Danny Wolf | PF: Giannis Antetokounmpo | C: Moussa Diabate | G: Egor Demin | F: Matas Buzelis | UTIL: Charles Bassey
#16  $50000  mean  248.3  p90  286.5  PG: Immanuel Quickley | SG: Buddy Hield | SF: Danny Wolf | PF: Giannis Antetokounmpo | C: Moussa Diabate | G: Egor Demin | F: Pascal Siakam | UTIL: Al Horford
#17  $49900  mean  247.3  p90  286.9  PG: Josh Giddey | SG: Ja'Kobe Walter | SF: Danny Wolf | PF: Giannis Antetokounmpo | C: Charles Bassey | G: Kelly Oubre Jr. | F: Pascal Siakam | UTIL: Al Horford
#18  $49900  mean  238.8  p90  277.0  PG: Josh Giddey | SG: Kelly Oubre Jr. | SF: Buddy Hield | PF: Zion Williamson | C: Moussa Diabate | G: Jeremiah Fears | F: Derik Queen | UTIL: Charles Bassey
#19  $50000  mean  239.8  p90  276.9  PG: Josh Giddey | SG: Egor Demin | SF: Buddy Hield | PF: Zion Williamson | C: Charles Bassey | G: Immanuel Quickley | F: Danny Wolf | UTIL: Jeremiah Fears
#20  $50000  mean  239.1  p90  278.2  PG: Josh Giddey | SG: Trey Murphy III | SF: Buddy Hield | PF: Zion Williamson | C: Charles Bassey | G: Immanuel Quickley | F: Derik Queen | UTIL: Al Horford
```

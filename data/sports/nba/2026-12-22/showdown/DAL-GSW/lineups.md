# NBA Showdown DAL @ GSW (2026-12-22): 1 lineups

Projections: props (odds api 1 games / 6 credits (12 players), kalshi (12 players)); 23 players projected, 22 in the pool. Sims 10,000. Rank: mean. Stand-in field 5,000 (softmax T 10).

| # | CPT | UTIL | Salary | Mean | p90 | Win % | Cash % | Est. copies | Copies (trained) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Cooper Flagg | Yaxel Lendeborg, Charles Bassey, Gui Santos, Brandon Williams, Morez Johnson | $49,900 | 229.9 | 278.1 | 0.15% | 77.9% | 12.8 | 78 |

Captains: Cooper Flagg x1
Chance one of these 1 wins the stand-in field (ties split): 0.15% (one random entry: 0.020%).
Win/cash/Est. copies come from a softmax stand-in field, so treat them as rough. Copies (trained) is the model fitted to real DK NBA Showdown fields, for a 5,000-entry room with 150 max entries (real rooms duplicate far more than the stand-in says).

## Players

| player | team | pos | status | salary | CPT salary | proj | p90 | p99 | source |
|---|---|---|---|---|---|---|---|---|---|
| Cooper Flagg | DAL | PG/SF |  | 13400 | 20100 | 58.9 | 79.5 | 98.8 | props_partial |
| Yaxel Lendeborg | GSW | PF |  | 10200 | 15300 | 41.3 | 58.5 | 74.0 | props_partial |
| Brandin Podziemski | GSW | PG/SG |  | 8600 | 12900 | 35.2 | 50.8 | 66.0 | props_partial |
| Charles Bassey | GSW | C |  | 6600 | 9900 | 28.7 | 43.0 | 55.8 | props_partial |
| Daniel Gafford | DAL | C |  | 8200 | 12300 | 27.7 | 41.8 | 55.2 | props_partial |
| Gui Santos | GSW | SF |  | 4800 | 7200 | 24.6 | 37.2 | 49.8 | props_partial |
| Brandon Williams | GSW | PG |  | 3600 | 5400 | 23.8 | 36.4 | 48.9 | props_partial |
| Morez Johnson | DAL | PF/C |  | 4600 | 6900 | 23.3 | 35.9 | 47.9 | props_partial |
| Naji Marshall | DAL | SF/PF |  | 5800 | 8700 | 22.0 | 33.9 | 45.4 | props_partial |
| Santi Aldama | DAL | PF/C |  | 5000 | 7500 | 21.9 | 34.0 | 45.5 | props_partial |
| Zaccharie Risacher | DAL | SG/SF |  | 5200 | 7800 | 21.8 | 33.8 | 44.7 | props_partial |
| Caleb Martin | DAL | SG |  | 4400 | 6600 | 19.1 | 30.4 | 42.1 | props_partial |
| Gary Payton II | GSW | SG/SF |  | 4200 | 6300 | 16.3 | 24.5 | 31.7 | fallback +9% min |
| Walter Clayton Jr. | DAL | PG |  | 3200 | 4800 | 12.4 | 18.7 | 24.1 | fallback |
| Will Richard | GSW | SG/SF |  | 3000 | 4500 | 10.9 | 16.4 | 21.4 | fallback +9% min |
| Georges Niang | GSW | SF/PF |  | 2800 | 4200 | 10.6 | 15.8 | 20.5 | fallback +11% min |
| Moussa Cisse | DAL | C |  | 2200 | 3300 | 6.6 | 10.0 | 13.0 | fallback |
| L.J. Cryer | GSW | PG |  | 1600 | 2400 | 6.5 | 9.7 | 12.6 | fallback +9% min |
| Max Christie | DAL | SG/SF |  | 2600 | 3900 | 6.4 | 9.6 | 12.4 | fallback |
| Malevy Leons | GSW | SF/PF |  | 1400 | 2100 | 2.9 | 4.3 | 5.6 | fallback |
| Graham Ike | GSW | C |  | 1000 | 1500 | 2.8 | 4.2 | 5.4 | fallback |
| Marcus Sasser | DAL | PG |  | 2000 | 3000 | 2.7 | 4.1 | 5.3 | fallback |

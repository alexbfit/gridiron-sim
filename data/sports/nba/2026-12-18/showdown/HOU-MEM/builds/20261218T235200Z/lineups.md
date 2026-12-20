# NBA Showdown HOU @ MEM (2026-12-18): 20 lineups

Projections: props (odds api 1 games / 6 credits (15 players), kalshi (15 players)); 27 players projected, 26 in the pool. Sims 10,000. Rank: mean. Stand-in field 5,000 (softmax T 10).

| # | CPT | UTIL | Salary | Mean | p90 | Win % | Cash % | Est. copies | Copies (trained) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Alperen Sengun | Cedric Coward, Kevin Durant, Fred VanVleet, Jerami Grant, Clint Capela | $50,000 | 201.7 | 246.1 | 0.18% | 60.8% | 1.6 | 37 |
| 2 | Clint Capela | Alperen Sengun, Cedric Coward, Kevin Durant, Cam Spencer, Fred VanVleet | $50,000 | 201.2 | 242.7 | 0.07% | 60.8% | 1.5 | 15 |
| 3 | Alperen Sengun | Cedric Coward, Cam Spencer, Jabari Smith Jr., Jerami Grant, Clint Capela | $49,800 | 200.6 | 244.9 | 0.38% | 57.7% | 1.3 | 30 |
| 4 | Alperen Sengun | Cedric Coward, Kevin Durant, Zach Edey, Isaiah Stewart, Clint Capela | $49,800 | 200.3 | 245.5 | 0.12% | 56.9% | 1.3 | 29 |
| 5 | Alperen Sengun | Cedric Coward, Cam Spencer, Fred VanVleet, Jerami Grant, Clint Capela | $49,400 | 199.9 | 244.0 | 0.14% | 55.9% | 1.1 | 22 |
| 6 | Alperen Sengun | Cedric Coward, Kevin Durant, Cam Spencer, Clint Capela, Jahmai Mashack | $49,800 | 199.8 | 244.8 | 0.13% | 56.8% | 1.2 | 53 |
| 7 | Alperen Sengun | Cedric Coward, Amen Thompson, Jabari Smith Jr., Jerami Grant, Clint Capela | $50,000 | 199.8 | 244.6 | 0.17% | 56.2% | 1.3 | 21 |
| 8 | Clint Capela | Alperen Sengun, Cedric Coward, Cam Spencer, Amen Thompson, Jabari Smith Jr. | $50,000 | 199.3 | 240.6 | 0.15% | 54.5% | 1.2 | 13 |
| 9 | Alperen Sengun | Cedric Coward, Amen Thompson, Fred VanVleet, Jerami Grant, Clint Capela | $49,600 | 199.1 | 243.7 | 0.05% | 53.7% | 1.1 | 21 |
| 10 | Alperen Sengun | Cedric Coward, Kevin Durant, Zach Edey, Javon Small, Clint Capela | $49,600 | 199.0 | 243.4 | 0.09% | 53.5% | 1.1 | 26 |
| 11 | Alperen Sengun | Cedric Coward, Kevin Durant, Cam Spencer, Clint Capela, Bogdan Bogdanovic | $49,000 | 199.0 | 243.7 | 0.12% | 54.5% | 0.9 | 10 |
| 12 | Alperen Sengun | Cedric Coward, Jabari Smith Jr., Fred VanVleet, Zach Edey, Clint Capela | $50,000 | 198.9 | 242.9 | 0.33% | 53.3% | 1.2 | 16 |
| 13 | Alperen Sengun | Cedric Coward, Kevin Durant, Amen Thompson, Clint Capela, Jahmai Mashack | $50,000 | 198.9 | 243.2 | 0.03% | 54.3% | 1.2 | 34 |
| 14 | Cedric Coward | Alperen Sengun, Kevin Durant, Jabari Smith Jr., Jerami Grant, Clint Capela | $49,700 | 198.9 | 242.0 | 0.12% | 53.3% | 1.1 | 27 |
| 15 | Alperen Sengun | Cedric Coward, Kevin Durant, Zach Edey, Jerami Grant, Clint Capela | $48,800 | 198.7 | 243.7 | 0.16% | 52.3% | 0.8 | 6 |
| 16 | Clint Capela | Alperen Sengun, Cedric Coward, Cam Spencer, Amen Thompson, Fred VanVleet | $49,600 | 198.6 | 239.6 | 0.03% | 52.9% | 1.0 | 6 |
| 17 | Alperen Sengun | Cedric Coward, Cam Spencer, Zach Edey, Isaiah Stewart, Clint Capela | $49,200 | 198.6 | 244.0 | 0.15% | 53.0% | 0.9 | 12 |
| 18 | Cedric Coward | Alperen Sengun, Kevin Durant, Cam Spencer, Clint Capela, Taylor Hendricks | $49,900 | 198.6 | 241.0 | 0.16% | 53.1% | 1.1 | 24 |
| 19 | Alperen Sengun | Kevin Durant, Cam Spencer, Fred VanVleet, Isaiah Stewart, Clint Capela | $49,800 | 198.4 | 242.8 | 0.18% | 52.2% | 1.1 | 25 |
| 20 | Kevin Durant | Alperen Sengun, Cam Spencer, Amen Thompson, Jerami Grant, Clint Capela | $49,800 | 198.3 | 242.1 | 0.10% | 51.3% | 1.1 | 32 |

Captains: Alperen Sengun x14, Clint Capela x3, Cedric Coward x2, Kevin Durant x1
Chance one of these 20 wins the stand-in field (ties split): 2.68% (one random entry: 0.020%).
Win/cash/Est. copies come from a softmax stand-in field, so treat them as rough. Copies (trained) is the model fitted to real DK NBA Showdown fields, for a 5,000-entry room with 150 max entries (real rooms duplicate far more than the stand-in says).
**Injury tags at build time:** Quinten Post (Q), in 0 of 20 lineups. Re-run after news (push data/sports/nba/SHOWDOWN_REQUEST or dispatch with --exclude "Name").

## Players

| player | team | pos | status | salary | CPT salary | proj | p90 | p99 | source |
|---|---|---|---|---|---|---|---|---|---|
| Alperen Sengun | HOU | PF/C |  | 11600 | 17400 | 46.4 | 65.2 | 81.5 | props_partial |
| Cedric Coward | MEM | SG |  | 10200 | 15300 | 39.3 | 55.7 | 70.4 | props_partial |
| Kevin Durant | HOU | SF |  | 9600 | 14400 | 36.1 | 51.4 | 65.8 | props_partial |
| Cam Spencer | MEM | PG/SG |  | 9000 | 13500 | 34.3 | 50.3 | 63.5 | props_partial |
| Amen Thompson | HOU | PG/SG |  | 9200 | 13800 | 33.4 | 49.0 | 63.3 | props_partial |
| Jabari Smith Jr. | HOU | SF/PF |  | 7600 | 11400 | 27.4 | 41.0 | 54.7 | props_partial |
| Fred VanVleet | HOU | PG |  | 7200 | 10800 | 26.7 | 40.3 | 53.6 | props_partial |
| Zach Edey | MEM | C |  | 6000 | 9000 | 23.6 | 36.4 | 48.5 | props_partial |
| Tari Eason | HOU | SF/PF |  | 6400 | 9600 | 19.4 | 30.6 | 41.9 | props_partial |
| Isaiah Stewart | MEM | C |  | 5000 | 7500 | 19.4 | 30.8 | 42.1 | props_partial |
| Javon Small | MEM | PG/SG |  | 4800 | 7200 | 18.1 | 27.2 | 34.7 | fallback |
| Jerami Grant | MEM | SF/PF |  | 4000 | 6000 | 17.7 | 28.3 | 38.8 | props_partial |
| Kris Murray | MEM | PF |  | 5800 | 8700 | 17.5 | 28.7 | 39.7 | props_partial |
| Jaylen Wells | MEM | SF |  | 5400 | 8100 | 16.9 | 27.6 | 38.2 | props_partial |
| Marcus Smart | HOU | PG/SG |  | 4400 | 6600 | 14.9 | 24.6 | 35.2 | props_partial |
| Reed Sheppard | HOU | PG/SG |  | 3800 | 5700 | 13.6 | 22.8 | 32.1 | props_partial |
| Scotty Pippen Jr. | MEM | PG |  | 3400 | 5100 | 12.6 | 19.0 | 24.8 | fallback |
| Clint Capela | HOU | C |  | 1600 | 2400 | 12.3 | 18.4 | 23.9 | fallback +19% min |
| Taylor Hendricks | MEM | SF/PF |  | 2800 | 4200 | 10.5 | 15.8 | 20.4 | fallback |
| Jahmai Mashack | MEM | PG/SG |  | 2000 | 3000 | 8.2 | 12.3 | 16.1 | fallback |
| Bogdan Bogdanovic | HOU | SF |  | 1200 | 1800 | 7.4 | 11.1 | 14.2 | fallback +14% min |
| Bruce Thornton | HOU | PG/SG |  | 1000 | 1500 | 5.5 | 8.2 | 10.6 | fallback |
| Isaiah Crawford | HOU | SF/PF |  | 1000 | 1500 | 4.2 | 6.2 | 8.1 | fallback |
| Olivier-Maxence Prosper | MEM | SF/PF |  | 1000 | 1500 | 3.5 | 5.2 | 6.7 | fallback |
| Jae'Sean Tate | HOU | SF/PF |  | 1000 | 1500 | 3.3 | 4.9 | 6.3 | fallback |
| Quinten Post | MEM | C | Q | 1000 | 1500 | 2.3 | 3.4 | 4.4 | fallback |

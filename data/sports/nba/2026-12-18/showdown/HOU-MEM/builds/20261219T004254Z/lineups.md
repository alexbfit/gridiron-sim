# NBA Showdown HOU @ MEM (2026-12-18): 20 lineups

Projections: props (odds api 1 games / 6 credits (15 players), kalshi (15 players)); 15 players projected, 15 in the pool. Sims 10,000. Rank: mean. Stand-in field 5,000 (softmax T 10).

| # | CPT | UTIL | Salary | Mean | p90 | Win % | Cash % | Est. copies | Copies (trained) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Jerami Grant | Alperen Sengun, Cedric Coward, Cam Spencer, Fred VanVleet, Zach Edey | $50,000 | 196.2 | 240.3 | 0.06% | 51.5% | 5.3 | 56 |
| 2 | Alperen Sengun | Cedric Coward, Fred VanVleet, Zach Edey, Isaiah Stewart, Jerami Grant | $49,800 | 195.2 | 240.1 | 0.08% | 49.6% | 4.5 | 93 |
| 3 | Alperen Sengun | Cedric Coward, Kevin Durant, Isaiah Stewart, Jerami Grant, Reed Sheppard | $50,000 | 194.5 | 238.8 | 0.13% | 47.7% | 4.5 | 36 |
| 4 | Kevin Durant | Alperen Sengun, Cam Spencer, Zach Edey, Isaiah Stewart, Jerami Grant | $50,000 | 194.3 | 238.1 | 0.10% | 46.5% | 4.4 | 47 |
| 5 | Cedric Coward | Alperen Sengun, Cam Spencer, Zach Edey, Jerami Grant, Reed Sheppard | $49,700 | 194.1 | 238.0 | 0.04% | 46.9% | 4.0 | 16 |
| 6 | Jerami Grant | Alperen Sengun, Cedric Coward, Kevin Durant, Jabari Smith Jr., Isaiah Stewart | $50,000 | 194.0 | 236.4 | 0.10% | 46.0% | 4.2 | 18 |
| 7 | Alperen Sengun | Kevin Durant, Cam Spencer, Zach Edey, Jerami Grant, Reed Sheppard | $49,800 | 194.0 | 239.2 | 0.07% | 46.6% | 4.0 | 35 |
| 8 | Alperen Sengun | Cedric Coward, Cam Spencer, Isaiah Stewart, Jerami Grant, Marcus Smart | $50,000 | 194.0 | 237.7 | 0.08% | 46.9% | 4.2 | 38 |
| 9 | Kevin Durant | Alperen Sengun, Cedric Coward, Zach Edey, Jerami Grant, Reed Sheppard | $50,000 | 193.7 | 237.1 | 0.08% | 45.4% | 4.1 | 37 |
| 10 | Cam Spencer | Alperen Sengun, Kevin Durant, Zach Edey, Isaiah Stewart, Jerami Grant | $49,700 | 193.6 | 237.8 | 0.05% | 45.0% | 3.8 | 39 |
| 11 | Jerami Grant | Alperen Sengun, Kevin Durant, Cam Spencer, Jabari Smith Jr., Zach Edey | $49,800 | 193.4 | 236.4 | 0.03% | 44.5% | 3.8 | 26 |
| 12 | Jerami Grant | Alperen Sengun, Cedric Coward, Kevin Durant, Fred VanVleet, Isaiah Stewart | $49,600 | 193.3 | 234.8 | 0.03% | 44.0% | 3.6 | 14 |
| 13 | Isaiah Stewart | Alperen Sengun, Cedric Coward, Cam Spencer, Jabari Smith Jr., Jerami Grant | $49,900 | 193.2 | 234.4 | 0.03% | 43.9% | 3.8 | 22 |
| 14 | Alperen Sengun | Cedric Coward, Cam Spencer, Isaiah Stewart, Jerami Grant, Reed Sheppard | $49,400 | 193.1 | 236.9 | 0.02% | 44.8% | 3.3 | 16 |
| 15 | Zach Edey | Alperen Sengun, Cedric Coward, Kevin Durant, Isaiah Stewart, Jerami Grant | $49,400 | 193.1 | 235.9 | 0.05% | 43.6% | 3.3 | 21 |
| 16 | Fred VanVleet | Alperen Sengun, Kevin Durant, Cam Spencer, Isaiah Stewart, Jerami Grant | $50,000 | 192.7 | 235.4 | 0.04% | 42.9% | 3.7 | 23 |
| 17 | Jerami Grant | Alperen Sengun, Kevin Durant, Cam Spencer, Fred VanVleet, Zach Edey | $49,400 | 192.7 | 235.6 | 0.05% | 42.8% | 3.2 | 18 |
| 18 | Jerami Grant | Alperen Sengun, Cedric Coward, Cam Spencer, Jabari Smith Jr., Isaiah Stewart | $49,400 | 192.5 | 234.7 | 0.01% | 42.5% | 3.2 | 12 |
| 19 | Isaiah Stewart | Alperen Sengun, Cedric Coward, Cam Spencer, Fred VanVleet, Jerami Grant | $49,500 | 192.5 | 235.1 | 0.04% | 42.3% | 3.2 | 12 |
| 20 | Cedric Coward | Alperen Sengun, Jabari Smith Jr., Zach Edey, Isaiah Stewart, Jerami Grant | $49,500 | 192.5 | 235.5 | 0.13% | 43.3% | 3.2 | 14 |

Captains: Jerami Grant x6, Alperen Sengun x5, Kevin Durant x2, Cedric Coward x2, Isaiah Stewart x2, Cam Spencer x1, Zach Edey x1, Fred VanVleet x1
Chance one of these 20 wins the stand-in field (ties split): 1.21% (one random entry: 0.020%).
Win/cash/Est. copies come from a softmax stand-in field, so treat them as rough. Copies (trained) is the model fitted to real DK NBA Showdown fields, for a 5,000-entry room with 150 max entries (real rooms duplicate far more than the stand-in says).

## Players

| player | team | pos | status | salary | CPT salary | proj | p90 | p99 | source |
|---|---|---|---|---|---|---|---|---|---|
| Alperen Sengun | HOU | PF/C |  | 11600 | 17400 | 46.0 | 64.3 | 81.4 | props_partial |
| Cedric Coward | MEM | SG |  | 10200 | 15300 | 39.2 | 55.6 | 70.4 | props_partial |
| Kevin Durant | HOU | SF |  | 9600 | 14400 | 35.7 | 51.0 | 65.7 | props_partial |
| Cam Spencer | MEM | PG/SG |  | 9000 | 13500 | 34.2 | 50.1 | 63.9 | props_partial |
| Amen Thompson | HOU | PG/SG |  | 9200 | 13800 | 32.4 | 47.7 | 62.7 | props_partial |
| Jabari Smith Jr. | HOU | SF/PF |  | 7600 | 11400 | 27.2 | 40.8 | 54.4 | props_partial |
| Fred VanVleet | HOU | PG |  | 7200 | 10800 | 26.5 | 40.2 | 53.4 | props_partial |
| Zach Edey | MEM | C |  | 6000 | 9000 | 23.5 | 36.6 | 47.9 | props_partial |
| Tari Eason | HOU | SF/PF |  | 6400 | 9600 | 19.4 | 30.5 | 41.7 | props_partial |
| Isaiah Stewart | MEM | C |  | 5000 | 7500 | 19.2 | 30.3 | 41.1 | props_partial |
| Kris Murray | MEM | PF |  | 5800 | 8700 | 17.9 | 29.1 | 40.1 | props_partial |
| Jerami Grant | MEM | SF/PF |  | 4000 | 6000 | 17.8 | 28.5 | 39.3 | props_partial |
| Jaylen Wells | MEM | SF |  | 5400 | 8100 | 16.8 | 27.4 | 38.5 | props_partial |
| Marcus Smart | HOU | PG/SG |  | 4400 | 6600 | 14.6 | 24.4 | 34.4 | props_partial |
| Reed Sheppard | HOU | PG/SG |  | 3800 | 5700 | 13.7 | 23.2 | 32.8 | props_partial |

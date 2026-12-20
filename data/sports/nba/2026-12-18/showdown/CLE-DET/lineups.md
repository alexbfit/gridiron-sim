# NBA Showdown CLE @ DET (2026-12-18): 20 lineups

Projections: props (odds api 1 games / 6 credits (16 players), kalshi (13 players)); 26 players projected, 26 in the pool. Sims 10,000. Rank: mean. Stand-in field 5,000 (softmax T 10).

| # | CPT | UTIL | Salary | Mean | p90 | Win % | Cash % | Est. copies | Copies (trained) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Donovan Mitchell | Evan Mobley, James Harden, Ausar Thompson, Daniss Jenkins, Thomas Bryant | $50,000 | 209.6 | 255.7 | 0.13% | 67.4% | 5.0 | 141 |
| 2 | Evan Mobley | James Harden, Ausar Thompson, Daniss Jenkins, Jalen Duren, Duncan Robinson | $49,900 | 209.3 | 256.3 | 0.11% | 62.9% | 4.7 | 78 |
| 3 | Ausar Thompson | Evan Mobley, James Harden, Daniss Jenkins, Jalen Duren, Duncan Robinson | $50,000 | 209.2 | 257.1 | 0.07% | 62.7% | 4.8 | 78 |
| 4 | Daniss Jenkins | Donovan Mitchell, Evan Mobley, James Harden, Ausar Thompson, Ronald Holland II | $50,000 | 208.3 | 252.9 | 0.18% | 61.9% | 4.4 | 55 |
| 5 | Evan Mobley | Donovan Mitchell, James Harden, Ausar Thompson, Daniss Jenkins, Thomas Bryant | $49,100 | 208.0 | 253.3 | 0.04% | 62.2% | 3.4 | 17 |
| 6 | James Harden | Donovan Mitchell, Evan Mobley, Ausar Thompson, Daniss Jenkins, Thomas Bryant | $49,400 | 207.9 | 254.1 | 0.05% | 61.6% | 3.6 | 29 |
| 7 | Ausar Thompson | Donovan Mitchell, Evan Mobley, James Harden, Daniss Jenkins, Thomas Bryant | $49,200 | 207.9 | 253.7 | 0.06% | 61.4% | 3.4 | 15 |
| 8 | Daniss Jenkins | Evan Mobley, James Harden, Ausar Thompson, Jalen Duren, Duncan Robinson | $49,600 | 207.3 | 253.3 | 0.09% | 57.8% | 3.6 | 22 |
| 9 | Duncan Robinson | Donovan Mitchell, Evan Mobley, Ausar Thompson, Daniss Jenkins, Jalen Duren | $50,000 | 206.9 | 251.7 | 0.05% | 57.2% | 3.8 | 29 |
| 10 | Evan Mobley | Donovan Mitchell, James Harden, Ausar Thompson, Jalen Duren, Ronald Holland II | $49,500 | 206.7 | 251.6 | 0.22% | 57.7% | 3.3 | 16 |
| 11 | James Harden | Donovan Mitchell, Evan Mobley, Ausar Thompson, Jalen Duren, Ronald Holland II | $49,800 | 206.7 | 251.9 | 0.04% | 57.5% | 3.5 | 14 |
| 12 | Ausar Thompson | Donovan Mitchell, Evan Mobley, James Harden, Jalen Duren, Ronald Holland II | $49,600 | 206.6 | 252.1 | 0.06% | 56.7% | 3.3 | 16 |
| 13 | Evan Mobley | Donovan Mitchell, James Harden, Ausar Thompson, Daniss Jenkins, Craig Porter Jr. | $49,900 | 206.5 | 251.6 | 0.03% | 57.5% | 3.6 | 24 |
| 14 | Ausar Thompson | Donovan Mitchell, Evan Mobley, James Harden, Daniss Jenkins, Craig Porter Jr. | $50,000 | 206.3 | 252.1 | 0.03% | 56.9% | 3.6 | 25 |
| 15 | Evan Mobley | Donovan Mitchell, James Harden, Ausar Thompson, Daniss Jenkins, Ebuka Okorie | $49,500 | 206.2 | 250.8 | 0.01% | 56.7% | 3.1 | 11 |
| 16 | James Harden | Donovan Mitchell, Evan Mobley, Ausar Thompson, Daniss Jenkins, Ebuka Okorie | $49,800 | 206.1 | 252.0 | 0.02% | 56.3% | 3.4 | 16 |
| 17 | Daniss Jenkins | Evan Mobley, James Harden, Ausar Thompson, Jalen Duren, John Collins | $50,000 | 206.1 | 252.1 | 0.07% | 55.2% | 3.5 | 36 |
| 18 | Ausar Thompson | Donovan Mitchell, Evan Mobley, James Harden, Daniss Jenkins, Ebuka Okorie | $49,600 | 206.1 | 251.4 | 0.01% | 56.0% | 3.2 | 10 |
| 19 | Donovan Mitchell | Evan Mobley, James Harden, Ausar Thompson, Jalen Duren, Thomas Bryant | $49,200 | 206.0 | 251.2 | 0.03% | 56.1% | 2.9 | 24 |
| 20 | Daniss Jenkins | Donovan Mitchell, Evan Mobley, James Harden, Ausar Thompson, Thomas Bryant | $48,800 | 206.0 | 251.1 | 0.03% | 55.4% | 2.6 | 6 |

Captains: Evan Mobley x5, Ausar Thompson x5, Daniss Jenkins x4, James Harden x3, Donovan Mitchell x2, Duncan Robinson x1
Chance one of these 20 wins the stand-in field (ties split): 1.34% (one random entry: 0.020%).
Win/cash/Est. copies come from a softmax stand-in field, so treat them as rough. Copies (trained) is the model fitted to real DK NBA Showdown fields, for a 5,000-entry room with 150 max entries (real rooms duplicate far more than the stand-in says).
**Injury tags at build time:** Isaiah Joe (Q), in 0 of 20 lineups. Re-run after news (push data/sports/nba/SHOWDOWN_REQUEST or dispatch with --exclude "Name").

## Players

| player | team | pos | status | salary | CPT salary | proj | p90 | p99 | source |
|---|---|---|---|---|---|---|---|---|---|
| Donovan Mitchell | CLE | SG |  | 10000 | 15000 | 39.1 | 55.1 | 70.2 | props_partial |
| Evan Mobley | CLE | PF/C |  | 8200 | 12300 | 35.8 | 51.6 | 66.1 | props_partial |
| James Harden | CLE | PG |  | 8800 | 13200 | 35.7 | 51.4 | 66.5 | props_partial |
| Ausar Thompson | DET | PF |  | 8400 | 12600 | 35.6 | 52.4 | 67.7 | props_partial |
| Daniss Jenkins | DET | PG/SG |  | 7600 | 11400 | 31.8 | 46.8 | 59.6 | props_partial |
| Jalen Duren | DET | C |  | 6800 | 10200 | 28.2 | 42.2 | 55.3 | props_partial |
| Jarrett Allen | CLE | C |  | 7400 | 11100 | 26.6 | 40.6 | 53.1 | props_partial |
| Duncan Robinson | DET | SG/SF |  | 6000 | 9000 | 24.3 | 36.8 | 48.9 | props_partial |
| John Collins | DET | PF/C |  | 6400 | 9600 | 23.1 | 35.2 | 47.1 | props_partial |
| Isaiah Joe | DET | SG/SF | Q | 7000 | 10500 | 22.9 | 35.0 | 46.3 | props_partial |
| Kevin Huerter | DET | SG/SF |  | 5600 | 8400 | 18.1 | 29.0 | 39.6 | props_partial |
| Peyton Watson | CLE | SF/PF |  | 5800 | 8700 | 16.9 | 27.4 | 38.1 | props_partial |
| Sam Merrill | CLE | SG |  | 4800 | 7200 | 16.5 | 26.9 | 38.2 | props_partial |
| Ronald Holland II | DET | SF/PF |  | 3200 | 4800 | 14.5 | 21.8 | 28.1 | fallback |
| Meleek Thomas | CLE | PG/SF |  | 4400 | 6600 | 13.5 | 22.7 | 32.6 | props_partial |
| Tolu Smith | DET | C |  | 3600 | 5400 | 13.4 | 22.5 | 32.1 | props_partial |
| Thomas Bryant | CLE | C |  | 2000 | 3000 | 12.1 | 18.3 | 23.9 | fallback |
| Craig Porter Jr. | CLE | PG |  | 2800 | 4200 | 10.6 | 15.9 | 20.7 | fallback |
| Ebuka Okorie | DET | PG |  | 2400 | 3600 | 10.3 | 15.5 | 20.1 | fallback |
| Chaz Lanier | DET | SG/SF |  | 3000 | 4500 | 10.0 | 15.0 | 19.6 | fallback |
| Jaylon Tyson | CLE | PF |  | 4000 | 6000 | 7.2 | 10.8 | 13.9 | fallback |
| Mario Hezonja | CLE | SF/PF |  | 1000 | 1500 | 7.1 | 10.7 | 13.8 | fallback |
| Norchad Omier | CLE | SF/PF |  | 1000 | 1500 | 6.8 | 10.1 | 13.2 | fallback |
| Tyrese Proctor | CLE | PG |  | 1600 | 2400 | 4.5 | 6.7 | 8.6 | fallback |
| Zack Austin | CLE | SF |  | 1000 | 1500 | 2.5 | 3.8 | 4.9 | fallback |
| Isaac Jones | DET | PF/C |  | 1000 | 1500 | 2.0 | 3.1 | 4.0 | fallback |

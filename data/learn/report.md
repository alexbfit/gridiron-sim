# Learning loop report (2026-12-10)

Weeks graded: 2026-03 to 2026-13 (11). Champion = today's live constants (props weight 0.85, no-market discounts {'QB': 0.15, 'RB': 0.8, 'WR': 0.4, 'TE': 0.5}).

## Projection scoreboard (within-game Spearman, relevant players)

| Week | Live | Raw sim | Props only | Live MAE | Live bias | Sim below p10 | Sim above p90 | GPP best pts | GPP top-1% |
|---|---|---|---|---|---|---|---|---|---|
| 2026-03 | 0.608 | 0.554 | 0.616 | 5.10 | -0.07 | 0.061 | 0.131 | - | - |
| 2026-04 | 0.539 | 0.488 | 0.532 | 5.54 | -0.24 | 0.065 | 0.12 | - | - |
| 2026-05 | 0.506 | 0.466 | 0.508 | 5.80 | -0.17 | 0.1 | 0.141 | - | - |
| 2026-06 | 0.470 | 0.439 | 0.426 | 5.22 | -0.05 | 0.07 | 0.134 | - | - |
| 2026-07 | 0.580 | 0.497 | 0.573 | 5.48 | +0.01 | 0.097 | 0.143 | - | - |
| 2026-08 | 0.466 | 0.433 | 0.412 | 5.99 | -0.24 | 0.098 | 0.156 | - | - |
| 2026-09 | 0.608 | 0.546 | 0.604 | 5.10 | +0.00 | 0.07 | 0.105 | - | - |
| 2026-10 | 0.613 | 0.494 | 0.516 | 5.45 | -0.42 | 0.091 | 0.149 | - | - |
| 2026-11 | 0.596 | 0.541 | 0.565 | 4.88 | +0.24 | 0.092 | 0.099 | - | - |
| 2026-12 | 0.691 | 0.612 | 0.671 | 4.72 | +0.10 | 0.064 | 0.071 | - | - |
| 2026-13 | 0.641 | 0.617 | 0.615 | 5.32 | -0.71 | 0.066 | 0.163 | - | - |

Season mean: live 0.574, raw sim 0.517, props only 0.549.

## Knob refits (walk-forward: fit on earlier weeks only, scored on the next week)

| Knob | Live | Fit on all weeks | Held-out weeks | Mean gain | t | Better in | Accuracy gate | Contest gate |
|---|---|---|---|---|---|---|---|---|
| ext_sim | 0.85 | 0.9 | 7 | -0.00398 | -1.28 | 43% | no | - |
| missing_QB | 0.15 | 0.0 | 7 | 0.00029 | 1.0 | 14% | no | - |
| missing_RB | 0.8 | 0.55 | 7 | 0.00145 | 0.39 | 71% | no | - |
| missing_WR | 0.4 | 0.7 | 7 | 0.0001 | 0.58 | 14% | no | - |
| missing_TE | 0.5 | 0.05 | 7 | -5e-05 | -1.0 | 0% | no | - |
| calib_QB | [-2.24, 1.127] | [-0.865, 1.064] | 7 | -0.00277 | -3.03 | 0% | no | - |
| calib_RB | [1.41, 1.039] | [0.649, 1.102] | 7 | -0.00108 | -0.15 | 57% | no | - |
| calib_WR | [0.3, 1.064] | [1.824, 0.965] | 7 | -0.02607 | -3.57 | 14% | no | - |
| calib_TE | [0.24, 1.067] | [1.926, 0.854] | 7 | -0.01588 | -2.1 | 14% | no | - |

Gain is within-game Spearman for weights and discounts, minus MAE for the CALIB lines. Accuracy gate: >= 5 held-out weeks, mean gain > 0, t >= 2.0, better in >= 60%. Contest gate: re-rank the saved live pools (3 seeds) and do not lose top-1% hits or best-lineup gap to 1st by more than one standard error at n 150 or at the t3x4+8 20.

Contest gate weeks available: 202603, 202604, 202605, 202606, 202608, 202610, 202611, 202612.

## Challengers (forward tests registered in data/learn/challengers.json)

| Challenger | From week | Forward weeks | Mean gain | t | Status |
|---|---|---|---|---|---|
| props-weight-0.90 | 202614 | 0 | None | 0.0 | collecting (0/5 forward weeks) |
| rb-missing-0.55 | 202614 | 0 | None | 0.0 | collecting (0/5 forward weeks) |

## Drift flags (last 4 weeks)

- live TE bias +1.32 pts/player over the last 4 weeks (se 0.50)

## Proposals

- none this week: no knob beat the live setting out of sample on both gates.

Sim-structure settings (game SDs, correlations, tails, ranking key) are tested by the research tracks with re-sims (3+ seeds, 3+ draw sets, as-of data), not refit here.

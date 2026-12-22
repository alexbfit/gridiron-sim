# Learning loop report (2026-12-22)

Weeks graded: 2026-02 to 2026-15 (14). Champion = today's live constants (props weight 1.0, no-market discounts {'QB': 0.15, 'RB': 0.8, 'WR': 0.4, 'TE': 0.5}).

## Projection scoreboard (within-game Spearman, relevant players)

| Week | Live | Raw sim | Props only | Live MAE | Live bias | Sim below p10 | Sim above p90 | GPP best pts | GPP top-1% |
|---|---|---|---|---|---|---|---|---|---|
| 2026-02 | 0.479 | 0.479 | 0.479 | 5.07 | +0.72 | 0.087 | 0.087 | 144.88 | 0 |
| 2026-03 | 0.622 | 0.554 | 0.616 | 5.14 | +0.01 | 0.061 | 0.131 | 184.94 | 1 |
| 2026-04 | 0.541 | 0.488 | 0.532 | 5.54 | -0.17 | 0.065 | 0.12 | 169.48 | 0 |
| 2026-05 | 0.515 | 0.466 | 0.508 | 5.79 | -0.10 | 0.1 | 0.141 | 194.96 | 1 |
| 2026-06 | 0.467 | 0.439 | 0.426 | 5.22 | -0.02 | 0.07 | 0.134 | 176.08 | 1 |
| 2026-07 | 0.580 | 0.497 | 0.573 | 5.45 | +0.05 | 0.097 | 0.143 | 154.78 | None |
| 2026-08 | 0.453 | 0.433 | 0.412 | 6.01 | -0.17 | 0.098 | 0.156 | 227.48 | 7 |
| 2026-09 | 0.612 | 0.546 | 0.604 | 5.08 | +0.02 | 0.07 | 0.105 | 160.7 | None |
| 2026-10 | 0.616 | 0.494 | 0.516 | 5.42 | -0.38 | 0.091 | 0.149 | 196.38 | None |
| 2026-11 | 0.599 | 0.541 | 0.565 | 4.90 | +0.32 | 0.092 | 0.099 | 179.4 | None |
| 2026-12 | 0.683 | 0.612 | 0.671 | 4.71 | +0.12 | 0.064 | 0.071 | 162.94 | None |
| 2026-13 | 0.622 | 0.617 | 0.615 | 5.36 | -0.68 | 0.066 | 0.163 | 169.42 | None |
| 2026-14 | 0.648 | 0.640 | 0.597 | 5.22 | -0.83 | 0.069 | 0.143 | 196.34 | None |
| 2026-15 | 0.492 | 0.415 | 0.482 | 5.22 | +0.03 | 0.085 | 0.114 | 174.48 | None |

Season mean: live 0.566, raw sim 0.516, props only 0.542.

## Knob refits (walk-forward: fit on earlier weeks only, scored on the next week)

| Knob | Live | Fit on all weeks | Held-out weeks | Mean gain | t | Better in | Accuracy gate | Contest gate |
|---|---|---|---|---|---|---|---|---|
| ext_sim | 1.0 | 0.9 | 10 | 0.00053 | 0.87 | 20% | no | - |
| missing_QB | 0.15 | 0.0 | 10 | 0.00033 | 1.45 | 20% | no | - |
| missing_RB | 0.8 | 0.55 | 10 | -0.0025 | -0.87 | 30% | no | - |
| missing_WR | 0.4 | 0.65 | 10 | -8e-05 | -0.42 | 10% | no | - |
| missing_TE | 0.5 | 0.0 | 10 | 7e-05 | 0.3 | 10% | no | - |
| calib_QB | [-2.24, 1.127] | [1.531, 0.936] | 10 | -0.00647 | -1.64 | 10% | no | - |
| calib_RB | [1.41, 1.039] | [0.725, 1.092] | 10 | 0.00137 | 0.25 | 60% | no | - |
| calib_WR | [0.3, 1.064] | [1.827, 0.97] | 10 | -0.0375 | -5.92 | 10% | no | - |
| calib_TE | [0.24, 1.067] | [1.911, 0.871] | 10 | -0.02044 | -3.37 | 20% | no | - |

Gain is within-game Spearman for weights and discounts, minus MAE for the CALIB lines. Accuracy gate: >= 5 held-out weeks, mean gain > 0, t >= 2.0, better in >= 60%. Contest gate: re-rank the saved live pools (3 seeds) and do not lose top-1% hits or best-lineup gap to 1st by more than one standard error at n 150 or at the t3x4+8 20.

Contest gate weeks available: 202603, 202604, 202605, 202606, 202608, 202610, 202611, 202612, 202613, 202614.

## Challengers (forward tests registered in data/learn/challengers.json)

| Challenger | From week | Forward weeks | Mean gain | t | Status |
|---|---|---|---|---|---|
| props-weight-0.90 | 202614 | 2 | 0.00418 | 21.9 | collecting (2/5 forward weeks) |
| rb-missing-0.55 | 202614 | 2 | -0.00509 | -2.91 | collecting (2/5 forward weeks) |

## Drift flags (last 4 weeks)

- sim below p10: 0.071 over the last 4 weeks (nominal .10, band +/-0.023, n 671)
- sim above p90: 0.125 over the last 4 weeks (nominal .10, band +/-0.023, n 671)

## Proposals

- none this week: no knob beat the live setting out of sample on both gates.

Sim-structure settings (game SDs, correlations, tails, ranking key) are tested by the research tracks with re-sims (3+ seeds, 3+ draw sets, as-of data), not refit here.

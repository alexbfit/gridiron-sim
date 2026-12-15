# data/learn: the weekly learning loop

Written by `.github/workflows/learn-loop.yml` (Tuesday 6:30 AM ET) running `jobs/learn.py`. Nothing here is read by
the Sunday build.

| File | What it is |
|---|---|
| `dataset.psv` | One row per player-week of every scored DK main slate: props and sim projections **as of lock** (no post-lock rows), salary, implied total, sim p10/p90, actual DK points. |
| `sims.json` | Each week's sim matrix URL and whether it ran before lock (the contest gate only uses pre-lock matrices). |
| `scoreboard.json` | Every number: weekly grades, walk-forward knob fits, contest-gate detail, challengers, drift flags. |
| `report.md` | The same in plain tables. The PR body when a proposal passes. |
| `proposals.json` | Changes that passed both gates this week (usually empty). |
| `challengers.json` | Forward tests. Edit this to register one. |

## How a change gets promoted

1. **Accuracy gate**: knob fit only on earlier weeks, scored on the next week, against the live value on the same
   players. Needs >= 5 held-out weeks, mean gain > 0, paired t >= 2, better in >= 60% of weeks.
2. **Contest gate**: the saved live candidate pools (3 seeds, `backtests/packed/weekly`, plus each new week's watch
   pool once its standings are committed) are re-ranked with the new projections (k3, 35% cap) and must not lose
   top-1% hits or best-lineup gap to 1st (n 150 and the t3x4+8 20) by more than one standard error.
3. **PR**: the workflow edits the constant on a `learn/auto-<date>` branch and opens a PR. Alex merges; the merged
   value becomes the champion the next run measures against (live values are read from the source).

## Registering a challenger (research tracks)

Add an entry with `from_week` = the first week it has NOT been tuned on (YYYYWW). It is scored only on those weeks.
`params` can override `ext_sim`, `missing` ({POS: factor}) and `calib` ({POS: [a, b]}). Sim-structure ideas (game
SDs, correlations, tails, rank key) still go through the lab rules (3+ seeds, 3+ draw sets, as-of data) because
they need re-sims.

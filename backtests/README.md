# backtests

Everything used to test an idea against past slates lives here: the replay scripts, the real contest fields the live
pipeline does not read, and the saved output of every run. Nothing in this folder is imported by `jobs/`, the
workflows, the site or the tests. Deleting it would change nothing on Sunday.

The verdicts are not here. The index of every test and its result is the project doc `claude/backtest-index.md`.

## Start here (fresh clone)

```
pip install -r jobs/requirements.txt scipy pulp
export SUPABASE_URL=https://hmckvrmsgmdsuyjsuvcq.supabase.co SUPABASE_ANON_KEY=<the public key in web/>
python backtests/cache.py unpack          # restore the saved working files into backtests/cache/
python backtests/weekly/money.py          # any script now runs from anywhere
```

After a test: `python backtests/cache.py pack`, then commit `backtests/packed/`.

## Layout

| Folder | What it holds |
|---|---|
| `paths.py` | Where things are. Every script imports it first. |
| `testbed.py` | The standard test bed: weeks, seeds, Sunday flags, ranking, contests, what to report. |
| `cache.py` | `pack` / `unpack` / `list` for the working files. |
| `harness/` | Shared code. `hx.py`: database reads, pregame sportsbook lines from history, standings paths. `lib.py`: load a replayed week, field lineups, DraftKings' own points. |
| `weekly/` | Main-slate replays, 2026 weeks 3 onward. |
| `watchpool/` | Backfill and summary of the 1,000-lineup watch pool. The saved pools are `data/pools/`. |
| `lateswap/` | Late-swap replays and the matchup-board check. |
| `showdown/` | One-game (Captain Mode) build and grading. Working files are per date: `showdown/2026-12-03`. |
| `fields/` | Real contest standings, gzipped. See below. |
| `packed/` | Saved copy of `cache/`. In git. |
| `cache/` | Working files. Not in git. |

## The standard test bed

A result is only comparable with the index if it was run on `testbed.py`: all weeks with a field, seeds 7, 11 and 13,
the Sunday flags, k3 ranking, the every-other 20 as the entered set. Report, in this order: average points per lineup,
best lineup against 3rd place, lineups in the top 1% and top 0.1% of the real field, weeks better, and the standard
error across weeks with seeds averaged inside a week. Dollars go last; they hang on one or two finishes.

House rules that came out of earlier rounds:
- Judge at contest level against a real field. A per-player accuracy gain has lost at contest level four times.
- Check a historical data file against a timestamped pull before trusting it (the 2024 lines file leaked results).
- One seed apart, the same setup differs by about 2.5 points per lineup. Smaller effects are noise.
- A replay is not a result. Replayed dollars have run well above what the real entries won.

## Contest fields

| Week | Date | Contest | File |
|---|---|---|---|
| 2 | Sep 20 | Millionaire (172,761) | `data/ownership/DK-2026-02-main_standings.csv` |
| 3 | Sep 27 | Play-Action (297,265) | `data/ownership/DK-2026-03-main_playaction_standings.csv` |
| 4 | Oct 4 | Play-Action (277,447) | `data/ownership/DK-2026-04-main_playaction_standings.csv` |
| 5 | Oct 11 | Play-Action (259,115) | `data/ownership/DK-2026-05-main_playaction_standings.csv` |
| 6 | Oct 18 | Play-Action (237,812) | `data/ownership/DK-2026-06-main_playaction_standings.csv` |
| 7 | Oct 25 | Play-Action, contest 196905288 | **missing** |
| 8 | Nov 1 | Play-Action (198,176) | `data/ownership/DK-2026-08-main_playaction_standings.csv` |
| 9 | Nov 8 | Play-Action, contest 197411850 | **missing** (the upload arrived empty) |
| 10 | Nov 15 | Play-Action (198,176) | `backtests/fields/DK-2026-10-main_playaction_standings.csv.gz` |
| 11 | Nov 22 | Play-Action (198,176) | `backtests/fields/DK-2026-11-main_playaction_standings.csv.gz` |
| 12 | Nov 29 | Play-Action (198,176) | `backtests/fields/DK-2026-12-main_playaction_standings.csv.gz` |
| 12 | Nov 29 | Pocket Cup Qualifier (129,601) | `backtests/fields/DK-2026-12-main_pocketcup_standings_198189356.csv.gz` |
| – | Nov 26 | Thanksgiving $2.5M Millionaire, 3-game slate (594,530) | `backtests/fields/DK-2026-thanksgiving_millionaire_standings_197897298.csv.gz` |
| 13 | Dec 6 | Play-Action (196,671) | `backtests/fields/DK-2026-13-main_playaction_standings.csv.gz` |
| 13 | Dec 6 | Front Four (8,917) | `backtests/fields/DK-2026-13-main_frontfour_standings_198394909.csv.gz` |
| 13 | Dec 6 | First Down (111,873) | `backtests/fields/DK-2026-13-main_firstdown_standings_198386146.csv.gz` |
| 13 | Dec 6 | $2K T-Mobile freeroll (43,634) | `backtests/fields/DK-2026-13-main_tmobilefreeroll_standings_198390202.csv.gz` |
| 13 | Dec 6 | Battle Royale $200K Special, drafts (11,760) | `backtests/fields/DK-2026-13-battleroyale_standings_198401073.csv.gz` |
| – | Dec 3 | Thursday Showdown KC @ LAR (70,024) | `backtests/fields/showdown/2026-12-03_KC-LAR_standings_198416490.csv.gz` |
| – | Dec 7 | Sunday-night Showdown DAL @ SEA, $1.11M (65,359; exported with 11.5 min left) | `backtests/fields/showdown/2026-12-07_DAL-SEA_standings_198502097.csv.gz` |

Why two places: a `.csv` pushed to `data/ownership/` is imported by the slate pipeline and feeds the nightly ownership
fit. Files in `backtests/fields/` are read by the replays only. Moving weeks 10 to 12 into `data/ownership/` is a
change to the live ownership model and is a separate decision.

To add a week: gzip the DraftKings export into `backtests/fields/` under the same naming, add it to `STANDINGS` in
`harness/hx.py` and to `WEEKS` in `testbed.py`, then run `weekly/bars.py`.

## Showdown replay lab (12/8)

Every legal lineup of a Showdown, scored in the pre-lock sim and graded on the real field. Pre-lock inputs: 12/3 from the
packed build files, 12/7 from `packed/showdown/2026-12-07/` (saved by the `replay-inputs` workflow, which reads Supabase
and DraftKings from GitHub Actions).

```
python backtests/showdown/replay.py prep 2026-12-07     # enumerate + score (also 2026-12-03), ~2 min
python backtests/showdown/select_lab.py 2026-12-03 2026-12-07   # 170 selection rules at 150 entries, graded
python backtests/showdown/synth.py                      # hold-out: 107 main-slate games as synthetic Showdowns
python backtests/weekly/simopt.py 10 2000; python backtests/weekly/simopt_grade.py   # classic: sim-optimal pools
```

## One command per test

Weekly replays (run in this order for a new week or seed):

| Command | What it does | Time |
|---|---|---|
| `weekly/pool.py <week> <seed>` | Rebuild that Sunday as played and keep all 400 candidates. | minutes |
| `weekly/bars.py` | Read every field: 1st, 3rd, top-1% lines; sorted scores. | 1 min |
| `weekly/score.py` | Ranking keys compared on the same candidates. Top-3 re-score. | long |
| `weekly/report.py` | Print the ranking comparison. | seconds |
| `weekly/anat.py`, `weekly/shape.py` | What the real top-3 lineups looked like. | seconds |
| `weekly/pool2.py <week> <seed> <tag> [flags]` | Variant builds (two bring-backs, QB+3). | minutes |
| `weekly/core.py <week> <seed>` | Locked-core builds, 20 lineups per arm. | minutes |
| `weekly/corescore.py` | Grade the locked-core arms against the live entry. | 1 min |
| `weekly/pay.py`, `weekly/money.py` | Payout tables, then dollars per method in the two contests played. | 1 min |
| `weekly/tcopula.py` | Re-rank the same candidates on sims with more joint booms (t-copula, slate shock); check each model against real results. | 5 min |
| `weekly/timing.py` | The 50 as played each Sunday against the replay of the same build. | 1 min |
| `weekly/newsrun.py <week> <seed> <arm>`, `weekly/newsgrade.py` | Rebuild a Sunday with the news reader's adjustments put back (`nall`) or cuts only (`ncut`); grade against the plain replay. | minutes per build |
| `weekly/selection.py` | Fewer sim draws, candidate-pool size, pooled shapes, quarterback spread, all on the saved candidates. | 3 min |
| `weekly/ceiling.py` | Where real scores fell in each player's simulated distribution, by player type. | seconds |
| `weekly/dupes.py` | Exact copies of our lineups in the real fields. | 5 min |
| `weekly/simcands.py` | Sim-driven candidates (`pool2.py <week> <seed> d50 --cand-draw 0.5 --cand-draw-from 1600`, also d30, d100, d100n5) against the live candidates, ranked on held-out draws. | 1 min after the builds |
| `weekly/ninerules.py`, `weekly/qbown.py` | An outside checker's nine build rules on every real entry (lift in the top 1%); quarterback-ownership rules on our own candidates. | 2 min |
| `weekly/fieldbars.py` | Score every real entry of each field in every sim draw; keep the 3rd-place, top-0.1% and top-1% line per draw. | 2 min |
| `weekly/fieldfit.py` | Modelled fields (sampler on projected ownership, on real ownership, and re-weighted to look like the other weeks' real fields), reduced to the same lines. | 8 min |
| `weekly/fieldrank.py` | Rank the saved candidates against those lines (real field and each model) and grade against k3. | seconds |
| `weekly/contests.py`, `weekly/board.py` | This week's contests ranked by top-3 chance. | seconds |

Watch pool: `watchpool/wp.py <week>` (backfill one week), `watchpool/regrade.py`, `watchpool/wpagg.py`.

Late swap: `lateswap/lstest.py <week>` then `lateswap/agg.py`; `lateswap/players.py <week>` then `lateswap/mcheck.py`.

Showdown (one date at a time; inputs `sal.csv` and `kalshi.json` sit in the working folder):
`showdown/build.py` → `pick.py` → `second.py`, `staff.py`, `tourney.py`; after the game `showdown/payouts.py`,
`grade.py`, `more.py`.

## Older tests

The 2020, 2024 and 2025 rounds (September) ran on harnesses that were archived to the PC, not this folder:
`DFS DATA\_backtest_archive` and `_sabersim_archive` on OneDrive. In the repo from that work: `jobs/contest_backtest.py`,
`jobs/contest_backtest_qbfilter.py`, `jobs/backtest.py`, `data/contests/`, `data/props_hist/`.

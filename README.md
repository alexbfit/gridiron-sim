# Gridiron Sim

Fantasy football game simulator + DFS lineup optimizer for DraftKings and FanDuel.
Supabase (Postgres) for data, Netlify for the front end, GitHub Actions for the nightly ingest.

## Layout

```
supabase/migrations/001_schema.sql   schema, DK/FD scoring as generated columns, views, RLS
supabase/migrations/002_slates.sql   slates, salaries, projections, slate_board view (Phase 2)
supabase/migrations/003_sim.sql      projections keyed by method, sims storage bucket (Phase 3)
supabase/migrations/004_snaps_injuries.sql  snap counts + official injury reports (Phase 6)
supabase/migrations/005_results_ownership.sql  slate_results, slate_ownership (Phase 7)
supabase/migrations/006_depth_odds.sql  depth_charts, live-odds columns (Phase 8)
supabase/migrations/007_lineups.sql  slate_lineups + save_lineups RPC, slates.contest_meta (Phase 9)
jobs/odds.py                         live spreads/totals from The Odds API (needs ODDS_API_KEY secret)
jobs/weather.py                      kickoff forecasts (Open-Meteo, one call) -> games.forecast_*; the sim trims passing in wind
supabase/migrations/010_news.sql     news_notes + upset_picks tables and the save_news RPC used by the news-sweep task
supabase/migrations/011_flashback.sql fb_* / real_rank columns on slate_lineups and slates.flashback (Contest Flashback)
jobs/late_swap.py                    quick swap (ruled-out players) and --full swap (re-solve open slots on the fresh board) of the recorded lineups (11:35 AM / 3:50 PM ET tasks)
jobs/preflight.py                    pre-lock checklist: slate, sim, sportsbook props, lines, weather, injuries, news sweeps, saved lineups, task runs — PASS/WARN/FAIL with the fix; exit 1 on any FAIL (Sun 7 AM GitHub step + Sat 9:30 PM / Sun 8:50 / 10:50 AM Claude tasks)
jobs/blitz.py                        each defense's weekly blitz share (nflverse charting) -> data/blitz/<season>.csv, for the RB blitz rule
jobs/shorthanded.py                  raises for cheap fill-in WRs, opposing QBs and their top WR when a starting WR/TE is Out (used by ext_projections.py)
jobs/ext_projections.py              picks the Sunday projection setup (SaberSim file > sportsbook props > sim) and writes the RB-adjusted file; prints the builder flags ($SS) the three Sunday tasks use
jobs/runlog.py                       run log for every scheduled job (task_runs via log_task_run, supabase/pending/017_task_runs.sql); --show lists recent runs; web/status.html shows them
tests/                               smoke tests on every push (.github/workflows/tests.yml): the exact Sunday commands on the frozen week-3 slate (tests/fixtures/wk3), every workflow command's arguments, the checklist, web JS; `pytest` locally
jobs/flashback.py                    Contest Flashback: recorded lineups vs the REAL field (standings export lineups) across the sims -> expected ROI, model and consensus views; runs from the slate-pipeline on a standings push
jobs/sports/nba_daily.py             NBA slate day in one command: DK main-slate salaries (fetch_dk_salaries.py --sport NBA) -> props (Odds API + Kalshi, props_nba.py) -> correlated per-stat MC projections -> 20 DK lineups under data/sports/nba/<date>/; workflow nba-daily (cron commented out until the season); docs/nba.md
jobs/kalshi.py                       Kalshi player ladders (free, no key) -> prop-style lines, merged by props.py; runs every refresh
jobs/props.py                        sportsbook player props -> slate_projections method 'props' (paid once, Sun 7 AM ET; every later Sunday-morning refresh runs --ensure, which pulls only if today's rows are missing; never after kickoff)
jobs/matchups.py                     weekly matchup board -> web/data/matchups.json (owner-only page web/matchups.html): offense vs defense by unit, points allowed by position, coverage by defender, missing regulars. Information only; nothing feeds the builder
jobs/watch_pool.py                   watch pool: 1,000 extra lineups per Sunday slate in a mix of shapes (QB+1, QB+2, QB+3, bring-backs) -> data/pools/<slate>.json. `build --latest --if-due` runs in gameday-refresh before kickoff, `grade --pending` in nightly-ingest. Information only; nothing feeds the build or any entry.
jobs/shadow_build.py                 shadow build: the Sunday 50 rebuilt on the last board before kickoff (stored draws, every draw, with news) next to a copy of the lineups that were played -> data/shadow/<slate>.json. `build --latest --if-due --hold` runs in gameday-refresh (last 75 minutes before kickoff), `grade --pending` in nightly-ingest, `report` prints the running comparison. Nothing is entered from it and it writes no lineup rows
jobs/held.py                         files built before kickoff are committed sealed (<name>.json.hold) because the repository is public; `release data/pools data/shadow` opens them after kickoff (gameday-refresh, and the grade commands)
jobs/battle_royale.py                 Battle Royale (snake-draft tournaments ranked against the whole contest): optimal-roster table, field simulator (rooms drafted from DraftKings' default rank or an ADP file), bench and board tests; DraftKings NFL rules by default (QB RB WR WR TE FLEX + Bench, best six score; `--adp-source dk`), `--format underdog` for Underdog; also the shared core for the NBA job; read-only, writes a .md + .csv
jobs/battle_royale_check.py           the same boards scored on ACTUAL results for finished weeks (points per roster over the field, weeks ahead)
jobs/battle_royale_lab.py             Battle Royale strategy lab: 24 drafting strategies (board, QB/TE timing, start, stacking, seventh pick) from every seat, week by week; top-3 rate, duplicates, and the same rosters on real results (--engine adds the pick engine)
jobs/battle_royale_engine.py          Battle Royale pick engine: plays the rest of the draft out for each candidate and takes the one most likely to finish top 3; marks down a seven the field also drafts
jobs/battle_royale_board.py           data file for the live Battle Royale draft board -> web/data/draft_board.json (owner-only page web/draft.html, engine in web/assets/draft-engine.js); also feeds the standalone copy jobs/battle_royale_board.html
jobs/battle_royale_weekly.py          Battle Royale weekly update (nightly): grades finished weeks on real results, imports DraftKings standings (`import file.zip --slate ...`), re-tunes the engine variant and field model in data/battle_royale/settings.json
jobs/sports/battle_royale_nba.py      DraftKings NBA Battle Royale (7-pick snake draft, 2 G / 2 F/C / 2 Util / 1 Bench, best six score): DK Classic + Snake pools -> props (season-average fallback) -> sit-out draws -> optimal-roster table, field simulator, bench and board tests under data/sports/nba/<date>/battle_royale/; docs/nba.md
jobs/contest_backtest.py             replay past slates vs real contest standings (see data/contests/contest_backtest_2020.md)
backtests/                           replay scripts, contest fields and saved runs for every test since 2026-11-29; start with backtests/README.md. Nothing in jobs/, the workflows or the site reads it
jobs/field_stats.py                  field structure stats from a DK standings export
jobs/build_lineups.py                command-line lineup builder (same rules as the site) → DK/FD CSV
jobs/import_projections.py           third-party projection CSV → slate_projections (method=external)
data/projections/                    drop 4for4 / ETR / own projection CSVs here
.github/workflows/gameday-refresh.yml Thu/Sat evening + Sun 7:00 / 10:00 / 11:45 AM ET re-sims
jobs/results.py                      score a finished slate: proj vs actual, PIT, ownership → slate_results
jobs/import_ownership.py             DK contest standings CSV → slate_ownership (real %drafted + exact FPTS)
jobs/fit_ownership.py                fit the builder's ownership heuristic to real ownership → model_params
data/ownership/                      drop DK contest standings exports here
web/results.html                     results page: last week's projections vs actual, your exported lineups
jobs/ingest.py                       nightly nflverse → Supabase pull (nflreadpy)
jobs/import_salaries.py              DK/FD salary CSV → slates + slate_salaries (name → player_id)
jobs/project.py                      baseline projections → slate_projections (method=baseline)
jobs/simulate.py                     Monte Carlo game sim → slate_projections (method=sim) + sims bucket. The seed is recorded in sim_meta (`--seed` replays it). Besides the 2,000-draw file the site reads, it stores every draw as <slate>_full.json.gz (`build_lineups.py --matrix full`), and inside 36 hours of kickoff keeps each run as runs/<slate>/<UTC minute>.json.gz so a build can be replayed on the draws it saw
jobs/backtest.py                     replay past weeks, score sim/baseline/naive → web/data/backtest.json
jobs/pipeline.py                     import + project in one go
.github/workflows/nightly-ingest.yml scheduled ingest + re-project latest slate
.github/workflows/slate-pipeline.yml runs on push of data/slates/*.csv
data/slates/                         drop DK / FD salary exports here
web/index.html                       landing page: log in or sign up, nothing else
web/signup.html, web/home.html       sign-up / log-in / $99-a-month checkout step; the signed-in start page
web/simple.html                      Quick build: upload entries file -> choose players -> download
web/stats.html                       Players: sortable stats
web/guide.html, web/account.html     Help; account and billing
web/assets/                          design system (ui.css), builder / site styles, shell.js (header, footer, theme, owner mode, accounts)
billing/                             Stripe checkout / portal / webhook functions (Netlify) for the $99-a-month membership; see billing/README.md
supabase/pending/012_accounts.sql    subscriber profiles table (applied)
web/lineups.html                     lineup builder + optimizer (GLPK in the browser), DK/FD CSV export
web/backtest.html                    backtest report (accuracy by position, weekly error, calibration)
```

## Setup

1. **Supabase** — create a project, open the SQL editor, paste and run
   `supabase/migrations/001_schema.sql`.
2. **GitHub** — push this folder to a repo. Add two repository secrets:
   `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (Project Settings → API).
3. **Backfill** — Actions → *nightly-ingest* → *Run workflow*, seasons `2023 2024 2025`.
   After that it runs itself every morning at 5 AM ET.
4. **Web** — copy `web/config.example.js` to `web/config.js`, add the project URL and
   **anon** key. Deploy: connect the repo to Netlify (publish dir is `web`, already set
   in `netlify.toml`). Since `config.js` is git-ignored, either commit it (anon key is
   public-safe) or remove it from `.gitignore`.

Local run of the ingest:

```
pip install -r jobs/requirements.txt
python jobs/ingest.py --dry-run
SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python jobs/ingest.py --seasons 2024 2025
```

## Slate day (Phase 2)

1. DraftKings / FanDuel lobby → pick the contest → **Export to CSV**.
2. Save it as `data/slates/DKSalaries_<season>_wk<NN>_main.csv` (any name works; the word
   `showdown`/`primetime` etc. in the filename sets the slate type).
3. Commit + push. The `slate-pipeline` action imports the file, maps every player to their
   nflverse id, and writes baseline projections. ~1 minute.
4. Open `/lineups.html`, pick the slate, lock/exclude, set rules, **Generate**, **Export CSV**,
   upload the CSV in the DK/FD lineup editor.

Re-run projections without a new CSV (lines moved, injuries): Actions → slate-pipeline →
Run workflow → enter the slate key (e.g. `DK-2026-02-main`). The nightly ingest also
re-projects the latest slate.

### Baseline projection model
recent weighted game log (0.85^games ago, prior season ×0.5) → regressed to a per-position
salary prior (3 pseudo-games) → × opponent factor (`defense_vs_position`, shrunk 50%)
× Vegas factor (implied team total vs slate avg, shrunk 50%), product capped ±20% →
injury status (OUT/IR = 0, D ×0.5, Q ×0.95). Stdev from the player's own variance shrunk
to a position default; floor/ceiling/boom/bust from a normal. DST: opponents' sacks + INTs
allowed + expected points-allowed tier from the opponent's implied total.

### Monte Carlo game sim (Phase 3)
`jobs/simulate.py` runs 10,000 simulations of every game on the slate. Per sim it draws the
score from the Vegas line (margin ~ N(spread, 13.5), total ~ N(total, 10.5)), plays and pass
rate (team pace, shifted by game script), team TDs ~ Poisson(points/7.3) split pass/rush, then
each player's target and carry share (noisy around his usage with his *current* team; OUT
players are removed and their share flows to teammates; D/Q players are active in 50%/90% of
sims), receptions, yards (tied to the simulated score), TDs, INTs, fumbles, and finally DK / FD
points with bonuses. DST scores come from the opponent's simulated points, sacks and turnovers.
Because every player's line comes from the same drawn game, outcomes are correlated (QB ↔ his
receivers ≈ +0.3, QB ↔ opposing DST ≈ −0.3).

Outputs: `slate_projections` rows with `method = 'sim'` (the board prefers these over baseline),
and a 2,000-column player × sim matrix (`sims/<slate_key>.json.gz` in Supabase storage) that
the lineup builder downloads to score whole lineups (p10 / p50 / p90 / p98 of the lineup total).
With the matrix loaded, "Candidates ×" builds extra lineups and keeps the best by simulated
median (cash) or 90th percentile (GPP), still honouring exposure caps.

### Backtest (Phase 4)
`jobs/backtest.py --season 2025 --weeks 5-18` replays each week with only pre-kickoff data
(closing lines, prior logs, players who dressed), runs the sim and the baseline, and scores them
against actual DK points for DFS-relevant players. Report at `/backtest.html`; regenerate from
Actions → *backtest* (commits `web/data/backtest.json`). Calibration result on 2025 wk 5–18:
sim MAE 6.20 / r 0.45 / bias −0.2 vs naive 6.50 / 0.39; 11% of actuals under p10, 89% under
p90. Constants tuned from it: `PTS_PER_TD 8.8`, TE priors, `DECAY 0.90`.

### Ownership (Phase 5, first cut)
The builder shows a heuristic projected ownership (softmax over value and projection within each
position, scaled to the position's roster slots). Overwrite the Own% column with real projected
ownership if you have a source. GPP objective subtracts `fade × 0.06 × own%`; lineup cards show
summed ownership.

### Snap counts + injury reports (Phase 6)
The nightly ingest also pulls nflverse snap counts (`player_snaps`) and official injury reports
(`injury_reports`). The sim scales a **TE's** usage by the change in his recent snap share
(backtest: TE MAE 5.30 → 5.18, r 0.30 → 0.34; the same adjustment hurt RB/WR, so it is off for
them). When the DK/FD status is blank, the official report (Out / Doubtful / Questionable) is
applied instead, and the builder shows it as `OUT*` / `D*` / `Q*` with the injury on hover.

### Closing the projection gap (Phase 8)
Tested on the 2025 backtest, each in isolation, kept only what helped:
- **Practice reports** (Friday DNP / Limited / Full) set a Questionable player's play probability
  (55% / 85% / 100%) instead of a flat 90%. MAE 6.19 → 6.12, every position better. ✅
- **Depth charts** (nflverse daily snapshot, assigned to the upcoming week): buried backups
  (RB3+, WR4+, QB2+) get their usage trimmed; also names the starting QB. Correlation .455 → .460. ✅
  Boosting starters or trimming TE2s made things worse, so the chart is used only for backups.
- **Weather**: even with the *actual* game-day wind and temperature the backtest did not improve —
  the Vegas total already prices the forecast. Plumbing is in (`WEATHER_STRENGTH`), off by default.
- **Live odds**: `jobs/odds.py` refreshes spread/total from The Odds API (free tier, 500 req/mo)
  when the `ODDS_API_KEY` repo secret exists; nflverse lines are used otherwise and never
  overwrite live ones.
- **Game-day refresh**: `gameday-refresh` re-ingests and re-sims Thu/Sat evening and Sun 7:00,
  10:00 and 11:45 AM ET so final designations and line moves are in before you build.
- **External projections**: drop any CSV with name + projection (+ optional ownership) into
  `data/projections/`, named with the slate key. The builder gets a "Blend external %" control;
  external ownership replaces the heuristic when present.
Backtest after all of the above: sim MAE **6.08**, r **0.458** (was 6.20 / 0.447).

### Results + ownership (Phase 7)
Once a slate's games are final, the nightly job scores it (`jobs/results.py --all`): projection
vs actual per player, PIT (where the actual landed in the sim distribution), calibration
summary in `slates.results_meta`, and a Season-to-date trend on `/results.html`. Lineups you
export from the builder are remembered in your browser and scored there too. Projections
freeze once a slate's games start (no post-hoc re-sim).

For real ownership: DK → any contest you entered → download the standings CSV → save it as
`data/ownership/<slate-key>_standings.csv` (e.g. `DK-2026-02-main_standings.csv`) → push. The
pipeline imports %Drafted and exact FPTS (incl. DST), re-scores the slate with exact points,
and `fit_ownership.py` re-fits the builder's ownership coefficients once ≥100 player rows exist.

### Sunday lineups from Claude (Phase 9)
A scheduled Claude task runs every Sunday morning: it clones this repo, builds cash + GPP lineups
with `jobs/build_lineups.py` from the live sim, web-searches the morning's injury / inactive news
for every player involved, applies overrides (`--exclude`, `--set "Name=proj"`), rebuilds, and
delivers the DK upload CSVs with a short writeup. Same optimizer as the site, so anything it
sends can be reproduced there.

**Lineup tracking (automatic).** The task's final builds run with `--save`, which records the
lineups in `slate_lineups` through the `save_lineups` RPC (needs the service key, the private task key in an
`x-task-key` header, or the signed-in owner since `supabase/pending/023_task_gate.sql`; validated: real slate,
9 slate players, under the cap, and only *before* kickoff — no back-dating). Exporting from the
builder saves the same way (source = web). On Monday `results.py` grades every saved lineup:
actual total, percentile inside its own sim distribution, and — once a contest standings CSV is
in `data/ownership/` — the share of the real field it beat (`slates.contest_meta` holds the
contest's score quantiles). The Results page shows the lineup scoreboard for the week and a
season record per source/contest. No real entries needed to grade the model; enter small until
the record earns more.

### Week-2 lessons (2026-09-21)
* The Milly Maker winner (232 pts) projected 119 by every model — 5 of 9 players beat their p90. Nobody builds
  that on purpose; it is bought with entry volume and variance. What we changed after grading it:
  * sim tails were too thin (actuals beat p90 12% of the time) → `SHARE_CV_MIN 0.20`, `TAIL_STRETCH 0.15`
    (2025 backtest: r .455→.468, p90 coverage .88→.91, PIT top bin 221→180).
  * Sunday GPP build now uses `--objective ev` (contest-aware: rank candidates by expected payout against a
    simulated field). Week-2 head-to-head with the real field: avg field-beaten 52%→55%, best lineup 93%→97%,
    top-10% lineups 1.0→2.3 of 20. `jobs/h2h_modes.py <slate>` re-runs the comparison on any scored slate.
  * Real ownership instead of the heuristic did NOT help selection in week 2 — the chalk RBs (Bijan 47%,
    Henry 38%) were the field's mistake as much as ours. Projection quality is still the lever.
  * Review rule: a backup QB is not a reason to cut his receivers (JSN was cut to 15, scored 45.5).
* The web builder still ranks GPP lineups by p90 (glpk.js has no field sim); the CLI/Sunday task has EV mode.
* Web builder (09-22): per-player **Min% / Max%** exposure columns (Min% = a stand, forced into that share of lineups),
  **Exp / Lev** columns after a build (leverage = exposure − projected own%), sim percentiles 25th–99th per player,
  and a **Team stacks** view (QB + top pass catchers, stack proj/own, bring-back, stack exposure).
  Generate builds a candidate pool (Candidates ×) and selects from it; editing Min%/Max% afterwards re-selects from the
  pool instantly (no rebuild). **Pool%** = how often a player appears in the whole pool (the sims' own preference).
  **Max lineup own%** rule caps a lineup's summed ownership (GPP).

### Optimizer
Mixed-integer program solved in the browser (glpk.js). Cash: 0.8·proj + 0.2·floor.
GPP: 0.6·proj + 0.4·p85 with per-lineup jitter, QB stacks, bring-back, exposure caps,
min-unique players across lineups. Roster/salary/max-per-team/2-game rules per site.

## Scoring

Stored in the DB as generated columns on `player_game_stats`:

| | DK | FD |
|---|---|---|
| Pass yd / TD / INT | 0.04 / 4 / -1 | 0.04 / 4 / -1 |
| 300+ pass yds | +3 | — |
| Rush yd / TD | 0.1 / 6 | 0.1 / 6 |
| 100+ rush yds | +3 | — |
| Reception | 1 | 0.5 |
| Rec yd / TD | 0.1 / 6 | 0.1 / 6 |
| 100+ rec yds | +3 | — |
| Fumble lost | -1 | -2 |
| 2-pt conversion | 2 | 2 |

## Roadmap

1. ✅ Data pipeline + sortable stats site
2. ✅ DK/FD salary CSV import, baseline projections, MIP optimizer with upload-CSV export
3. ✅ Monte Carlo game sim (player × sim matrix, correlations)
4. ✅ Backtesting harness (calibration of percentiles vs actuals)
5. ◐ Ownership: heuristic + fade in the GPP objective (multi-lineup builder with stacks/exposure done in phase 2)
6. ✅ Snap counts (TE usage) + official injury reports
7. ✅ Results tracking + real ownership from contest exports
8. ✅ Practice reports, depth charts, live-odds hook, game-day refresh, external projection blend
9. Next: showdown slates, FanDuel validation, QB modelling

## Web front end (product UI, 2026-09-24)

Static pages, no build step (Netlify publishes `web/`). One design system in `web/assets/ui.css` (dark default, light
toggle), shared header/footer from `web/assets/shell.js`. The builder's optimizer math is unchanged; the UI adds contest
presets (cash / 1 / 3 / 20 / 50 / 150), a settings panel with a Fine-tune section, per-slate locks/edits remembered in
the browser, one-click stack locks, a Lineups tab with exposure, and a mobile layout.

* **Site rebuild (2026-11-28)** — the public site is one landing page (log in / sign up). Everything else needs a
  log-in and an active membership ($99 a month, Stripe Checkout). Light theme by default, dark optional. Navigation:
  Home, Lineups (Quick build / Advanced builder), Players, Props, Results (This season / Projection accuracy), Help.
* **Owner mode** — set `is_owner = true` on your row in the `profiles` table (Supabase table editor). The old
  `?owner=1` link no longer does anything. Owners skip the membership check, see the private Results sections (Sunday
  task lineups, Flashback, news agents, upset picks), the extra Props columns and System status, and their builder
  exports are recorded via `save_lineups` for Monday grading.
* **Selling it** — `web/config.js` has `AUTH_ENABLED`, `REQUIRE_SUBSCRIPTION` (both on) and the `PLAN` display copy.
  Stripe and Netlify setup: `billing/README.md`.

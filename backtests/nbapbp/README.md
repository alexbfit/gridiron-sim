# NBA possession-by-possession sim (lab)

Data: ESPN NBA play-by-play + box scores from sportsdataverse GitHub releases
(`https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_pbp/play_by_play_<YYYY>.parquet`,
`espn_nba_player_boxscores/player_box_<YYYY>.parquet`; YYYY = season end year) into `~/nbapbp/raw/`. Needs `pyarrow`.

1. `prep.py`    pbp -> player-game box + on-court seconds per game minute (lineups rebuilt from subs), fouls by minute, margin path
2. `tables.py`  rotation tables (rank occupancy by minute, garbage-time factor by |margin|, foul-trouble factor), fit 2023-25
3. `asof.py`    as-of player rates per on-court possession (EW, shrunk to G/F/C priors) and team pace
4. `engine.py`  vectorised possession engine (n sims of one game at once)
5. `slate.py`   anchoring: team points to closing spread/total, minutes to target minutes, DK means to target projection
6. `runslate.py` SaberSim slates -> per-slate draws aligned with research nbalib.engine_players
7. `evalx.py` / `picks.py` / `cmp.py` evaluation vs jobs/sports/sim.py

## Results (12/10/2026, all 385 SaberSim NBA slates; fit 2024-25, hold-out 2025-27)
- Game calibration (vs closing lines): team-score SD 11.4 (real 11.2), score corr .26 (.27), margin SD 13.9 (13.7), OT 4% (4.5%).
- Hold-out tails: real field lineups above sim q99 / q99.9 = 1.1% / 0.15% (current sim.py 2.8% / 0.63%); role-pair corr RMSE .039 vs .092. See RESULTS_eval.txt.
- Raw (unanchored) projections trail SaberSim: per-slate Pearson .790 vs .801.
- Picks (live nba_daily replay, 3 seeds): neutral vs a re-drawn current sim (biggest-GPP top-1% hold +0.09 +-0.25, fit -0.07 +-0.29). Not shipped.

## Q543-545: where the projection gap to SaberSim lives (12/10)
- gap.py / gap_an.py: on 380 SS slates (45.9K player-slates, ESPN actual minutes), SS minutes x our sim's points-per-minute trails SS by only .005-.011 within-slate Spearman; last-10 minutes x any ppm trails by .05-.07. Minutes are the gap (min MAE SS 4.5 vs L10 5.7).
- minfeat.py / minmodel.py / mincmp.py: pre-lock minutes GBM (L3/L10/EW minutes, team rank among available players, injury-outs, return from absence, spread/total, rest/B2B/3-in-4, starter flag), walk-forward by season.
  Slate rows, our minutes x our sim ppm, Spearman (minutes MAE): 24-25 .781 (4.78), 25-26 .781 (4.77), 26-27 .794 (4.67); SS .791/.792/.805 with our ppm (4.54/4.48/4.27); L10 .736/.734/.724 (5.7).
  Without the starter flag: .769/.771/.784. Spread and rest add ~.01 MAE only; teammate-outs add ~nothing beyond team rank among available players.

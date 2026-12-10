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

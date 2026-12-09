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

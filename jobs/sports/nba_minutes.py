"""Recent minutes per NBA player from ESPN box scores (sportsdataverse GitHub release, updated daily).

recent_minutes(day) -> {norm_name: mean minutes over his last <= 10 games played before `day`}. Feeds the "minutes"
column of the NBA projections CSV, which sports.nba_redistribute uses to move an Out player's minutes to teammates.
Returns {} on any download/parse failure (the column is then left blank and redistribution is skipped)."""
from __future__ import annotations

import datetime as dt
import io
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import norm_name  # noqa: E402

URL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_player_boxscores/player_box_{season}.parquet"


def season_of(day: dt.date) -> int:
    return day.year + 1 if day.month >= 8 else day.year


def recent_minutes(day: dt.date, last: int = 10, log=print) -> dict:
    try:
        import polars as pl
        raw = urllib.request.urlopen(URL.format(season=season_of(day)), timeout=60).read()
        df = pl.read_parquet(io.BytesIO(raw), columns=["athlete_display_name", "game_date", "minutes"])
    except Exception as e:  # noqa: BLE001
        log(f"  recent minutes unavailable: {e}")
        return {}
    df = df.with_columns(pl.col("game_date").cast(pl.Utf8).str.slice(0, 10).alias("d"))
    df = df.filter((pl.col("d") < day.isoformat()) & (pl.col("minutes").fill_null(0) > 0)).sort("d")
    g = df.group_by("athlete_display_name").agg(pl.col("minutes").tail(last).mean().alias("m"))
    return {norm_name(n): round(float(m), 1) for n, m in g.iter_rows()}


if __name__ == "__main__":
    d = recent_minutes(dt.date.today())
    print(len(d), sorted(d.items(), key=lambda x: -x[1])[:5])

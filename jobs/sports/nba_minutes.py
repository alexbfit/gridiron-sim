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


# ---------- box-score helpers for no-props players and next-day grading ----------
_BOX: dict = {}
COLS = ["athlete_display_name", "team_abbreviation", "game_date", "minutes", "points", "rebounds", "assists",
        "three_point_field_goals_made", "steals", "blocks", "turnovers"]


def load_box(season: int, log=print):
    """ESPN player box scores for one season as a polars frame with a 'd' date column and DK points; None on failure."""
    if season in _BOX:
        return _BOX[season]
    try:
        import polars as pl
        raw = urllib.request.urlopen(URL.format(season=season), timeout=90).read()
        df = pl.read_parquet(io.BytesIO(raw), columns=COLS)
    except Exception as e:  # noqa: BLE001
        log(f"  box scores unavailable: {e}")
        _BOX[season] = None
        return None
    df = df.with_columns(pl.col("game_date").cast(pl.Utf8).str.slice(0, 10).alias("d"))
    df = df.with_columns([pl.col(c).fill_null(0) for c in COLS[3:]])
    _BOX[season] = df.with_columns(pl.struct(COLS[3:]).map_elements(lambda r: dk_points(r), return_dtype=pl.Float64).alias("dk"))
    return _BOX[season]


def dk_points(r: dict) -> float:
    """DraftKings NBA classic scoring from a box line."""
    pts, reb, ast, stl, blk = (float(r.get(k) or 0) for k in ("points", "rebounds", "assists", "steals", "blocks"))
    tpm, tov = float(r.get("three_point_field_goals_made") or 0), float(r.get("turnovers") or 0)
    tens = sum(x >= 10 for x in (pts, reb, ast, stl, blk))
    return pts + 0.5 * tpm + 1.25 * reb + 1.5 * ast + 2 * stl + 2 * blk - 0.5 * tov + (1.5 if tens >= 2 else 0) + (3 if tens >= 3 else 0)


def recent_dk(day: dt.date, last: int = 10, log=print) -> dict:
    """{norm_name: mean DK points over his last <= `last` games played before `day`}, only for players who played in
    their team's most recent game (a player who sat it is likely hurt; his row stays unprojected)."""
    import polars as pl
    df = load_box(season_of(day), log)
    if df is None:
        return {}
    df = df.filter(pl.col("d") < day.isoformat())
    if df.is_empty():
        return {}
    team_last = df.group_by("team_abbreviation").agg(pl.col("d").max().alias("tl"))
    played = df.filter(pl.col("minutes") > 0).sort("d")
    g = played.group_by(["athlete_display_name", "team_abbreviation"]).agg(
        pl.col("dk").tail(last).mean().alias("m"), pl.col("d").max().alias("pl"), pl.len().alias("n"))
    g = g.join(team_last, on="team_abbreviation").filter((pl.col("pl") == pl.col("tl")) & (pl.col("n") >= 3))
    return {norm_name(n): round(float(m), 2) for n, m in g.select(["athlete_display_name", "m"]).iter_rows()}


def actuals(day: dt.date, log=print) -> list[dict]:
    """Box lines (with DK points) for games played on `day` (ET date), for grading that day's projections."""
    import polars as pl
    df = load_box(season_of(day), log)
    if df is None:
        return []
    out = df.filter(pl.col("d") == day.isoformat())
    return [dict(name=r["athlete_display_name"], team=r["team_abbreviation"], minutes=r["minutes"], pts=r["points"],
                 reb=r["rebounds"], ast=r["assists"], fg3=r["three_point_field_goals_made"], stl=r["steals"],
                 blk=r["blocks"], tov=r["turnovers"], dk=round(r["dk"], 2)) for r in out.iter_rows(named=True)]

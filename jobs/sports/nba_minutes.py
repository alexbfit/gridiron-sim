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


# A player who sat his team's last game but played in one of the two before it (3+ games this season) and is not on the
# injury report plays the next game 59% of the time, for 12.5 DK when he does (2025-26 ESPN box x official report, n 2,614;
# players who played the last game: 93%). These rotation players (often DNP - coach's decision) were left unprojected,
# e.g. CLE's Tyson / Hezonja / Bryant on 12/15/2026. fallback_dk projects them at SIT_PPLAY x the model's points.
SIT_PPLAY = 0.59


def recent_sitters(day: dt.date, last: int = 10, log=print) -> dict:
    """{norm_name: mean DK over his last <= `last` games played} for players with 3+ games played this season who sat
    their team's last game but played in one of the two before it."""
    import polars as pl
    df = load_box(season_of(day), log)
    if df is None:
        return {}
    df = df.filter(pl.col("d") < day.isoformat())
    if df.is_empty():
        return {}
    tg = df.select(["team_abbreviation", "d"]).unique().with_columns(
        pl.col("d").rank("dense", descending=True).over("team_abbreviation").alias("back"))       # 1 = team's last game
    x = df.join(tg, on=["team_abbreviation", "d"])
    played = x.filter(pl.col("minutes") > 0).sort("d")
    g = played.group_by(["athlete_display_name", "team_abbreviation"]).agg(
        pl.col("back").min().alias("b"), pl.len().alias("n"), pl.col("dk").tail(last).mean().alias("m"))
    g = g.filter((pl.col("n") >= 3) & pl.col("b").is_in([2, 3]))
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


# ---------- trained fallback for players without props (jobs/models/nba_fallback.txt) ----------
# The last-10 average over-projects the bench players the books do not list: on 2025-27 hold-out slates the players it put
# at 15+ DK (about 9 per slate, 88% priced <= $4K) averaged 18.3 projected and 13.5 actual. The model below (LightGBM on
# rolling DK points / minutes / usage / starts plus DK salary, fitted on no-props-like players = 8th or lower on their team
# by projection, 2024-25 season; refitted on 2024-27 for the shipped file) is level (16.7 vs 15.4) and ranks them better
# (r .35-.39 vs .32), which cuts the whole-slate rank-correlation cost of having no props from -.027/-.033 to -.018.
# Lines, rest, opponent defence and teammates-out features added nothing held out. Research: project files research/nba/projx/.
FB_FEATS = ["dk3", "dk5", "dk10", "dk30", "min3", "min5", "min10", "min30", "dk10sd", "dk10max", "dkpm10", "dkpm30", "st5",
            "use10", "last_dk", "last_min", "salary"]
FB_MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "nba_fallback.txt")
FB_COLS = ["athlete_display_name", "team_abbreviation", "game_date", "season_type", "minutes", "points", "rebounds", "assists",
           "three_point_field_goals_made", "steals", "blocks", "turnovers", "starter", "field_goals_attempted", "free_throws_attempted"]
_FBBOX: dict = {}
_fb_booster = None


def fallback_features(games: list[dict], salary: float) -> dict:
    """Model inputs from a player's games PLAYED before the slate, oldest first. Each game: dk, minutes, starter (0/1),
    use (FGA + .44 FTA + TO). Means run over his last 3/5/10/30 games played (fewer if he has fewer)."""
    def mean(key, n):
        v = [g[key] for g in games[-n:]]
        return sum(v) / len(v)
    f = {}
    for n in (3, 5, 10, 30):
        f[f"dk{n}"], f[f"min{n}"] = mean("dk", n), mean("minutes", n)
    d10 = [g["dk"] for g in games[-10:]]
    m10 = sum(d10) / len(d10)
    f["dk10sd"] = (sum((x - m10) ** 2 for x in d10) / (len(d10) - 1)) ** 0.5 if len(d10) > 1 else float("nan")
    f["dk10max"] = max(d10)
    f["dkpm10"], f["dkpm30"] = f["dk10"] / max(f["min10"], 1.0), f["dk30"] / max(f["min30"], 1.0)
    f["st5"], f["use10"] = mean("starter", 5), mean("use", 10)
    f["last_dk"], f["last_min"], f["salary"] = games[-1]["dk"], games[-1]["minutes"], float(salary)
    return f


def _fb_games(day: dt.date, log=print) -> dict:
    """{norm_name: [games played before `day`, oldest first]} from this season's and last season's ESPN box scores."""
    import polars as pl
    out: dict = {}
    for season in (season_of(day) - 1, season_of(day)):
        if season not in _FBBOX:
            try:
                raw = urllib.request.urlopen(URL.format(season=season), timeout=90).read()
                _FBBOX[season] = pl.read_parquet(io.BytesIO(raw), columns=FB_COLS)
            except Exception as e:  # noqa: BLE001
                log(f"  box scores {season} unavailable: {e}")
                _FBBOX[season] = None
        df = _FBBOX[season]
        if df is None:
            continue
        df = df.with_columns(pl.col("game_date").cast(pl.Utf8).str.slice(0, 10).alias("d"))
        df = df.filter((pl.col("d") < day.isoformat()) & (pl.col("minutes").fill_null(0) > 0) & pl.col("season_type").is_in([2, 3, 5])).sort("d")
        for r in df.iter_rows(named=True):
            g = dict(dk=dk_points(r), minutes=float(r["minutes"] or 0), starter=1.0 if r["starter"] else 0.0,
                     use=float(r["field_goals_attempted"] or 0) + 0.44 * float(r["free_throws_attempted"] or 0) + float(r["turnovers"] or 0))
            out.setdefault(norm_name(r["athlete_display_name"]), []).append(g)
    return out


def fallback_dk(day: dt.date, salaries: dict, log=print) -> dict:
    """{norm_name: projected DK points} for players without props: the trained fallback model for everyone recent_dk()
    passes (played in his team's last game, 3+ games this season) who is in `salaries` ({norm_name: DK salary}), plus
    recent_sitters() at SIT_PPLAY x the model (or x their last-10 average); pass only players DK doesn't list as out.
    Anything missing (model file, lightgbm, box scores, salary) falls back to recent_dk's last-10 average."""
    global _fb_booster
    base = recent_dk(day, log=log)
    if not base:
        return base
    sit = {n: v for n, v in recent_sitters(day, log=log).items() if n not in base and n in salaries}
    try:
        if _fb_booster is None:
            import lightgbm as lgb
            _fb_booster = lgb.Booster(model_file=FB_MODEL)
        games = _fb_games(day, log)
    except Exception as e:  # noqa: BLE001
        log(f"  trained fallback unavailable ({e}) - using the last-10 average")
        return {**base, **{n: round(v * SIT_PPLAY, 2) for n, v in sit.items()}}
    names = [n for n in base if n in salaries and games.get(n)]
    sitn = [n for n in sorted(sit) if games.get(n)]
    out = dict(base)
    if names or sitn:
        X = [[fallback_features(games[n], salaries[n])[k] for k in FB_FEATS] for n in names + sitn]
        for n, v in zip(names + sitn, _fb_booster.predict(X)):
            out[n] = round(max(float(v), 0.0) * (SIT_PPLAY if n in sit else 1.0), 2)
    log(f"  fallback: trained model for {len(names)} of {len(base)} eligible players (the rest keep the last-10 average)"
        f" + {len(sitn)} who sat their team's last game (x{SIT_PPLAY})")
    return out

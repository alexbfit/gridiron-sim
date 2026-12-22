"""
How often each defense blitzes, per team and week, for the RB blitz rule in ext_projections.py.

  python jobs/blitz.py                      # current season -> data/blitz/<season>.csv (nightly-ingest runs this)
  python jobs/blitz.py --season 2026

One row per defense and week: season, week, team (nflverse code), plays (charted pass plays), blitz (share of them with at
least one blitzer, FTN charting via nflverse). Reads nflverse only; no database. An empty or partial download never
replaces a fuller file.

The rule (the constants live here; ext_projections applies it):
  z      = (mean of the opponent's weekly shares this season, weeks before the slate - league mean) / league SD, clipped to +/-2;
           needs 3+ charted games for the opponent and for at least 24 teams, so it starts around week 4
  factor = 1 - BLITZ_K * z, for RBs projected BLITZ_MIN_PROJ+ after the implied-total rule

Evidence (research loop S267-S318): RBs projected 10+ score 5.3% less than projected per SD in 2016-21 (n 2,417, t -3.9) and
5.7% less in 2024-26 (n 898, t -3.2). Lineup picks with a 4.5% cut: small gains, not significant on every slate type.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FIELDS = ["season", "week", "team", "plays", "blitz"]
BLITZ_K, BLITZ_MIN_PROJ, Z_CLIP = 0.045, 10.0, 2.0
MIN_GAMES, MIN_TEAMS = 3, 24
MAX_LAG = 2                 # newest charted week may be at most this many weeks before the slate


def path_for(season, root=REPO):
    return Path(root) / "data" / "blitz" / f"{int(season)}.csv"


def read(season, root=REPO):
    p = path_for(season, root)
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return [{"week": int(r["week"]), "team": r["team"], "blitz": float(r["blitz"])} for r in csv.DictReader(f)]


def blitz_z(rows, week):
    """{team: clipped z} from weeks before `week`; {} when the charting is too thin or too old."""
    past = [r for r in rows if r["week"] < int(week)]
    if not past or max(r["week"] for r in past) < int(week) - MAX_LAG:
        return {}
    by_team = {}
    for r in past:
        by_team.setdefault(r["team"], []).append(r["blitz"])
    means = {t: statistics.fmean(v) for t, v in by_team.items() if len(v) >= MIN_GAMES}
    if len(means) < MIN_TEAMS:
        return {}
    mid, sd = statistics.fmean(means.values()), statistics.stdev(means.values())
    if not sd:
        return {}
    return {t: max(-Z_CLIP, min(Z_CLIP, (m - mid) / sd)) for t, m in means.items()}


def rb_factor(z, proj):
    return 1 - BLITZ_K * z if z is not None and proj >= BLITZ_MIN_PROJ else 1.0


def build(season):
    import nflreadpy as nfl
    import polars as pl
    pbp = (nfl.load_pbp([season]).filter((pl.col("season_type") == "REG") & (pl.col("pass") == 1))
           .select("game_id", pl.col("play_id").cast(pl.Int64), "week", "defteam"))
    ftn = nfl.load_ftn_charting([season]).select(pl.col("nflverse_game_id").alias("game_id"),
                                                 pl.col("nflverse_play_id").cast(pl.Int64).alias("play_id"), "n_blitzers")
    out = (pbp.join(ftn, on=["game_id", "play_id"], how="inner").filter(pl.col("n_blitzers").is_not_null() & pl.col("defteam").is_not_null())
           .group_by("week", "defteam").agg(pl.len().alias("plays"), (pl.col("n_blitzers") > 0).mean().alias("blitz"))
           .sort("week", "defteam"))
    return [{"season": season, "week": r["week"], "team": r["defteam"], "plays": r["plays"], "blitz": f"{r['blitz']:.4f}"}
            for r in out.iter_rows(named=True)]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write each defense's weekly blitz share (nflverse FTN charting).")
    today = dt.date.today()
    ap.add_argument("--season", type=int, default=today.year if today.month >= 8 else today.year - 1)
    args = ap.parse_args(argv)
    rows, have = build(args.season), read(args.season)
    if len(rows) < len(have):
        print(f"blitz: download has {len(rows)} team-weeks, the file has {len(have)}; kept the file", file=sys.stderr)
        return 1
    p = path_for(args.season)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"blitz: {len(rows)} team-weeks through week {max((r['week'] for r in rows), default=0)} -> {p.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

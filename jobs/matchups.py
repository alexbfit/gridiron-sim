"""
Weekly matchup board: where an offense's strength meets a defense's weakness, and which defenders are missing.

  python jobs/matchups.py --latest --out web/data/matchups.json     # the latest slate (what the workflows run)
  python jobs/matchups.py --season 2026 --week 12                   # any week, every game, no slate needed
  python jobs/matchups.py --season 2026 --week 12 --json /tmp/m.json

Read-only. Play-by-play, snap counts, injury reports and the PFR coverage / pressure charting come from nflverse;
the slate's players, salaries and projections come from Supabase with the public key.

What it measures, per offense against the defense it faces, from each team's last LOOKBACK games before the week:
  pass       offense EPA per dropback        vs  defense EPA allowed per dropback
  run        offense EPA per designed rush   vs  defense EPA allowed per rush
  pressure   pressure rate the offense allows vs pressure rate the defense gets      (high = bad for the offense)
  position   DraftKings points the defense gives each position, measured against what those same offenses score
             in their other games (so a soft schedule does not look like a soft defense)
  coverage   each defender's targets, yards per target and passer rating allowed (PFR charting)
  personnel  regular defenders (and offensive linemen) who are out, doubtful or missed the last game

Every unit number is a z-score across the league, signed so that POSITIVE FAVOURS THE OFFENSE. A spot's score is the
plain average of its parts plus 0.5 per missing regular in the unit that matters. The weights are not fitted.

THE BOARD IS INFORMATION, NOT A LINEUP RULE. Team-level matchups were tested on 2024-25 (project doc
matchups-backtest.md): they predicted ownership, not points beyond the projection. Nothing here feeds the builder.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from collections import defaultdict

import polars as pl

LOOKBACK = 6            # games per team
MIN_GAMES = 3           # a team needs this many games before the week to be rated
REGULAR_PCT = 0.60      # average snap share (in games played) that makes a defender or lineman a regular
REGULAR_GAMES = 3       # ... over at least this many of the lookback games
COVER_MIN_TGT = 12      # targets before a defender's coverage numbers are shown
OUT_STATUS = {"Out", "Doubtful"}
SECONDARY = {"CB", "S", "DB", "FS", "SS"}
FRONT = {"DE", "DT", "NT", "LB", "OLB", "ILB", "MLB", "DL", "EDGE"}
OLINE = {"T", "G", "C", "OL", "OT", "OG"}
POSITIONS = ("QB", "RB", "WR", "TE")
PERSONNEL_BUMP = 0.5


# ------------------------------------------------------------------ data
def load_nflverse(season: int) -> dict:
    """Every nflverse table the board uses. A table that fails to load comes back empty; the board degrades, it does not die."""
    import nflreadpy as nfl
    out = {}
    for name, fn in (("pbp", lambda: nfl.load_pbp([season])), ("snaps", lambda: nfl.load_snap_counts([season])),
                     ("injuries", lambda: nfl.load_injuries([season])), ("stats", lambda: nfl.load_player_stats([season], summary_level="week")),
                     ("pfr_def", lambda: nfl.load_pfr_advstats([season], stat_type="def", summary_level="week")),
                     ("pfr_pass", lambda: nfl.load_pfr_advstats([season], stat_type="pass", summary_level="week"))):
        try:
            out[name] = fn()
        except Exception as e:
            print(f"  nflverse {name}: {type(e).__name__} - skipped", file=sys.stderr)
            out[name] = pl.DataFrame()
    return out


def last_games(df: pl.DataFrame, team_col: str, week: int, n: int = LOOKBACK) -> pl.DataFrame:
    """Rows from each team's last n games before `week` (regular season)."""
    if df.is_empty():
        return df
    d = df.filter(pl.col("week") < week)
    if "season_type" in d.columns:
        d = d.filter(pl.col("season_type") == "REG")
    elif "game_type" in d.columns:
        d = d.filter(pl.col("game_type") == "REG")
    wk = d.select([team_col, "week"]).unique().sort([team_col, "week"], descending=[False, True])
    wk = wk.with_columns(pl.col("week").rank("ordinal", descending=True).over(team_col).alias("_r")).filter(pl.col("_r") <= n).drop("_r")
    return d.join(wk, on=[team_col, "week"], how="inner")


def zmap(values: dict, flip: bool = False) -> dict:
    """z-score a {team: value} map across the league; flip the sign when a high raw value is bad for the offense."""
    xs = [v for v in values.values() if v is not None and not math.isnan(v)]
    if len(xs) < 4:
        return {k: 0.0 for k in values}
    m = sum(xs) / len(xs)
    sd = (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5 or 1.0
    return {k: (0.0 if v is None or math.isnan(v) else round((-1 if flip else 1) * (v - m) / sd, 2)) for k, v in values.items()}


# ------------------------------------------------------------------ units
def unit_stats(pbp: pl.DataFrame, week: int) -> dict:
    """{team: {off_pass, off_rush, def_pass, def_rush, off_xpl_pass, def_xpl_pass, off_xpl_rush, def_xpl_rush, off_press, def_press, games}}"""
    out = defaultdict(dict)
    if pbp.is_empty():
        return out
    p = pbp.filter(pl.col("epa").is_not_null() & pl.col("posteam").is_not_null() & ((pl.col("pass") == 1) | (pl.col("rush") == 1)))
    for side, col in (("off", "posteam"), ("def", "defteam")):
        d = last_games(p, col, week)
        g = d.group_by(col).agg(
            pl.col("week").n_unique().alias("games"),
            pl.col("epa").filter(pl.col("pass") == 1).mean().alias("pass"),
            pl.col("epa").filter(pl.col("rush") == 1).mean().alias("rush"),
            (pl.col("yards_gained").filter(pl.col("pass") == 1) >= 20).mean().alias("xpl_pass"),
            (pl.col("yards_gained").filter(pl.col("rush") == 1) >= 10).mean().alias("xpl_rush"),
            ((pl.col("sack").fill_null(0) + pl.col("qb_hit").fill_null(0)).filter(pl.col("pass") == 1) > 0).mean().alias("press"),
            (pl.col("pass") == 1).sum().alias("dropbacks"))
        for r in g.iter_rows(named=True):
            t = out[r[col]]
            t[f"{side}_games"] = r["games"]
            for k in ("pass", "rush", "xpl_pass", "xpl_rush", "press", "dropbacks"):
                t[f"{side}_{k}"] = r[k]
    return out


def pfr_pressure(units: dict, pfr_def: pl.DataFrame, pfr_pass: pl.DataFrame, week: int) -> None:
    """Replace the sack + hit proxy with charted pressures where PFR has them."""
    if not pfr_def.is_empty() and "def_pressures" in pfr_def.columns:
        d = last_games(pfr_def, "team", week).group_by("team").agg(pl.col("def_pressures").fill_null(0).sum().alias("p"))
        for r in d.iter_rows(named=True):
            db = units.get(r["team"], {}).get("def_dropbacks")
            if db:
                units[r["team"]]["def_press"] = r["p"] / db
    if not pfr_pass.is_empty() and "times_pressured" in pfr_pass.columns:
        d = last_games(pfr_pass, "team", week).group_by("team").agg(pl.col("times_pressured").fill_null(0).sum().alias("p"))
        for r in d.iter_rows(named=True):
            db = units.get(r["team"], {}).get("off_dropbacks")
            if db:
                units[r["team"]]["off_press"] = r["p"] / db


def dk_points(stats: pl.DataFrame) -> pl.DataFrame:
    c = lambda n: pl.col(n).fill_null(0) if n in stats.columns else pl.lit(0)
    return stats.with_columns((
        c("passing_yards") * 0.04 + c("passing_tds") * 4 - c("passing_interceptions") + (c("passing_yards") >= 300) * 3
        + c("rushing_yards") * 0.1 + c("rushing_tds") * 6 + (c("rushing_yards") >= 100) * 3
        + c("receptions") + c("receiving_yards") * 0.1 + c("receiving_tds") * 6 + (c("receiving_yards") >= 100) * 3
        - c("rushing_fumbles_lost") - c("receiving_fumbles_lost") - c("sack_fumbles_lost")
        + (c("passing_2pt_conversions") + c("rushing_2pt_conversions") + c("receiving_2pt_conversions")) * 2).alias("dk"))


def position_allowed(stats: pl.DataFrame, week: int) -> dict:
    """{defense: {pos: adjusted DK points allowed per game}}: each game is measured against what that offense's
    position group averages in its OTHER games before the week, so the number is the defense, not the schedule."""
    out = defaultdict(dict)
    if stats.is_empty():
        return out
    s = dk_points(stats.filter((pl.col("week") < week) & pl.col("position").is_in(POSITIONS)
                               & (pl.col("season_type") == "REG" if "season_type" in stats.columns else pl.lit(True))))
    g = s.group_by(["team", "opponent_team", "week", "position"]).agg(pl.col("dk").sum())
    tot = g.group_by(["team", "position"]).agg(pl.col("dk").sum().alias("sum"), pl.len().alias("n"))
    g = g.join(tot, on=["team", "position"]).filter(pl.col("n") >= 2).with_columns(
        (pl.col("dk") - (pl.col("sum") - pl.col("dk")) / (pl.col("n") - 1)).alias("resid"))
    g = last_games(g.rename({"opponent_team": "defteam"}), "defteam", week)
    for r in g.group_by(["defteam", "position"]).agg(pl.col("resid").mean(), pl.col("dk").mean().alias("raw")).iter_rows(named=True):
        out[r["defteam"]][r["position"]] = {"adj": round(r["resid"], 2), "raw": round(r["raw"], 1)}
    return out


def passer_rating(cmp, att, yds, td, ints) -> float | None:
    if not att:
        return None
    clamp = lambda x: max(0.0, min(2.375, x))
    a, b = clamp((cmp / att - 0.3) * 5), clamp((yds / att - 3) * 0.25)
    c, d = clamp(td / att * 20), clamp(2.375 - ints / att * 25)
    return round((a + b + c + d) / 6 * 100, 1)


def coverage(pfr_def: pl.DataFrame, snaps: pl.DataFrame, week: int) -> dict:
    """{defense: [defender rows sorted weakest first]} from each defense's last LOOKBACK games."""
    out = defaultdict(list)
    if pfr_def.is_empty() or "def_targets" not in pfr_def.columns:
        return out
    pos = {}
    if not snaps.is_empty():
        for r in snaps.filter(pl.col("defense_snaps") > 0).group_by("pfr_player_id").agg(pl.col("position").last()).iter_rows(named=True):
            pos[r["pfr_player_id"]] = r["position"]
    d = last_games(pfr_def, "team", week)
    n = lambda c: pl.col(c).fill_null(0).sum()
    g = d.group_by(["team", "pfr_player_id"]).agg(pl.col("pfr_player_name").last().alias("name"), n("def_targets").alias("tgt"),
                                                   n("def_completions_allowed").alias("cmp"), n("def_yards_allowed").alias("yds"),
                                                   n("def_receiving_td_allowed").alias("td"), n("def_ints").alias("ints"))
    for r in g.filter(pl.col("tgt") >= COVER_MIN_TGT).iter_rows(named=True):
        out[r["team"]].append({"name": r["name"], "pos": pos.get(r["pfr_player_id"], ""), "targets": int(r["tgt"]),
                               "yds_per_tgt": round(r["yds"] / r["tgt"], 1), "td": int(r["td"]),
                               "rating": passer_rating(r["cmp"], r["tgt"], r["yds"], r["td"], r["ints"])})
    for t in out:
        out[t].sort(key=lambda x: -(x["rating"] or 0))
    return out


def regulars(snaps: pl.DataFrame, week: int, side: str = "defense") -> dict:
    """{team: [{name, pos, pct, missed_last}]}: players who are regulars on that side of the ball."""
    out = defaultdict(list)
    if snaps.is_empty():
        return out
    pct, cnt = f"{side}_pct", f"{side}_snaps"
    d = last_games(snaps, "team", week)
    last_wk = {r["team"]: r["week"] for r in d.group_by("team").agg(pl.col("week").max()).iter_rows(named=True)}
    g = d.filter(pl.col(cnt) > 0).group_by(["team", "player"]).agg(pl.col("position").last(), pl.col(pct).mean().alias("pct"),
                                                                    pl.len().alias("gp"), pl.col("week").max().alias("last"))
    for r in g.filter((pl.col("pct") >= REGULAR_PCT) & (pl.col("gp") >= REGULAR_GAMES)).iter_rows(named=True):
        out[r["team"]].append({"name": r["player"], "pos": r["position"], "pct": round(r["pct"], 2), "missed_last": r["last"] < last_wk[r["team"]]})
    return out


def norm(name: str) -> str:
    s = "".join(ch for ch in (name or "").lower() if ch.isalnum() or ch == " ")
    for suf in (" jr", " sr", " ii", " iii", " iv", " v"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    return " ".join(s.split())


def missing(regs: dict, injuries: pl.DataFrame, week: int, groups: set) -> tuple[dict, bool]:
    """{team: [regulars in `groups` who are out / doubtful / questionable this week, or missed the last game with no
    report line (injured reserve drops off the report)]}, and whether this week's injury report exists yet."""
    status, posted = {}, False
    if not injuries.is_empty():
        wk = injuries.filter(pl.col("week") == week)
        posted = wk.height > 0
        for r in wk.iter_rows(named=True):
            status[(r["team"], norm(r["full_name"]))] = (r.get("report_status") or "", r.get("report_primary_injury") or "")
    out = defaultdict(list)
    for team, players in regs.items():
        for p in players:
            if p["pos"] not in groups:
                continue
            st, inj = status.get((team, norm(p["name"])), ("", ""))
            if st in OUT_STATUS:
                out[team].append({**p, "status": st, "injury": inj, "out": True})
            elif p["missed_last"] and not st:
                out[team].append({**p, "status": "missed last game", "injury": "", "out": True})
            elif st == "Questionable":
                out[team].append({**p, "status": st, "injury": inj, "out": False})
    return out, posted


# ------------------------------------------------------------------ the board
def build_board(data: dict, season: int, week: int, games: list[dict], players: list[dict] | None = None) -> dict:
    """games: [{home_team, away_team, gameday, gametime, spread_line, total_line}]; players: slate board rows (optional)."""
    units = unit_stats(data["pbp"], week)
    pfr_pressure(units, data["pfr_def"], data["pfr_pass"], week)
    rated = {t for t, u in units.items() if min(u.get("off_games", 0), u.get("def_games", 0)) >= MIN_GAMES}
    col = lambda k: {t: units[t].get(k) for t in rated}
    z = {"off_pass": zmap(col("off_pass")), "off_rush": zmap(col("off_rush")), "def_pass": zmap(col("def_pass")), "def_rush": zmap(col("def_rush")),
         "off_press": zmap(col("off_press"), flip=True), "def_press": zmap(col("def_press"), flip=True)}
    dvp = position_allowed(data["stats"], week)
    dvp_z = {pos: zmap({t: dvp[t][pos]["adj"] for t in dvp if pos in dvp[t]}) for pos in POSITIONS}
    cover = coverage(data["pfr_def"], data["snaps"], week)
    def_reg, off_reg = regulars(data["snaps"], week, "defense"), regulars(data["snaps"], week, "offense")
    sec_out, posted = missing(def_reg, data["injuries"], week, SECONDARY)
    front_out, _ = missing(def_reg, data["injuries"], week, FRONT)
    ol_out, _ = missing(off_reg, data["injuries"], week, OLINE)

    by_team = defaultdict(list)
    for p in players or []:
        if p.get("mean") is not None and p.get("position") in POSITIONS:
            by_team[p["team"]].append(p)

    def who(team, want):
        """The slate players a spot points at: `want` = [(position, how many)], best projection first."""
        out = []
        for pos, k in want:
            ps = sorted((p for p in by_team.get(team, []) if p["position"] == pos), key=lambda p: -float(p["mean"]))[:k]
            out += [{"name": p["player_name"].strip(), "pos": pos, "salary": p.get("salary"), "proj": round(float(p["mean"]), 1),
                     **({"own": round(float(p["own"]), 1)} if p.get("own") is not None else {})} for p in ps]
        return out

    r2 = lambda x: None if x is None else round(x, 3)
    tag = lambda ps, team, unit: [{**p, "team": team, "unit": unit} for p in ps if p["out"]]
    out_games, spots = [], []
    for g in games:
        sides = []
        for off, de in ((g["away_team"], g["home_team"]), (g["home_team"], g["away_team"])):
            if off not in rated or de not in rated:
                sides.append({"off": off, "def": de, "rated": False})
                continue
            n_sec = sum(p["out"] for p in sec_out.get(de, [])); n_front = sum(p["out"] for p in front_out.get(de, []))
            n_ol = sum(p["out"] for p in ol_out.get(off, []))
            pz = lambda pos: dvp_z[pos].get(de, 0.0)
            pass_edge = round((z["off_pass"][off] + z["def_pass"][de]) / 2, 2)
            run_edge = round((z["off_rush"][off] + z["def_rush"][de]) / 2, 2)
            # pressure: both parts are already flipped (positive = clean pocket for this offense)
            pocket = round((z["off_press"][off] + z["def_press"][de]) / 2, 2)
            side = {"off": off, "def": de, "rated": True,
                    "pass": {"off": z["off_pass"][off], "def": z["def_pass"][de], "edge": pass_edge,
                             "off_epa": r2(units[off]["off_pass"]), "def_epa": r2(units[de]["def_pass"])},
                    "run": {"off": z["off_rush"][off], "def": z["def_rush"][de], "edge": run_edge,
                            "off_epa": r2(units[off]["off_rush"]), "def_epa": r2(units[de]["def_rush"])},
                    "pocket": {"off": z["off_press"][off], "def": z["def_press"][de], "edge": pocket,
                               "off_rate": r2(units[off].get("off_press")), "def_rate": r2(units[de].get("def_press"))},
                    "position": {pos: {"z": pz(pos), **dvp.get(de, {}).get(pos, {})} for pos in POSITIONS},
                    "weak_cover": cover.get(de, [])[:2], "strong_cover": cover.get(de, [])[-1:] if len(cover.get(de, [])) > 2 else [],
                    "def_out": sec_out.get(de, []) + front_out.get(de, []), "ol_out": ol_out.get(off, []),
                    "n_out": {"secondary": n_sec, "front": n_front, "oline": n_ol}}
            sides.append(side)
            common = {"off": off, "def": de, "game": f"{g['away_team']} @ {g['home_team']}"}
            spots.append({**common, "kind": "pass", "label": f"{off} passing game",
                          "score": round((pass_edge * 2 + pz("WR") + pocket) / 4 + PERSONNEL_BUMP * n_sec - PERSONNEL_BUMP * 0.5 * n_ol, 2),
                          "parts": {"offense": z["off_pass"][off], "defense": z["def_pass"][de], "WR points allowed": pz("WR"), "pocket": pocket},
                          "missing": tag(sec_out.get(de, []), de, "defense") + tag(ol_out.get(off, []), off, "offensive line"),
                          "players": who(off, [("QB", 1), ("WR", 2), ("TE", 1)])})
            spots.append({**common, "kind": "run", "label": f"{off} run game",
                          "score": round((run_edge * 2 + pz("RB")) / 3 + PERSONNEL_BUMP * n_front - PERSONNEL_BUMP * 0.5 * n_ol, 2),
                          "parts": {"offense": z["off_rush"][off], "defense": z["def_rush"][de], "RB points allowed": pz("RB")},
                          "missing": tag(front_out.get(de, []), de, "defense") + tag(ol_out.get(off, []), off, "offensive line"),
                          "players": who(off, [("RB", 2)])})
            spots.append({**common, "kind": "te", "label": f"{off} tight end",
                          "score": round((pz("TE") * 2 + z["def_pass"][de]) / 3, 2),
                          "parts": {"TE points allowed": pz("TE"), "defense": z["def_pass"][de]},
                          "missing": [], "players": who(off, [("TE", 1)])})
        out_games.append({"game": f"{g['away_team']} @ {g['home_team']}", "gameday": g.get("gameday"), "gametime": g.get("gametime"),
                          "total": g.get("total_line"), "spread": g.get("spread_line"), "sides": sides})
    spots.sort(key=lambda s: -s["score"])
    return {"season": season, "week": week, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "lookback": LOOKBACK, "injury_report_posted": posted, "games": out_games, "spots": spots,
            "note": "z-scores across the league, positive favours the offense; untested weights; information only"}


# ------------------------------------------------------------------ cli
def slate_inputs(rest, slate_key=None):
    params = {"select": "slate_id,slate_key,season,week,game_ids", "order": "imported_at.desc", "limit": "1"}
    if slate_key:
        params["slate_key"] = f"eq.{slate_key}"
    s = rest.get("slates", params)[0]
    games = rest.get("games", {"select": "game_id,home_team,away_team,gameday,gametime,spread_line,total_line",
                               "game_id": "in.(" + ",".join(s.get("game_ids") or []) + ")", "order": "gameday,gametime"})
    players = rest.get("slate_board", {"select": "*", "slate_id": f"eq.{s['slate_id']}", "limit": "3000"})
    return s, games, players


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--latest", action="store_true", help="the latest slate (default when no --season/--week)")
    ap.add_argument("--slate-key")
    ap.add_argument("--season", type=int)
    ap.add_argument("--week", type=int)
    ap.add_argument("--out", help="write the board here (web/data/matchups.json)")
    ap.add_argument("--json", help="same as --out (kept for the other jobs' habit)")
    ap.add_argument("--top", type=int, default=12, help="spots to print")
    args = ap.parse_args()
    from preflight import Rest
    rest = Rest()
    slate_key = None
    if args.season and args.week and not args.slate_key:
        season, week, players = args.season, args.week, None
        games = rest.get("games", {"select": "game_id,home_team,away_team,gameday,gametime,spread_line,total_line",
                                   "season": f"eq.{season}", "week": f"eq.{week}", "order": "gameday,gametime"})
    else:
        s, games, players = slate_inputs(rest, args.slate_key)
        season, week, slate_key = int(s["season"]), int(s["week"]), s["slate_key"]
    if not games:
        raise SystemExit(f"no games for {season} week {week}")
    board = build_board(load_nflverse(season), season, week, games, players)
    board["slate"] = slate_key
    rated = sum(s.get("rated", False) for g in board["games"] for s in g["sides"])
    print(f"{slate_key or f'{season} week {week}'}: {len(games)} games, {rated} of {2 * len(games)} sides rated, "
          f"injury report {'posted' if board['injury_report_posted'] else 'NOT posted yet (missed-last-game flags only)'}")
    for s in board["spots"][: args.top]:
        miss = ", ".join(f"{p['team']} {p['name']} ({p['pos']}, {p['status']})" for p in s["missing"])
        names = ", ".join(p["name"] for p in s["players"])
        print(f"  {s['score']:+5.2f}  {s['label']:<22} vs {s['def']:<4} {' '.join(f'{k} {v:+.1f}' for k, v in s['parts'].items())}"
              + (f" | missing: {miss}" if miss else "") + (f" | {names}" if names else ""))
    path = args.out or args.json
    if path:
        with open(path, "w") as f:
            json.dump(board, f, separators=(",", ":"))
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)

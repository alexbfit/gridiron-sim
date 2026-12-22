"""
Pick the Sunday projection setup and write the outside-projection file the builder / late swap read.

  SS=$(python ext_projections.py --fresh-since 06:00)      # 9:30 build: sportsbook props must be from this morning
  SS=$(python ext_projections.py)                          # late swaps: props are frozen at kickoff, any age counts
  python ext_projections.py --slate-key DK-2026-03-main --setup props --out-dir /tmp   # force a setup (testing)

Prints ONE line on stdout — the extra build_lineups / late_swap flags ($SS) — and a status line on stderr.
The rules are the ones the three Sunday tasks carried as pasted scripts until 9/29 (same numbers, now tested):

  1. SaberSim file ../data/projections/DK-<season>-<WW>-main_sabersim.csv exists
       -> RB implied-total adjustment on 'SS Proj' -> <out>/ss_rbadj.csv
       -> "--ext-file <out>/ss_rbadj.csv --ext-sim 1.0"                                    (setup: sabersim)
  2. else >= 150 sportsbook-sourced props rows (components.src has 'odds'; with --fresh-since, updated after
     that ET time today) -> props file with the RB rule -> <out>/props_rbadj.csv (Name, Team, Pos, Proj)
       -> "--props 0 --props-missing= --ext-file <out>/props_rbadj.csv --ext-sim 1.0
           --ext-missing QB=0.15,RB=0.8,WR=0.4,TE=0.5 --max-te 1 --min-uniq 3"               (setup: props)
     In week 18 --ext-missing is QB=0.1,RB=0.1,WR=0.1,TE=0.1,ANY=1 (resting starters have no lines).
     (fewer than 100 players in the file -> falls through to 3)
  3. else "" — props + sim defaults, weakest setup                                          (setup: none)

Props weight 0.85 (was 0.55, changed 12/9): on 2026 wk 4-13 (2,231 player-weeks) the within-game rank correlation
with actual DK points peaks at 0.85 (live .703 -> .708; flat from 0.75 to 1.0); re-ranking the live pools at 0.85 is
pick-neutral to slightly positive (research/projections/rr.py).
Props weight 1.0 (12/10, track 3 T3-164/165): players WITH a sportsbook line use the props mean only; players without one keep
the --ext-missing discounts. On 2026 wk 3-13 (3 as-of 10k sim seeds, 30K real Milly entries a week) the sim's separation of the
real top-0.1% lineups goes 1.40 (0.85) -> 1.51 (1.0), vs 1.38 with SaberSim's means for the same players. On regenerated 2026
pools graded on the real Millys, 1.0 vs 0.85: pool best vs the 10th +4.6 (t 1.7), entered-20 field pct +3 to +4 (all 3 seeds up),
top-1% hits flat. Not significant on 11 weeks; the learn loop's ext_sim refit (GRID_W .50-1.0) keeps checking it weekly.

RB implied-total rule (adopted 9/26): RB proj x clip(1 + 0.0115 * (team implied total - 22.5), 0.85, 1.15),
implied = total/2 +/- spread/2 (nflverse spread_line > 0 = home favoured).

RB blitz rule (12/22, research S267-S318): an RB still projected 10+ after that rule is cut 4.5% per SD the opponent blitzes
more than the league this season (raised when it blitzes less; max +/-9%). See jobs/blitz.py; data/blitz/<season>.csv is
written nightly. Missing, thin or old charting = no change. Applies to the props setup only, not to SaberSim files.

Short-handed receiver rules (12/22, research S370-S407): a cheap WR gets +0.6 when a starting WR on his team misses his first
game, and a QB gets +0.4 when the other team has a starting WR or TE Out, or +2.0 (and his top WR +1.0) when the lines expect
his own team to score 25 or more. See jobs/shorthanded.py. Props setup only, and only players who have a props projection.
Exit code 0 always when a setup was chosen (even 'none'); 1 only if the database can't be read.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import blitz
import shorthanded
from preflight import FINAL_WEEK, Rest, parse_ts, min_book_props

ET = ZoneInfo("America/New_York")
ALIAS = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
MIN_BOOKS = 150             # 12-game slate; the live threshold is preflight.min_book_props(games on the slate)
MIN_PROPS_FILE = 100
RB_K, RB_BASE, RB_LO, RB_HI = 0.0115, 22.5, 0.85, 1.15
PROPS_FLAGS = "--props 0 --props-missing= --ext-file {f} --ext-sim 1.0 --ext-missing QB=0.15,RB=0.8,WR=0.4,TE=0.5 --max-te 1 --min-uniq 3"
# Final week (12/22, NP7-NP14): starters who rest have no prop lines, and the sim can't tell (in the 2024 and 2025 week 18s
# regulars without complete lines averaged 12.8 on form and scored 6.9). ANY=1 drops the "team is posted" test, so every
# player without lines is cut to a tenth, on every team. Weeks 1-17 keep the discounts above.
FINAL_WEEK_MISSING = "QB=0.1,RB=0.1,WR=0.1,TE=0.1,ANY=1"
SABERSIM_FLAGS = "--ext-file {f} --ext-sim 1.0"
REPO = Path(__file__).resolve().parent.parent


def implied_totals(games):
    imp = {}
    for g in games:
        if g.get("spread_line") is None or g.get("total_line") is None:
            continue
        t, s = float(g["total_line"]), float(g["spread_line"])
        imp[g["home_team"]] = t / 2 + s / 2
        imp[g["away_team"]] = t / 2 - s / 2
    return imp


def rb_factor(implied):
    return min(RB_HI, max(RB_LO, 1 + RB_K * (implied - RB_BASE)))


def sabersim_file(season, week, root=REPO):
    p = root / "data" / "projections" / f"DK-{season}-{int(week):02d}-main_sabersim.csv"
    return p if p.exists() else None


def write_sabersim(src, imp, out):
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig", newline="")))
    n = 0
    for r in rows:
        it = imp.get(ALIAS.get(r.get("Team"), r.get("Team")))
        if r.get("Pos") == "RB" and it is not None and r.get("SS Proj"):
            r["SS Proj"] = f"{float(r['SS Proj']) * rb_factor(it):.2f}"
            n += 1
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows), n


def opponents(games):
    opp = {}
    for g in games:
        opp[g["home_team"]], opp[g["away_team"]] = g["away_team"], g["home_team"]
    return opp


def opponent_blitz(games, season, week, root=REPO):
    """{team: its opponent's blitz z}; {} when the charting can't be used. Never stops a build."""
    try:
        z = blitz.blitz_z(blitz.read(season, root), week)
    except Exception as e:
        print(f"ext_projections: blitz file not used ({e})", file=sys.stderr)
        return {}
    return {t: z[o] for t, o in opponents(games).items() if o in z}


def missing_starters(rest, season, week):
    """(teams with a starting WR newly Out, teams with a starting WR or TE Out); empty when it can't be read. Never stops a build."""
    try:
        return shorthanded.fetch(rest, season, week)
    except Exception as e:
        print(f"ext_projections: short-handed receiver rules not used ({e})", file=sys.stderr)
        return set(), set()


def write_props(board, props, imp, out, blitz_of=None, opp_of=None, missing=(frozenset(), frozenset()), raised=None):
    rows, n = [], 0
    top_wr = {}                                              # team -> its highest projected WR
    for p in props:
        b = board.get(p["site_player_id"])
        if b and b["position"] == "WR" and p.get("mean") is not None:
            top_wr[b["team"]] = max(top_wr.get(b["team"], (0.0, "")), (float(p["mean"]), p["site_player_id"]))
    for p in props:
        b = board.get(p["site_player_id"])
        if not b or p.get("mean") is None:
            continue
        proj = float(p["mean"])
        it = imp.get(ALIAS.get(b["team"], b["team"]))
        if b["position"] == "RB" and it is not None:
            proj *= rb_factor(it)
            n += 1
        if b["position"] == "RB":
            proj *= blitz.rb_factor((blitz_of or {}).get(ALIAS.get(b["team"], b["team"])), proj)
        team = ALIAS.get(b["team"], b["team"])
        add = shorthanded.points(b["position"], team, (opp_of or {}).get(team), b.get("salary"), proj, *missing,
                                 implied=it, top_wr=top_wr.get(b["team"], (0.0, ""))[1] == p["site_player_id"])
        if add and raised is not None:
            raised.append(f"{b['player_name']} +{add:g}")
        rows.append({"Name": b["player_name"], "Team": b["team"], "Pos": b["position"], "Proj": f"{proj + add:.2f}"})
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Name", "Team", "Pos", "Proj"])
        w.writeheader()
        w.writerows(rows)
    return len(rows), n


def choose(rest, slate_key=None, setup="auto", out_dir="/tmp", fresh_since=None, now=None, root=REPO, final_week=True):
    """Returns (flags, info dict). final_week=False keeps the normal discounts in week 18 (Battle Royale drafts days ahead,
    before most lines are posted)."""
    params = {"select": "slate_id,slate_key,season,week,game_ids", "order": "imported_at.desc", "limit": "1"}
    if slate_key:
        params["slate_key"] = f"eq.{slate_key}"
    s = rest.get("slates", params)[0]
    season, week = int(s["season"]), int(s["week"])
    games = rest.get("games", {"select": "home_team,away_team,spread_line,total_line", "season": f"eq.{season}", "week": f"eq.{week}"})
    imp = implied_totals(games)
    info = {"slate": s["slate_key"], "teams_with_lines": len(imp)}
    out_dir = Path(out_dir)

    ss = sabersim_file(season, week, root)
    if setup in ("auto", "sabersim") and ss:
        out = out_dir / "ss_rbadj.csv"
        try:
            n_rows, n_rb = write_sabersim(ss, imp, out)
            info.update(setup="sabersim", file=str(out), source=str(ss), players=n_rows, rbs_adjusted=n_rb)
            return SABERSIM_FLAGS.format(f=out), info
        except Exception as e:                               # unadjusted SaberSim beats no SaberSim
            info.update(setup="sabersim", file=str(ss), note=f"RB adjustment failed ({e}); unadjusted SaberSim file used")
            return SABERSIM_FLAGS.format(f=ss), info
    if setup == "sabersim":
        raise SystemExit(f"no SaberSim file for {season} week {week}")

    props = rest.get("slate_projections", {"select": "site_player_id,mean,components,updated_at", "slate_id": f"eq.{s['slate_id']}",
                                           "method": "eq.props", "limit": "3000"})
    cutoff = None
    if fresh_since:
        hh, mm = (int(x) for x in fresh_since.split(":"))
        today = (now or dt.datetime.now(ET)).astimezone(ET).date()
        cutoff = dt.datetime.combine(today, dt.time(hh, mm), ET)
    books = [r for r in props if "odds" in (((r.get("components") or {}).get("src")) or [])
             and (cutoff is None or parse_ts(r["updated_at"]) >= cutoff)]
    need = min_book_props(len(s.get("game_ids") or []), week)
    min_file = min(MIN_PROPS_FILE, need) if week == FINAL_WEEK else MIN_PROPS_FILE
    info.update(props_rows=len(props), book_rows=len(books), books_needed=need, books=len(books) >= need)
    if setup in ("auto", "props") and (len(books) >= need or setup == "props"):
        board = {r["site_player_id"]: r for r in rest.get("slate_board", {"select": "site_player_id,player_name,team,position,salary",
                                                                           "slate_id": f"eq.{s['slate_id']}", "limit": "3000"})}
        out = out_dir / "props_rbadj.csv"
        bz = opponent_blitz(games, season, week, root)
        raised = []
        n_rows, n_rb = write_props(board, props, imp, out, bz, opponents(games), missing_starters(rest, season, week), raised)
        info.update(file=str(out), players=n_rows, rbs_adjusted=n_rb, blitz_teams=len(bz), shorthanded=raised)
        if n_rows >= min_file:
            info["setup"] = "props"
            flags = PROPS_FLAGS.format(f=out)
            if final_week and week == FINAL_WEEK:
                flags = re.sub(r"--ext-missing \S+", f"--ext-missing {FINAL_WEEK_MISSING}", flags)
                info["final_week"] = "players without complete lines cut to a tenth on every team"
            return flags, info
        info["note"] = f"props file has only {n_rows} players (< {min_file})"
    info["setup"] = "none"
    return "", info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Choose the Sunday projection setup; print the extra builder flags.")
    ap.add_argument("--slate-key")
    ap.add_argument("--setup", choices=["auto", "sabersim", "props", "none"], default="auto")
    ap.add_argument("--out-dir", default="/tmp")
    ap.add_argument("--fresh-since", metavar="HH:MM", help="count only sportsbook props updated after this ET time today (9:30 build: 06:00)")
    ap.add_argument("--json", help="also write the decision as JSON")
    args = ap.parse_args(argv)
    if args.setup == "none":
        print("")
        print("setup: none (forced)", file=sys.stderr)
        return 0
    try:
        flags, info = choose(Rest(), args.slate_key, args.setup, args.out_dir, args.fresh_since)
    except SystemExit:
        raise
    except Exception as e:
        print(f"ext_projections: could not read the database: {e}", file=sys.stderr)
        return 1
    desc = {"sabersim": "SaberSim 1.0", "props": "props-only (sportsbook props 55% + sim)", "none": "props + sim defaults (NO sportsbook props — weakest)"}[info["setup"]]
    bits = [f"{k}={v}" for k, v in info.items() if k not in ("setup", "slate")]
    print(f"setup: {desc} — {info['slate']} — " + ", ".join(bits), file=sys.stderr)
    print(flags)
    if args.json:
        json.dump({"flags": flags, **info}, open(args.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
NBA Battle Royale on DraftKings (launched 2026-11-30): draft-room read for one slate.

The format (https://www.draftkings.com/help/rules/nba/battle-royale): a live snake draft of 7 players, 30
seconds a pick, random order; 2 G, 2 F/C, 2 Util and 1 Bench. The best legal six score and the seventh
player's points are dropped. No swaps after the draft: a player who sits scores zero. Every lineup is ranked
against the whole tournament, not its draft room. Scoring is DraftKings' usual NBA scoring. Room size and
payouts are on each tournament's details page, not in the rules: --pod sets the room size (default 6).

What this does for a slate:
  1. DraftKings pools: the Classic salary file (names, teams, injury status, season average) and the Snake file
     of the same game set (G or F/C for every player, and DraftKings' default draft rank, which is its
     "Salary" column: 1 = first). Both come from the public lobby, like jobs/sports/fetch_dk.py.
  2. Projections: jobs/sports/props_nba.py (Kalshi, plus The Odds API when ODDS_API_KEY is set). A player with
     no points prop falls back to his DraftKings season average (--fallback none turns that off). Props are
     posted on game day, so a run the night before is all fallback: a first look, not the real read.
  3. Sims: jobs/sports/sim.py draws (players independent: the engine measured NBA player-to-player correlation
     at about zero), then a sit-out draw per player: Out = always, Doubtful 80%, Questionable 40%, Probable 8%,
     everyone else 2% (--sit). A sitting player scores zero in that sim.
  4. The Battle Royale tools from jobs/battle_royale.py with the bench rule: optimal-roster table, a field of
     rooms drafted from DraftKings' default rank plus noise, top-1% and top-0.1% lines, and board tests where
     one seat drafts differently (our projection, best case, optimal rate, a safe or a boom-or-bust last pick,
     no questionable players, questionable players at full value).

Read-only apart from the files it writes to --out-dir (default data/sports/nba/<date>/battle_royale/).

Usage:
  python jobs/sports/battle_royale_nba.py                              # today's (ET) main slate
  python jobs/sports/battle_royale_nba.py --date 2026-12-01 --pod 12 --hero
  python jobs/sports/battle_royale_nba.py --dk classic.csv --snake snake.csv --props-json props.json --out-dir X
  python jobs/sports/battle_royale_nba.py --roster "name, name, name, name, name, name, name"
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
JOBS = HERE.parent
ROOT = JOBS.parent
sys.path.insert(0, str(JOBS))

import battle_royale as br                      # noqa: E402
from common import norm_name                    # noqa: E402

ET = ZoneInfo("America/New_York")
SLOTS = ["G", "G", "FC", "FC", "UTIL", "UTIL", "BENCH"]
SIT = {"OUT": 1.0, "O": 1.0, "D": 0.80, "Q": 0.40, "GTD": 0.40, "P": 0.08, "": 0.02}
SNAKE_TYPE_FALLBACK = 188                       # DraftKings' NBA "Snake" game type (7-player snake draft)
POS_LABEL = {"G": "G", "FC": "F/C"}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ------------------------------------------------------------------ DraftKings pools
def fetch_pools(date: str, out_dir: Path, group: int | None = None):
    """Download the Classic and the matching Snake CSV for the date's main slate. Returns (classic, snake|None)."""
    from fetch_dk_salaries import CSV, fetch, lobby
    from sports.fetch_dk import classic_type_id, list_groups, pick_main
    day = dt.date.fromisoformat(date)
    data = lobby("NBA")
    classic = classic_type_id("NBA", data)
    groups = list_groups("NBA", data)
    g = next((x for x in groups if x["id"] == group), None) if group else pick_main(groups, day, classic, "NBA")
    if not g:
        raise SystemExit(f"no NBA Classic slate on {date} in the DraftKings lobby")
    raw = {x.get("DraftGroupId"): x for x in data.get("DraftGroups", [])}
    key = (raw.get(g["id"]) or {}).get("GameSetKey")
    snake_type = next((t.get("GameTypeId") for t in data.get("GameTypes", []) if (t.get("Name") or "").strip().lower() == "snake"), SNAKE_TYPE_FALLBACK)
    sg = next((x for x in data.get("DraftGroups", []) if key and x.get("GameSetKey") == key and x.get("GameTypeId") == snake_type), None)
    c_path = out_dir / f"DKSalaries_NBA_{date}.csv"
    c_path.write_text(fetch(CSV.format(ct=g["contest_type"] or classic, dg=g["id"])).decode("utf-8-sig"), encoding="utf-8")
    log(f"salaries: Classic group {g['id']} ({g['games']} games)")
    s_path = None
    if sg:
        s_path = out_dir / f"DKSnake_NBA_{date}.csv"
        s_path.write_text(fetch(CSV.format(ct=snake_type, dg=sg["DraftGroupId"])).decode("utf-8-sig"), encoding="utf-8")
        log(f"snake pool: group {sg['DraftGroupId']}")
    else:
        log("snake pool: none in the lobby for this game set; positions and rank come from the Classic file")
    return c_path, s_path


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fppg_fallback(classic_rows, path: Path, scale: float = 1.0):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "proj"])
        for r in classic_rows:
            try:
                v = float(r.get("AvgPointsPerGame") or 0) * scale
            except ValueError:
                v = 0.0
            if v > 0:
                w.writerow([r.get("Name"), round(v, 2)])
    return path


def parse_sit(text: str) -> dict:
    out = dict(SIT)
    for part in (text or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            out["" if k.strip().upper() in ("OK", "NONE", "HEALTHY") else k.strip().upper()] = float(v)
    return out


# ------------------------------------------------------------------ pool
def make_pool(ps, D, classic_rows, snake_rows, sit: dict, sit_players: dict, exclude, rng):
    """Players the draft can use, with sit-outs applied to the draws. `ps`, `D` come from sports.sim.sim_matrix."""
    crow = {norm_name(r.get("Name") or ""): r for r in classic_rows}
    srow = {norm_name(r.get("Name") or ""): r for r in (snake_rows or [])}
    ex = {norm_name(n) for n in exclude}
    by_salary = {norm_name(r.get("Name") or ""): k + 1 for k, r in
                 enumerate(sorted(classic_rows, key=lambda r: -float(r.get("Salary") or 0)))}
    keep, cols = [], {k: [] for k in ("name", "pos", "team", "opp", "status", "sit", "rank", "salary", "src", "if_plays")}
    for k, p in enumerate(ps):
        n = norm_name(p["name"])
        if n in ex or p.get("cpt"):
            continue
        c, s = crow.get(n, {}), srow.get(n)
        status = ((s or {}).get("Status") or c.get("Status") or "").strip().upper()
        p_sit = sit_players.get(n, sit.get(status, sit[""]))
        if p_sit >= 1.0:
            continue
        if s is not None:
            pos = "G" if "G" in (s.get("Roster Position") or "").split("/") else "FC"
            rank = float(s.get("Salary") or 9999)
        else:
            first = ((c.get("Position") or p.get("pos_str") or "").split("/") or [""])[0]
            pos = "G" if first in ("PG", "SG", "G") else "FC"
            rank = float(by_salary.get(n, 9999))
        keep.append(k)
        for key, v in (("name", p["name"]), ("pos", pos), ("team", p["team"]), ("opp", p["opp"]), ("status", status), ("sit", p_sit),
                       ("rank", rank), ("salary", float(p.get("salary") or 0)), ("src", p.get("src") or ""), ("if_plays", float(p["proj"]))):
            cols[key].append(v)
    if not keep:
        raise SystemExit("no projected players for this slate")
    X = np.asarray(D[keep], dtype=np.float32).copy()
    sits = np.array(cols["sit"])
    X *= (rng.random(X.shape) >= sits[:, None])
    teams = sorted(set(cols["team"]) | {o for o in cols["opp"] if o})
    return {"id": [str(ps[k]["uuid"]) for k in keep], "name": cols["name"], "pos": np.array(cols["pos"]), "team": np.array(cols["team"]),
            "opp": np.array(cols["opp"]), "team_code": np.array([teams.index(t) for t in cols["team"]]), "n_teams": len(teams),
            "proj": X.mean(1).astype(np.float64), "p90": np.percentile(X, 90, axis=1), "p25": np.percentile(X, 25, axis=1), "X": X,
            "status": cols["status"], "sit": sits, "rank": np.array(cols["rank"]), "salary": np.array(cols["salary"]),
            "src": cols["src"], "if_plays": np.array(cols["if_plays"])}


def rank_board(values, tie=None, descending=True):
    """Order (1 = first pick) from a value per player."""
    v = np.asarray(values, dtype=np.float64)
    key = (-v if descending else v)
    order = np.lexsort((tie, key)) if tie is not None else np.argsort(key, kind="stable")
    board = np.empty(len(v))
    board[order] = np.arange(1, len(v) + 1)
    return board


# ------------------------------------------------------------------ bench and board tests
def board_tests(pool, adp, fmt, field, opt_rate, rng, n_rooms, noise):
    """One seat drafts as described, the others draft like the field. Rates are against the field's own lines."""
    line1, line01 = field["lines"]
    ours = br.vorp_board(pool, fmt, "proj")
    no_q = ours + 10_000 * (pool["sit"] > 0.2)
    tests = [
        ("DraftKings default rank, exactly", adp, None),
        ("Our projection", ours, None),
        ("Our projection, safe last pick (highest floor)", ours, rank_board(pool["p25"], tie=ours)),
        ("Our projection, boom-or-bust last pick (highest ceiling)", ours, rank_board(pool["p90"], tie=ours)),
        ("Our projection, no questionable players", no_q, None),
        ("Our projection, questionable players at full value", br.vorp_board(pool, fmt, "if_plays"), None),
        ("Best case (p90 over replacement)", br.vorp_board(pool, fmt, "p90"), None),
        ("Optimal rate", rank_board(opt_rate, tie=adp), None),
    ]
    out = []
    for label, board, last in tests:
        t1s, t01s, avg = [], [], []
        for seat in range(fmt.teams):
            ro = br.draft_rooms(pool, adp, fmt, n_rooms, rng, noise, 0.0, te_flex=0.0,
                                hero={"seat": seat, "board": board, "stack_pull": 0.0, "last_board": last})
            sc = br.roster_scores(ro[:, seat, :], pool, fmt)
            t1, t01 = br.rates(sc, line1, line01)
            t1s.append(float(t1.mean())); t01s.append(float(t01.mean())); avg.append(float(sc.mean()))
        out.append({"test": label, "top1": float(np.mean(t1s)), "top01": float(np.mean(t01s)), "avg": float(np.mean(avg))})
    return out


# ------------------------------------------------------------------ output
def player_rows(pool, adp, opt_tab, field):
    fp = field["players"]
    nan = lambda v: None if np.isnan(v) else float(v)
    return [{"player": pool["name"][i], "pos": POS_LABEL[pool["pos"][i]], "team": pool["team"][i], "opp": pool["opp"][i],
             "status": pool["status"][i], "sit_chance": round(float(pool["sit"][i]), 2), "source": pool["src"][i],
             "proj_if_plays": round(float(pool["if_plays"][i]), 2), "proj": round(float(pool["proj"][i]), 2),
             "p90": round(float(pool["p90"][i]), 1), "dk_rank": int(pool["rank"][i]) if pool["rank"][i] < 9999 else None,
             "adp": round(float(adp[i]), 1), "drafted": float(fp["drafted"][i]), "optimal": opt_tab[i]["opt"],
             "top5_at_pos": opt_tab[i]["top5"], "top1_when_rostered": nan(fp["top1"][i]), "top01_when_rostered": nan(fp["top01"][i])}
            for i in range(len(pool["name"]))]


def write_md(path, date, fmt, rows, field, bench, tests, roster_res, meta):
    pct, tab = br.pct, br.md_table
    cap = 1.0 / fmt.teams
    L = [f"# NBA Battle Royale read: {date}", "",
         f"Format: {fmt.teams}-person rooms (assumed; the tournament's details page has the real size), 7 picks: 2 G, 2 F/C, 2 Util, 1 Bench. "
         "The best legal six score. No swaps: a player who sits scores zero.",
         f"Projections: {meta['proj_line']}",
         f"Sit-out chances: {meta['sit_line']}",
         f"Draft order of the field: {meta['adp_line']}",
         f"Field: {field['n_rosters']:,} rosters in {field['n_rosters'] // fmt.teams:,} rooms, {meta['sims']:,} sims. Average roster {field['avg_total']:.1f} pts; "
         f"top 1% needs {field['avg_line1']:.1f}, top 0.1% needs {field['avg_line01']:.1f} on average. The best possible six average {meta['best_avg']:.1f}.", ""]
    if meta.get("warning"):
        L += [f"**{meta['warning']}**", ""]
    if roster_res:
        L += ["## Your roster", "", ", ".join(roster_res["names"]), "",
              f"Average {roster_res['avg']:.1f}, best case (p90) {roster_res['p90']:.1f}. Top 1%: {pct(roster_res['top1'], 2)} (field 1.00%). "
              f"Top 0.1%: {pct(roster_res['top01'], 2)} (field 0.10%).", ""]
    L += ["## Optimal-roster table (top 40)", "",
          "Optimal = share of sims the player is one of the best possible six. Drafted = share of field rosters with him "
          f"(at most {pct(cap)}). Top 1% when rostered = how often a field roster holding him finished in the top 1% (field average 1.0%).", "",
          tab(["Player", "Pos", "Team", "Status", "Proj", "Best case", "DK rank", "Drafted", "Optimal", "Top 1% when rostered"],
              [[r["player"], r["pos"], r["team"], r["status"] or "", f"{r['proj']:.1f}", f"{r['p90']:.1f}", r["dk_rank"] or "", pct(r["drafted"]),
                pct(r["optimal"]), pct(r["top1_when_rostered"], 2)] for r in sorted(rows, key=lambda r: -r["optimal"])[:40]])]
    late = sorted([r for r in rows if r["drafted"] < 0.5 * cap and r["optimal"] >= 0.01], key=lambda r: -r["optimal"])[:15]
    if late:
        L += ["", "## Late picks that still make the best six", "", f"On fewer than {pct(0.5 * cap)} of field rosters, in the best six in at least 1% of sims.", "",
              tab(["Player", "Pos", "Team", "Status", "Proj", "Best case", "DK rank", "Drafted", "Optimal"],
                  [[r["player"], r["pos"], r["team"], r["status"] or "", f"{r['proj']:.1f}", f"{r['p90']:.1f}", r["dk_rank"] or "", pct(r["drafted"]), pct(r["optimal"])] for r in late])]
    risky = sorted([r for r in rows if r["sit_chance"] > 0.2], key=lambda r: -r["proj_if_plays"])[:15]
    if risky:
        L += ["", "## Questionable players", "", "Proj if he plays, and after the sit-out chance. Check the news before drafting any of them: this is the biggest swing on the board.", "",
              tab(["Player", "Pos", "Team", "Status", "Sits", "Proj if he plays", "Proj", "DK rank", "Drafted", "Optimal", "Top 1% when rostered"],
                  [[r["player"], r["pos"], r["team"], r["status"], pct(r["sit_chance"], 0), f"{r['proj_if_plays']:.1f}", f"{r['proj']:.1f}", r["dk_rank"] or "",
                    pct(r["drafted"]), pct(r["optimal"]), pct(r["top1_when_rostered"], 2)] for r in risky])]
    L += ["", "## The bench", "",
          f"For a field roster the bench rule is worth {bench['gain']:.1f} points on average over always sitting its lowest-projected player, "
          f"and someone other than that player ends up on the bench in {pct(bench['swapped'], 0)} of sims.", ""]
    if tests:
        L += ["## Board tests", "",
              "One seat drafts as described; the other seats follow DraftKings' default rank with noise. Averaged over every seat. Field average is 1.00% / 0.100%. "
              "Rows that use our numbers assume our projections are right wherever they disagree with the default rank, so they overstate the real gap. "
              "The three 'last pick' rows share one board and differ only in the seventh pick: that comparison is fair.", "",
              tab(["Drafter", "Avg points", "Top 1%", "Top 0.1%"], [[t["test"], f"{t['avg']:.1f}", pct(t["top1"], 2), pct(t["top01"], 3)] for t in tests]), ""]
    L += ["## Draft seat", "",
          tab(["Seat", "Wins the room", "Top 1%", "Top 0.1%"], [[s["seat"], pct(s["room_win"]), pct(s["top1"], 2), pct(s["top01"], 3)] for s in field["seats"]]),
          "", "## Limits", "",
          "- Every rate is measured inside our own sims. It says what is best if the sims are right, not how right they are. Nothing here has been checked against real NBA results yet.",
          "- Room size and payouts are not in DraftKings' rules; the room size is an assumption until a tournament's details page is read.",
          "- The field is modelled as DraftKings' default rank plus noise. No real draft data exists yet.",
          "- Sit-out chances are fixed by injury tag, not read from the news, and a teammate's sit-out does not lift anyone else's projection.",
          "- Players are simulated independently (no same-game or teammate link).", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def write_csv(path, rows):
    cols = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in sorted(rows, key=lambda r: r["adp"]):
            w.writerow(["" if r[c] is None else (round(r[c], 4) if isinstance(r[c], float) else r[c]) for c in cols])


# ------------------------------------------------------------------ run
def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="NBA Battle Royale (DraftKings): optimal-roster table, field simulator, bench and board tests.")
    ap.add_argument("--date", help="slate date (ET), default today")
    ap.add_argument("--out-dir", help="default data/sports/nba/<date>/battle_royale/")
    ap.add_argument("--dk", help="Classic salary CSV instead of fetching")
    ap.add_argument("--snake", help="Snake pool CSV instead of fetching (positions G / F/C and DraftKings' default rank)")
    ap.add_argument("--group", type=int, help="Classic DraftGroupId instead of the main slate")
    ap.add_argument("--proj", help="ready projections CSV (props_nba.py format) instead of building one")
    ap.add_argument("--props-json", help="offline props outcomes JSON (skips the live APIs)")
    ap.add_argument("--no-odds-api", action="store_true")
    ap.add_argument("--no-kalshi", action="store_true")
    ap.add_argument("--max-games", type=int, default=0)
    ap.add_argument("--props-sims", type=int, default=20000)
    ap.add_argument("--fallback", choices=["fppg", "none"], default="fppg", help="players without a points prop: DraftKings season average, or leave them out")
    ap.add_argument("--fppg-scale", type=float, default=1.0)
    ap.add_argument("--pod", type=int, default=6, help="drafters per room (not in the rules; see the tournament's details page)")
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--rooms", type=int, default=2000)
    ap.add_argument("--adp-noise", type=float, default=1.0)
    ap.add_argument("--adp-file", help="CSV with a player-name column and an ADP column, once real draft data exists")
    ap.add_argument("--sit", default="", help='sit-out chance by injury tag, e.g. "Q=0.5,D=0.9,OK=0.03"')
    ap.add_argument("--sit-player", action="append", default=[], help='"Name=0.6" (repeatable); 1 removes the player')
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--roster", help="comma-separated names (7): report that roster's odds")
    ap.add_argument("--hero", action="store_true", help="run the board tests")
    ap.add_argument("--hero-rooms", type=int, default=400)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--json", help="also write everything as JSON")
    return ap.parse_args(argv)


def run(a, classic_csv, snake_csv, proj_csv, proj_info):
    from build_lineups_sport import read_live
    from sports.sim import sim_matrix
    classic_rows = read_csv(classic_csv)
    snake_rows = read_csv(snake_csv) if snake_csv else None
    src = {norm_name(r["name"]): r.get("source") or "" for r in read_csv(proj_csv)}
    slate = read_live("NBA", str(classic_csv), str(proj_csv))
    for p in slate["players"]:
        p["src"] = src.get(norm_name(p["name"]), "")
    ps, D = sim_matrix(slate, a.sims, seed=a.seed)
    rng = np.random.default_rng(a.seed)
    sit = parse_sit(a.sit)
    sit_players = {norm_name(x.rsplit("=", 1)[0]): float(x.rsplit("=", 1)[1]) for x in a.sit_player if "=" in x}
    pool = make_pool(ps, D, classic_rows, snake_rows, sit, sit_players, a.exclude, rng)
    fmt = br.Format(a.pod, SLOTS, "dk")
    need = fmt.teams * fmt.rounds
    if len(pool["name"]) < need + 8:
        raise SystemExit(f"only {len(pool['name'])} projected players: too few for {fmt.teams}-person rooms ({need} picks)")
    log(f"{len(pool['name'])} players ({int((pool['pos'] == 'G').sum())} G, {int((pool['pos'] == 'FC').sum())} F/C), {pool['X'].shape[1]} sims, {fmt.describe()}")
    opt, best = br.optimal_rosters(pool, fmt)
    opt_tab = br.optimal_table(pool, opt)
    default = rank_board(pool["rank"], tie=-pool["salary"], descending=False)
    if a.adp_file:
        adp, matched = br.read_adp_file(a.adp_file, pool, default)
        adp_line = f"ADP from {Path(a.adp_file).name} ({matched} players matched), plus noise."
    else:
        adp = default
        adp_line = ("DraftKings' default draft rank (the Snake pool's order), plus noise." if snake_rows
                    else "Classic salary order (no Snake pool was available), plus noise.")
    rosters = br.draft_rooms(pool, adp, fmt, a.rooms, rng, a.adp_noise, 0.0, te_flex=0.0)
    field = br.field_report(pool, rosters, fmt)
    bench = br.bench_value(pool, fmt, rosters, seed=a.seed or 0)
    tests = board_tests(pool, adp, fmt, field, np.array([o["opt"] for o in opt_tab]), rng, a.hero_rooms, a.adp_noise) if a.hero else None
    roster_res = None
    if a.roster:
        ids = br.find_roster([n.strip() for n in a.roster.split(",") if n.strip()], pool, fmt)
        sc = br.roster_scores(np.array([ids]), pool, fmt)
        t1, t01 = br.rates(sc, *field["lines"])
        roster_res = {"names": [pool["name"][i] for i in ids], "avg": float(sc.mean()), "p90": float(np.percentile(sc, 90)),
                      "top1": float(t1[0]), "top01": float(t01[0])}
    n_props = sum(1 for s in pool["src"] if s.startswith("props"))
    n_fb = sum(1 for s in pool["src"] if s == "fallback")
    srcs = "; ".join(proj_info.get("sources") or []) or "no prop source answered"
    meta = {"sims": int(pool["X"].shape[1]), "best_avg": float(best.mean()), "adp_line": adp_line,
            "proj_line": f"{n_props} players from props, {n_fb} from the DraftKings season average ({srcs}).",
            "sit_line": ", ".join(f"{k or 'no tag'} {int(round(100 * v))}%" for k, v in sit.items() if k not in ("O", "GTD")) + ".",
            "props": n_props, "fallback": n_fb}
    if n_props < 0.5 * min(len(pool["name"]), need):
        meta["warning"] = ("Preliminary: most projections here are season averages, not props. Props are posted on game day; "
                           "run this again then before drafting.")
    return fmt, pool, player_rows(pool, adp, opt_tab, field), field, bench, tests, roster_res, meta


def main(argv=None):
    a = parse_args(argv)
    date = a.date or dt.datetime.now(ET).date().isoformat()
    out = Path(a.out_dir) if a.out_dir else ROOT / "data" / "sports" / "nba" / date / "battle_royale"
    out.mkdir(parents=True, exist_ok=True)
    if a.dk:
        classic_csv, snake_csv = Path(a.dk), (Path(a.snake) if a.snake else None)
    else:
        classic_csv, snake_csv = fetch_pools(date, out, a.group)
        if a.snake:
            snake_csv = Path(a.snake)
    info = {"sources": []}
    if a.proj:
        proj_csv = Path(a.proj)
        info["sources"] = [f"file {proj_csv.name}"]
    else:
        from sports.props_nba import run as props_run
        proj_csv = out / "projections.csv"
        fb = fppg_fallback(read_csv(classic_csv), out / "fallback_fppg.csv", a.fppg_scale) if a.fallback == "fppg" else None
        info = props_run(str(classic_csv), str(proj_csv), date=date, props_json=a.props_json, use_odds_api=not a.no_odds_api,
                         use_kalshi=not a.no_kalshi, max_games=a.max_games, sims=a.props_sims, seed=a.seed or 0,
                         fallback_proj=str(fb) if fb else None, log=lambda *x: log("  ", *x))
        if not info.get("players"):
            raise SystemExit("no projections: no props for this slate and no fallback")
    fmt, pool, rows, field, bench, tests, roster_res, meta = run(a, classic_csv, snake_csv, proj_csv, info)
    stem = f"battle_royale_NBA_{date}_pod{fmt.teams}"
    write_csv(out / f"{stem}_players.csv", rows)
    write_md(out / f"{stem}.md", date, fmt, rows, field, bench, tests, roster_res, meta)
    if a.json:
        json.dump({"date": date, "pod": fmt.teams, "meta": meta, "players": rows, "bench": bench, "tests": tests, "roster": roster_res,
                   "field": {k: v for k, v in field.items() if k not in ("lines", "players", "sorted", "keys")}}, open(a.json, "w"), indent=1)
    print(f"NBA {date} · {fmt.teams}-person rooms · {meta['props']} props / {meta['fallback']} season-average projections")
    for r in sorted(rows, key=lambda r: -r["optimal"])[:12]:
        print(f"  {r['pos']:3} {r['team']:4} {r['player']:<26} {r['status'] or '-':3} proj {r['proj']:5.1f}  rank {str(r['dk_rank'] or ''):>3}  drafted {br.pct(r['drafted']):>6}  optimal {br.pct(r['optimal']):>6}")
    print(f"wrote {out / (stem + '.md')} and {out / (stem + '_players.csv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

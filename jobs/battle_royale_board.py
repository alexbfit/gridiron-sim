"""
Data for the live Battle Royale draft board (jobs/battle_royale_board.html, published privately, never on the
public site): one JSON file with the players, their sims, DraftKings' default rank, and for each room size
the lines a roster has to clear and a fingerprint of every roster in a simulated field (to spot a seven that
somebody else is likely to draft too).

The board runs the pick engine (jobs/battle_royale_engine.py) in the browser on these numbers.

The same file feeds the owner-only page on the site (web/draft.html reads web/data/draft_board.json). Nothing
rebuilds it on a schedule yet: run the first line below and commit the file (the refresh workflows could do it
right after jobs/matchups.py).

Read-only. Usage:
  python jobs/battle_royale_board.py --latest --out web/data/draft_board.json          # the site (fetches DraftKings' Snake pool)
  python jobs/battle_royale_board.py --slate-key DK-2026-13-main --snake DKSnake_DK-2026-13-main.csv --out-dir board
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

import battle_royale as br
import battle_royale_engine as eng
import build_lineups as bl

PODS = (4, 6, 8, 10, 12)
STEP = 0.25                      # sims are stored in quarter points, one byte each


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")


def fnv(rows):
    """32-bit FNV-1a of each row of player indices, two bytes each, low byte first (the board computes the same in
    the browser)."""
    rows = np.ascontiguousarray(np.asarray(rows, dtype="<u2")).view(np.uint8).reshape(len(rows), -1)
    h = np.full(rows.shape[0], 2166136261, dtype=np.uint64)
    for j in range(rows.shape[1]):
        h = ((h ^ rows[:, j].astype(np.uint64)) * np.uint64(16777619)) & np.uint64(0xFFFFFFFF)
    return h.astype(np.uint32)


def read_snake(path):
    """Every player in a DraftKings Snake pool CSV: name, position, team, opponent, default rank, status."""
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            pos = (r.get("Position") or "").strip()
            try:
                rank = float(r.get("Salary") or "")
            except ValueError:
                continue
            if pos not in POS:
                continue
            team = (r.get("TeamAbbrev") or "").strip()
            a, _, b = ((r.get("Game Info") or "").split() or [""])[0].partition("@")
            out.append({"name": (r.get("Name") or "").strip(), "pos": pos, "team": team, "opp": b if team == a else a if team == b else "",
                        "rank": rank, "status": (r.get("Status") or "").strip()})
    return out


def board_players(pool, adp, snake=None):
    """Who the board lists, in default-rank order: (pool index or -1, name, pos, team, opp, status), and each one's
    rank on the board (1 = first). With DraftKings' Snake pool, that is EVERY player DraftKings lets you draft: a
    player our numbers drop (listed out, no sims) still shows, marked, so his pick can be tracked. Without it, the
    players we have numbers for."""
    if not snake:
        order = np.argsort(adp, kind="stable")
        keep = [int(i) for i in order if pool["proj"][i] > 0.5 or adp[i] <= 100]
        return ([(i, str(pool["name"][i]), str(pool["pos"][i]), str(pool["team"][i]), str(pool["opp"][i]), str(pool["status"][i] or ""))
                 for i in keep], np.arange(1, len(keep) + 1, dtype=np.float64))
    by_name = {}
    for i, n in enumerate(pool["name"]):
        by_name.setdefault((br.norm_name(n), str(pool["pos"][i])), i)
    rows = sorted(snake, key=lambda r: r["rank"])
    out, seen = [], set()
    for r in rows:
        i = by_name.get((br.norm_name(r["name"]), r["pos"]), -1)
        if i in seen:
            i = -1
        seen.add(i)
        # our resolved tag where we have numbers (DraftKings' raw one can be a stale IR over an official Q, PR 45)
        st = r["status"] if i < 0 else str(pool["status"][i] or "")
        out.append((i, r["name"], r["pos"], r["team"], r["opp"], st))
    return out, np.arange(1, len(out) + 1, dtype=np.float64)


POS = ("QB", "RB", "WR", "TE")
SNAKE_DIR = Path(__file__).resolve().parents[1] / "data" / "battle_royale" / "snake"
CONTEST_FILE = SNAKE_DIR.parent / "contest_id.txt"


def line_key(share, contest):
    """Which stored line the browser engine aims at: the one closest to the variant's target."""
    if share is None or share * contest["entries"] <= 3 * br.PODIUM:
        return "line3"
    return "line01" if share < 0.005 else "line1"


def _plan_on():
    return bool((eng.load_settings().get("plan") or {}).get("on"))


def build(slate, pool, adp, contest, field_size=12000, seed=7, pods=PODS, snake=None, log=lambda *a: None):
    P = len(pool["name"])
    lean = eng.shrink_pool(pool, adp, eng.BOARD["lean"])              # the engine's sims lean toward the market
    ranks = {T: br.vorp_board(lean, br.Format(T, br.FORMATS["dk"]["slots"], "dk"), "p90") for T in pods}
    listed, shown_rank = board_players(pool, adp, snake)
    ids = np.array([e[0] for e in listed])
    local = np.full(P, -1)
    local[ids[ids >= 0]] = np.flatnonzero(ids >= 0)
    S = np.asarray(lean["X"]).shape[1]
    zero = b64(np.zeros(S, dtype=np.uint8))
    players = []
    for j, (i, name, pos, team, opp, status) in enumerate(listed):
        rec = {"n": name, "p": pos, "t": team, "o": opp, "adp": float(shown_rank[j]), "s": status}
        if i >= 0:
            x = np.clip(np.round(np.asarray(lean["X"][i], dtype=np.float32) / STEP), 0, 255).astype(np.uint8)
            rec.update(proj=round(float(pool["proj"][i]), 1), p90=round(float(pool["p90"][i]), 1), x=b64(x))
            if "play" in pool and pool["play"][i] < 1.0:                # questionable: his play chance and his number if he plays
                rec.update(pl=round(float(pool["play"][i]), 2), pi=round(float(pool["proj_play"][i]), 1))
        else:                                                          # draftable, but our numbers have nothing for him
            rec.update(proj=0.0, p90=0.0, x=zero, nos=1)
        players.append(rec)
    missing = [e[1] for e in listed if e[0] < 0]
    if snake:
        log(f"  board lists all {len(listed)} DraftKings players; {len(missing)} without our numbers"
            + (f": {', '.join(missing[:12])}{' ...' if len(missing) > 12 else ''}" if missing else ""))
    # The field does not draft a player who is out: real drafters see DraftKings' tag. Without this the simulated
    # rooms spent picks on zeroed players, which lowered the lines and moved everyone else down the board.
    fadp = np.asarray(adp, dtype=np.float64).copy()
    gone = np.flatnonzero(np.asarray(pool.get("play", np.ones(P))) <= 0)
    fadp[gone] = fadp.max() + 1000.0 + np.arange(len(gone))
    if len(gone):
        log(f"  field skips {len(gone)} players who are out: {', '.join(str(pool['name'][i]) for i in gone[:8])}{' ...' if len(gone) > 8 else ''}")
    rooms_out = []
    for T in pods:
        fmt = br.Format(T, br.FORMATS["dk"]["slots"], "dk")
        plan = eng.plan_boards(pool, adp, fmt) if _plan_on() and T in eng.PLAN["pods"] else None
        try:
            ro = br.draft_rooms(pool, fadp if plan is None else plan[2], fmt, int(np.ceil(field_size / T)), np.random.default_rng(seed + T),
                                noise=eng.FIELD["noise"] if plan is None else eng.PLAN["room_noise"],
                                stack_pull=eng.FIELD["stack_pull"] if plan is None else eng.PLAN["room_pull"])
        except SystemExit as e:                                        # a small slate can be too thin for the biggest rooms: keep the rest
            log(f"  {T}-person rooms left out: {e}")
            continue
        field = br.field_report(pool, ro, fmt, contest)
        flat = np.sort(local[ro.reshape(-1, fmt.rounds)], axis=1)
        flat = flat[(flat >= 0).all(1)].astype(np.uint16)
        line = lambda places: b64(np.round(eng.lines(field["sorted"], contest["entries"], places) * 10).astype(np.uint16))
        rooms_out.append({"teams": T, "field": int(ro.shape[0] * T), "rank": [round(float(ranks[T][i]), 1) if i >= 0 else 999.0 for i in ids],
                          "line3": line(br.PODIUM), "line01": line(contest["entries"] / 1000.0), "line1": line(contest["entries"] / 100.0),
                          "sevens": b64(np.sort(fnv(flat))), "field_dup": round(field["dup"]["share"], 4)})
        if plan is not None:                                           # players without our numbers go last on every order
            on_board = lambda b: [round(float(b[i]), 1) if i >= 0 else 9999.0 for i in ids]
            rooms_out[-1]["plan"] = {"first": on_board(plan[0]), "last": on_board(plan[1]), "room": on_board(plan[2]),
                                     "noise": eng.PLAN["room_noise"], "pull": eng.PLAN["pull"], "bring": eng.PLAN["bring"],
                                     "te_flex": eng.PLAN["te_flex"], "cap": [eng.PLAN["cap"].get(p, 99) for p in eng.POS]}
        log(f"  {T}-person rooms: {ro.shape[0] * T:,} field rosters, {100 * field['dup']['share']:.1f}% duplicated")
    if not rooms_out:
        raise SystemExit("the slate is too thin for every room size")
    meta = {"slate": slate["slate_key"], "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "sims": int(S),
            "step": STEP, "contest": contest["name"], "entries": contest["entries"], "podium": br.PODIUM, "slots": fmt.slots,
            "engine": {"h": 5.0, "pull": 4.0, "noise": eng.FIELD["noise"], "adp_sd": eng.ADP_SD, "te_flex": br.TE_FLEX_PENALTY, "tie": 0.97,
                       "plans": 3, "line": line_key(eng.BOARD["share"], contest), "reach_rounds": eng.BOARD["reach_rounds"],
                       "lean": eng.BOARD["lean"], "variant": eng.BOARD.get("variant")},
            "pod": int(eng.FIELD.get("pod") or 6)}
    return {"meta": meta, "rooms": rooms_out, "players": players}


def write(data, out_dir, path=None):
    """data.json (or `path`): one array, a record per line (meta, then rooms, then players)."""
    out = Path(out_dir)
    target = Path(path) if path else out / "data.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    recs = [{"kind": "meta", **data["meta"]}] + [{"kind": "room", **r} for r in data["rooms"]] + [{"kind": "player", **p} for p in data["players"]]
    target.write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in recs) + "\n]\n", encoding="utf-8")
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description="Data file for the live Battle Royale draft board.")
    ap.add_argument("--slate-key")
    ap.add_argument("--latest", action="store_true", help="the latest imported slate")
    ap.add_argument("--out", help="write the data file here (e.g. web/data/draft_board.json) instead of <out-dir>/data.json")
    ap.add_argument("--snake", help="DraftKings Snake pool CSV (its Salary column is the default draft rank). Without it the pool is "
                                    "fetched from the public lobby, and salary order is used if that fails")
    ap.add_argument("--contest", choices=sorted(br.CONTESTS), default="opening-drive")
    ap.add_argument("--setup", default="auto")
    ap.add_argument("--out-dir", default="board")
    ap.add_argument("--no-keep", action="store_true", help="do not save the Snake pool to data/battle_royale/snake/")
    ap.add_argument("--contest-id", help="a Battle Royale contest id: its own draft group's pool and ranks are used "
                                         "(default: the first id in data/battle_royale/contest_id.txt; else the Snake pool)")
    args = ap.parse_args(argv)
    if not args.slate_key and not args.latest:
        raise SystemExit("give --slate-key or --latest")
    log = lambda *a: print(*a, file=sys.stderr, flush=True)
    fmt = br.Format(6, br.FORMATS["dk"]["slots"], "dk")
    slate, rows, ext, _own, matrix = bl.load_board(bl.get_client(), args.slate_key)
    if not matrix:
        raise SystemExit(f"{slate['slate_key']}: no sims stored")
    work = Path(tempfile.mkdtemp(prefix="draft_board_")) if args.out else Path(args.out_dir)
    work.mkdir(parents=True, exist_ok=True)
    raw = {r["site_player_id"]: r["mean"] for r in rows}
    info = br.apply_setup(slate, rows, ext, matrix, args.setup, str(work), log)
    pool = br.make_pool(rows, matrix, fmt, raw)
    adp, rank_from, listed = br.salary_order(pool), "salary order", None
    snake = args.snake
    cid = args.contest_id or next((l.strip() for l in (CONTEST_FILE.read_text().splitlines() if CONTEST_FILE.exists() else [])
                                   if l.strip().isdigit()), None)
    if not snake and cid:                                                # the Battle Royale contest's own pool and ranks
        try:
            snake = br.fetch_contest_csv(cid, work / f"DKSnake_{slate['slate_key']}.csv", log)
        except Exception as e:
            log(f"contest {cid} pool not fetched ({type(e).__name__}: {e})")
    if not snake:
        try:
            snake = br.fetch_snake_csv("NFL", pool["name"], work / f"DKSnake_{slate['slate_key']}.csv", log)
        except Exception as e:                                           # the lobby is a courtesy: salary order is the same list
            log(f"Snake pool not fetched ({type(e).__name__}: {e}); using salary order")
        if snake and args.out and not args.no_keep:                      # kept for the weekly update (field fit, lab)
            SNAKE_DIR.mkdir(parents=True, exist_ok=True)
            Path(SNAKE_DIR / f"DKSnake_{slate['slate_key']}.csv").write_bytes(Path(snake).read_bytes())
        if not snake and (SNAKE_DIR / f"DKSnake_{slate['slate_key']}.csv").exists():
            snake = str(SNAKE_DIR / f"DKSnake_{slate['slate_key']}.csv")  # after lock the lobby drops the pool: use the kept copy
            log("using the kept Snake pool")
    if snake:                                                            # DraftKings' injury tags as of now
        br.apply_injuries(pool, br.snake_status(snake))
        adp, matched = br.read_dk_rank(snake, pool, adp)
        listed = read_snake(snake)
        rank_from = f"DraftKings Snake pool ({len(listed)} players, {matched} with our numbers)"
    data = build(slate, pool, adp, br.make_contest(args.contest), snake=listed, log=log)
    data["meta"]["setup"], data["meta"]["rank_from"] = info["setup"], rank_from
    path = write(data, work, args.out)
    print(f"wrote {path} ({path.stat().st_size / 1e6:.2f} MB, {len(data['players'])} players, {data['meta']['sims']:,} sims)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

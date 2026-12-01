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
    """32-bit FNV-1a of each row of bytes (the board computes the same in the browser)."""
    h = np.full(rows.shape[0], 2166136261, dtype=np.uint64)
    for j in range(rows.shape[1]):
        h = ((h ^ rows[:, j].astype(np.uint64)) * np.uint64(16777619)) & np.uint64(0xFFFFFFFF)
    return h.astype(np.uint32)


def build(slate, pool, adp, contest, field_size=12000, seed=7, pods=PODS, log=lambda *a: None):
    P = len(pool["name"])
    lean = eng.shrink_pool(pool, adp, eng.BOARD["lean"])              # the engine's sims lean toward the market
    adp_rank = np.argsort(np.argsort(adp, kind="stable"))
    keep = adp_rank < 150
    ranks = {}
    for T in pods:
        fmt = br.Format(T, br.FORMATS["dk"]["slots"], "dk")
        ranks[T] = br.vorp_board(lean, fmt, "p90")
        keep |= np.argsort(np.argsort(ranks[T], kind="stable")) < 110
    keep &= (pool["proj"] > 0.5) | (adp_rank < 100)
    ids = np.flatnonzero(keep)
    ids = ids[np.argsort(adp[ids], kind="stable")][:255]
    local = np.full(P, -1)
    local[ids] = np.arange(len(ids))
    X = np.asarray(lean["X"], dtype=np.float32)[ids]
    players = [{"n": str(pool["name"][i]), "p": str(pool["pos"][i]), "t": str(pool["team"][i]), "o": str(pool["opp"][i]),
                "adp": round(float(adp[i]), 1), "proj": round(float(pool["proj"][i]), 1), "p90": round(float(pool["p90"][i]), 1),
                "x": b64(np.clip(np.round(X[j] / STEP), 0, 255).astype(np.uint8))} for j, i in enumerate(ids)]
    rooms_out = []
    for T in pods:
        fmt = br.Format(T, br.FORMATS["dk"]["slots"], "dk")
        ro = br.draft_rooms(pool, adp, fmt, int(np.ceil(field_size / T)), np.random.default_rng(seed + T))
        field = br.field_report(pool, ro, fmt, contest)
        flat = np.sort(local[ro.reshape(-1, fmt.rounds)], axis=1)
        flat = flat[(flat >= 0).all(1)].astype(np.uint8)
        line = lambda places: b64(np.round(eng.lines(field["sorted"], contest["entries"], places) * 10).astype(np.uint16))
        rooms_out.append({"teams": T, "field": int(ro.shape[0] * T), "rank": [round(float(ranks[T][i]), 1) for i in ids],
                          "line3": line(br.PODIUM), "line01": line(contest["entries"] / 1000.0), "line1": line(contest["entries"] / 100.0),
                          "sevens": b64(np.sort(fnv(flat))), "field_dup": round(field["dup"]["share"], 4)})
        log(f"  {T}-person rooms: {ro.shape[0] * T:,} field rosters, {100 * field['dup']['share']:.1f}% duplicated")
    meta = {"slate": slate["slate_key"], "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "sims": int(X.shape[1]),
            "step": STEP, "contest": contest["name"], "entries": contest["entries"], "podium": br.PODIUM, "slots": fmt.slots,
            "engine": {"h": 5.0, "pull": 4.0, "noise": 1.0, "adp_sd": eng.ADP_SD, "te_flex": br.TE_FLEX_PENALTY, "tie": 0.97, "plans": 3,
                       "line": "line1", "reach_rounds": eng.BOARD["reach_rounds"], "lean": eng.BOARD["lean"]}}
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
    adp, rank_from = br.salary_order(pool), "salary order"
    snake = args.snake
    if not snake:
        try:
            snake = br.fetch_snake_csv("NFL", pool["name"], work / f"DKSnake_{slate['slate_key']}.csv", log)
        except Exception as e:                                           # the lobby is a courtesy: salary order is the same list
            log(f"Snake pool not fetched ({type(e).__name__}: {e}); using salary order")
    if snake:
        adp, matched = br.read_dk_rank(snake, pool, adp)
        rank_from = f"DraftKings Snake pool ({matched} players matched)"
    data = build(slate, pool, adp, br.make_contest(args.contest), log=log)
    data["meta"]["setup"], data["meta"]["rank_from"] = info["setup"], rank_from
    path = write(data, work, args.out)
    print(f"wrote {path} ({path.stat().st_size / 1e6:.2f} MB, {len(data['players'])} players, {data['meta']['sims']:,} sims)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

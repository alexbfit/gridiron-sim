"""
Battle Royale boards against ACTUAL results (DraftKings scoring), week by week.

For every finished slate that still has its sim matrix and graded results: draft a field from the stand-in
ADP (DraftKings salaries by default), let one seat draft from each test board, and score everyone on what
really happened. Reports each board's points per roster over the field, its average finish percentile, and how
many weeks it was ahead. One roster per seat per week is close to all the information there is (the same
board drafts nearly the same roster every time), so read the +/- as the real uncertainty and ignore top-1%
counts until there are many more weeks.

Read-only. Pre-lock inputs only: the sim matrix and the props freeze at first kickoff.

Usage:
  python jobs/battle_royale_check.py --season 2026 --weeks 4-11
  python jobs/battle_royale_check.py --season 2026 --weeks 4-11 --adp-source proj --json check.json
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

import battle_royale as br
import build_lineups as bl
from common import fetch_all

BOARDS = ("ADP exactly", "ADP, never stacks", "ADP, stacks hard", "Our projection", "Best case (p90)", "Optimal rate")


def check_slate(client, key, fmt, adp_source, rooms, hero_rooms, seed, out_dir):
    slate, rows, ext, _own, matrix = bl.load_board(client, key)
    if not matrix:
        return None
    res = {r["site_player_id"]: r for r in fetch_all(client.table("slate_results").select("site_player_id,actual")
                                                     .eq("slate_id", slate["slate_id"]), order="site_player_id")}
    if not res:
        return None
    raw = {r["site_player_id"]: r["mean"] for r in rows}
    info = br.apply_setup(slate, rows, ext, matrix, "auto", out_dir)
    pool = br.make_pool(rows, matrix, fmt, raw)
    act = np.array([float((res.get(i) or {}).get("actual") or 0.0) for i in pool["id"]])
    pool["salary_pts"] = br.salary_points(pool) if adp_source == "salary" else pool["proj"]
    adp = br.vorp_board(pool, fmt, "salary_pts")
    opt, _ = br.optimal_rosters(pool, fmt)
    rate = opt.mean(1)
    opt_board = np.empty(len(rate))
    opt_board[np.lexsort((adp, -rate))] = np.arange(1, len(rate) + 1)
    rng = np.random.default_rng(seed)
    actual = dict(pool)
    actual["X"] = act[:, None].astype(np.float32)                    # one "sim": what really happened
    score = lambda ro: br.roster_scores(ro, actual, fmt)[:, 0]       # the format's own rule, bench included
    field = np.sort(score(br.draft_rooms(pool, adp, fmt, rooms, rng)))
    pen = br.TE_FLEX_PENALTY
    tests = {"ADP exactly": (adp, 3.0, pen), "ADP, never stacks": (adp, 0.0, pen), "ADP, stacks hard": (adp, 13.0, pen),
             "Our projection": (br.vorp_board(pool, fmt, "proj"), 3.0, pen), "Best case (p90)": (br.vorp_board(pool, fmt, "p90"), 3.0, pen),
             "Optimal rate": (opt_board, 3.0, 0.0)}
    row = {"slate": slate["slate_key"], "setup": info["setup"], "field_avg": float(field.mean())}
    for name, (board, pull, tef) in tests.items():
        tot = np.concatenate([score(br.draft_rooms(pool, adp, fmt, hero_rooms, rng, hero={"seat": s, "board": board, "stack_pull": pull, "te_flex": tef})[:, s, :])
                              for s in range(fmt.teams)])
        row[name] = {"pts_vs_field": float(tot.mean() - field.mean()), "pct": float(np.searchsorted(field, tot).mean() / len(field))}
    return row


def summarize(rows):
    out = []
    for name in BOARDS:
        d = np.array([r[name]["pts_vs_field"] for r in rows])
        se = float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else float("nan")
        out.append({"board": name, "pts_vs_field": float(d.mean()), "se": se, "pct": float(np.mean([r[name]["pct"] for r in rows])),
                    "weeks_ahead": int((d > 0).sum()), "weeks": len(d)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Battle Royale boards scored on actual results.")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--weeks", required=True, help="e.g. 4-11 or 8")
    ap.add_argument("--format", choices=sorted(br.FORMATS), default="dk", help="dk (default): results are DraftKings points")
    ap.add_argument("--adp-source", choices=["salary", "proj"], default="salary")
    ap.add_argument("--rooms", type=int, default=3000)
    ap.add_argument("--hero-rooms", type=int, default=400)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--out-dir", default="/tmp")
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    lo, _, hi = args.weeks.partition("-")
    f = br.FORMATS[args.format]
    fmt = br.Format(f["teams"], f["slots"], "dk")
    client = bl.get_client()
    rows = []
    for wk in range(int(lo), int(hi or lo) + 1):
        key = f"DK-{args.season}-{wk:02d}-main"
        try:
            row = check_slate(client, key, fmt, args.adp_source, args.rooms, args.hero_rooms, args.seed + wk, args.out_dir)
        except SystemExit as e:
            row = None
            print(f"{key}: skipped ({e})", file=sys.stderr)
        if row is None:
            print(f"{key}: no sims or no results, skipped", file=sys.stderr)
            continue
        rows.append(row)
        print(f"{key} ({row['setup']}): field {row['field_avg']:.1f} · " + " · ".join(f"{b} {row[b]['pts_vs_field']:+.1f}" for b in BOARDS))
    if not rows:
        raise SystemExit("no slate could be checked")
    summ = summarize(rows)
    print(f"\n{len(rows)} weeks, field drafts from {'DraftKings salaries' if args.adp_source == 'salary' else 'our projection'}:")
    for s in summ:
        print(f"  {s['board']:<18} {s['pts_vs_field']:+6.2f} ± {s['se']:.2f} pts per roster · average finish percentile {100 * s['pct']:.0f} · ahead {s['weeks_ahead']}/{s['weeks']} weeks")
    if args.json:
        json.dump({"weeks": rows, "summary": summ}, open(args.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

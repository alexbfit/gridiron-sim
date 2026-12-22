"""
Battle Royale strategy lab: every drafting strategy, from every seat, against simulated rooms, week by week.

Success is a first, second or third place in the contest. For each week with a stored sim matrix the lab
  1. drafts a field (DraftKings' default rank, which is its salary order, plus noise) and scores it in every sim
  2. lets one seat draft each strategy while the other seats draft like the field (same rooms and same field
     noise for every strategy, so strategies are compared on identical drafts)
  3. scores the strategy's rosters two ways:
       in the sims      top-three rate against the field's, top 0.1%, average prize, share of rosters duplicated
       on real results  the same rosters on what the players actually scored that week, ranked in the simulated
                        field's actual scores (weeks that have been graded)

The strategies are variations on one base ("our projection, never more than one round ahead of the default rank")
so that each row changes one thing: the board, when the quarterback or tight end is taken, how the draft
starts, stacking and bring-backs, and what the seventh (bench) pick is used for. --engine adds the pick engine
(jobs/battle_royale_engine.py), the same logic the live draft board runs.

Read-only. Pre-lock inputs only: sims and props freeze at first kickoff.

Usage:
  python jobs/battle_royale_lab.py --season 2026 --weeks 4-13 --contest opening-drive
  python jobs/battle_royale_lab.py --season 2026 --weeks 13 --pod 12 --engine --out-dir lab
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import battle_royale as br
import battle_royale_engine as eng
import build_lineups as bl
from common import fetch_all


def order(v):
    """Board (1 = first) from a value per player, highest first."""
    return np.argsort(np.argsort(-np.asarray(v, dtype=np.float64), kind="stable")) + 1.0


def strategies(pool, fmt, adp, opt_rate, pull=3.0):
    """(group, name, hero settings). One round = fmt.teams picks."""
    T = fmt.teams
    ours, ceil = br.vorp_board(pool, fmt, "proj"), br.vorp_board(pool, fmt, "p90")
    opt = np.empty(len(adp))
    opt[np.lexsort((adp, -opt_rate))] = np.arange(1, len(adp) + 1)
    is_qb = pool["pos"] == "QB"
    undrafted = adp > T * fmt.rounds                                   # players the field leaves on the board
    base = {"board": ours, "stack_pull": pull, "reach": T, "te_flex": br.TE_FLEX_PENALTY}
    B = lambda **kw: {**base, **kw}
    out = [
        ("Control", "Default rank, exactly", {"board": adp, "stack_pull": pull, "te_flex": br.TE_FLEX_PENALTY}),
        ("Room plan", "Room plan: half our value, half the room's order, two backs at most", eng.plan_hero(pool, adp, fmt)),
        ("Board", "Our projection, takes anyone any time", B(reach=None)),
        ("Board", "BASE: our projection, at most one round ahead of default rank", B()),
        ("Board", "Our projection, at most two rounds ahead", B(reach=2 * T)),
        ("Board", "Our projection, at most half a round ahead", B(reach=T // 2)),
        ("Board", "Best case (p90), at most one round ahead", B(board=ceil)),
        ("Board", "Optimal rate, at most one round ahead", B(board=opt, te_flex=0.0)),
        ("Quarterback", "QB in round 1 or 2", B(force_by={"QB": 1})),
        ("Quarterback", "QB in round 3 or 4", B(not_before={"QB": 2}, force_by={"QB": 3})),
        ("Quarterback", "QB in round 5 or later", B(not_before={"QB": 4})),
        ("Tight end", "TE in round 1 or 2", B(force_by={"TE": 1})),
        ("Tight end", "TE in round 5 or later", B(not_before={"TE": 4})),
        ("Start", "RB first", B(force_by={"RB": 0})),
        ("Start", "WR with both of the first two picks", B(force_by={"WR": 0})),
        ("Stacking", "Never stacks", B(stack_pull=0.0)),
        ("Stacking", "Stacks (teammates up 6 picks)", B(stack_pull=6.0)),
        ("Stacking", "Stacks hard (teammates up 15 picks)", B(stack_pull=15.0)),
        ("Stacking", "Stacks + bring-back (both up 6 picks)", B(stack_pull=6.0, bring_pull=6.0)),
        ("Stacking", "Bring-back only (up 6 picks)", B(bring_pull=6.0)),
        ("Seventh pick", "Best projection left", B(hold_bench=True, last_board=order(pool["proj"]))),
        ("Seventh pick", "Highest ceiling left", B(hold_bench=True, last_board=order(pool["p90"]))),
        ("Seventh pick", "A second quarterback", B(hold_bench=True, last_board=order(pool["proj"] + 1000.0 * is_qb))),
        ("Seventh pick", "A teammate of his quarterback", B(hold_bench=True, last_board=order(pool["proj"] * ~is_qb), last_pull=1000.0)),
        ("Seventh pick", "Someone the field never drafts", B(hold_bench=True, last_board=order(pool["proj"] + 1000.0 * undrafted))),
    ]
    return out


def load_week(client, key, fmt, out_dir, snake_dir=None):
    slate, rows, ext, _own, matrix = bl.load_board(client, key)
    if not matrix:
        return None
    raw = {r["site_player_id"]: r["mean"] for r in rows}
    info = br.apply_setup(slate, rows, ext, matrix, "auto", out_dir)
    pool = br.make_pool(rows, matrix, fmt, raw)
    snake = Path(snake_dir) / f"DKSnake_{slate['slate_key']}.csv" if snake_dir else None
    if snake is not None and snake.exists():
        adp, _ = br.read_dk_rank(str(snake), pool, br.salary_order(pool))
    else:
        adp = br.salary_order(pool)
    res = {r["site_player_id"]: r for r in fetch_all(client.table("slate_results").select("site_player_id,actual")
                                                     .eq("slate_id", slate["slate_id"]), order="site_player_id")}
    act = np.array([float((res.get(i) or {}).get("actual") or 0.0) for i in pool["id"]]) if res else None
    return slate, pool, adp, act, info


def run_week(pool, adp, act, fmt, contest, rooms, hero_rooms, seed, extra=None, log=lambda *a: None, only=None, field_model=None):
    """One week. Returns {strategy name: metrics}. `extra(pool, fmt, adp, field)` may add (group, name, hero) rows.
    `field_model`: {"noise", "stack_pull"} for how the other drafters pick (default: draft_rooms' defaults)."""
    fm = {k: v for k, v in (field_model or {}).items() if k in ("noise", "stack_pull")}
    rng = np.random.default_rng(seed)
    opt, _ = br.optimal_rosters(pool, fmt)
    field_ro = br.draft_rooms(pool, adp, fmt, rooms, rng, **fm)
    field = br.field_report(pool, field_ro, fmt, contest)
    tables = [contest["pay"], contest["pod"], br.payout_vector(contest["entries"], f"1-{max(1, contest['entries'] // 1000)}:1"),
              br.payout_vector(contest["entries"], f"1-{max(1, contest['entries'] // 100)}:1")]
    if act is not None:
        actual = dict(pool)
        actual["X"] = act[:, None].astype(np.float32)
        fa = np.sort(br.roster_scores(field_ro, actual, fmt), axis=0)
    rows = strategies(pool, fmt, adp, opt.mean(1))
    if only:
        rows = [r for r in rows if r[0] in only]
    if extra:
        rows = rows + list(extra(pool, fmt, adp, field))
    out = {}
    for group, name, hero in rows:
        n_rooms = hero.pop("rooms", hero_rooms)
        acc = {k: [] for k in ("pay", "pod", "t01", "t1", "dup", "proj", "a_pts", "a_pay", "a_pod", "a_t01", "a_t1")}
        for seat in range(fmt.teams):
            ro = br.draft_rooms(pool, adp, fmt, n_rooms, np.random.default_rng(seed * 1000 + seat), hero={**hero, "seat": seat}, **fm)[:, seat, :]
            pay, pod, t01, t1 = br.payouts_multi(br.roster_scores(ro, pool, fmt), field["sorted"], tables)
            for k, v in (("pay", pay), ("pod", pod), ("t01", t01), ("t1", t1)):
                acc[k].append(float(v.mean()))
            acc["dup"].append(br.duplicate_stats(ro, contest["entries"], field["keys"])["share"])
            acc["proj"].append(float(pool["proj"][ro].sum(1).mean()))
            if act is not None:
                sc = br.roster_scores(ro, actual, fmt)
                pay, pod, t01, t1 = br.payouts_multi(sc, fa, tables)
                for k, v in (("a_pay", pay), ("a_pod", pod), ("a_t01", t01), ("a_t1", t1)):
                    acc[k].append(float(v.mean()))
                acc["a_pts"].append(float(sc.mean() - fa.mean()))
        out[name] = {"group": group, **{k: (float(np.mean(v)) if v else None) for k, v in acc.items()}}
        log(f"    {name}: top-3 {out[name]['pod'] / (br.PODIUM / contest['entries']):.2f}x field")
    return out, {"avg_podium": field["avg_podium"], "dup": field["dup"], "line01": field["avg_line01"]}


def summarize(weeks, contest):
    """Average each strategy over the weeks. In-sim numbers get a +/- from the week-to-week spread."""
    base3, base01, base1 = br.PODIUM / contest["entries"], 0.001, 0.01
    names = list(dict.fromkeys(n for w in weeks for n in w["rows"]))       # a strategy added later has fewer weeks
    out = []
    for n in names:
        rs = [w["rows"][n] for w in weeks if n in w["rows"]]
        pod = np.array([r["pod"] / base3 for r in rs])
        graded = [r for r in rs if r["a_pts"] is not None]
        row = {"group": rs[0]["group"], "strategy": n, "weeks": len(rs), "podium_x": float(pod.mean()),
               "podium_se": float(pod.std(ddof=1) / np.sqrt(len(pod))) if len(pod) > 1 else None,
               "top01_x": float(np.mean([r["t01"] / base01 for r in rs])), "top1_x": float(np.mean([r["t1"] / base1 for r in rs])),
               "prize": float(np.mean([r["pay"] for r in rs])), "dup": float(np.mean([r["dup"] for r in rs])),
               "proj": float(np.mean([r["proj"] for r in rs])), "graded": len(graded)}
        if graded:
            d = np.array([r["a_pts"] for r in graded])
            row.update(actual_pts=float(d.mean()), actual_pts_se=float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else None,
                       actual_ahead=int((d > 0).sum()), actual_podium_x=float(np.mean([r["a_pod"] for r in graded]) / base3),
                       actual_top01_x=float(np.mean([r["a_t01"] for r in graded]) / base01),
                       actual_top1_x=float(np.mean([r["a_t1"] for r in graded]) / base1),
                       actual_prize=float(np.mean([r["a_pay"] for r in graded])))
        out.append(row)
    return out


def write_md(path, summ, weeks, contest, fmt, args):
    f1 = lambda v, d=2: "" if v is None else f"{v:.{d}f}x"
    pm = lambda v, se: "" if v is None else (f"{v:.2f}x" if se is None else f"{v:.2f}x ± {se:.2f}")
    graded = max((s["graded"] for s in summ), default=0)
    L = [f"# Battle Royale strategy lab: {args.season} weeks {args.weeks}", "",
         f"{len(weeks)} weeks with sims ({', '.join(w['slate'].split('-')[2] for w in weeks)}), {graded} of them graded on real results. "
         f"{fmt.teams}-person rooms, {contest['name']} prize table ({contest['entries']:,} entries, ${contest['fee']:,.0f}).",
         f"Each strategy drafts from every seat in {args.hero_rooms:,} rooms a week; the other seats follow DraftKings' default rank with noise.", "",
         f"**Success measure: first, second or third place.** An average entry does that 1 time in {contest['entries'] / br.PODIUM:,.0f}. "
         "Every number below is a multiple of the field's rate: 2.00x = twice as often as an average entry.", "",
         "- **In the sims**: what the strategy does if our sims are right. The ± is the week-to-week spread.",
         "- **On real results**: the same rosters scored on what actually happened, ranked among the simulated field's real scores. "
         "A week is one draw, so top-3 on real results is mostly luck at this sample; real points over the field is the steadier read.", ""]
    head = ["Strategy", "Top 3 (sims)", "Top 0.1% (sims)", "Duplicated", "Real pts vs field", "Weeks ahead", "Top 1% (real)", "Top 0.1% (real)", "Top 3 (real)"]
    groups = []
    for s in summ:
        if s["group"] not in groups:
            groups.append(s["group"])
    for g in groups:
        L += [f"## {g}", "", br.md_table(head, [[s["strategy"], pm(s["podium_x"], s["podium_se"]), f1(s["top01_x"]), br.pct(s["dup"], 1),
                                                    "" if s.get("actual_pts") is None else f"{s['actual_pts']:+.1f} ± {s['actual_pts_se'] or 0:.1f}",
                                                    "" if s.get("actual_pts") is None else f"{s['actual_ahead']}/{s['graded']}",
                                                    f1(s.get("actual_top1_x")), f1(s.get("actual_top01_x")), f1(s.get("actual_podium_x"))]
                                                   for s in summ if s["group"] == g]), ""]
    L += ["## How to read it", "",
          "- Rows inside a group differ in one thing only. Compare them with each other and with BASE.",
          "- Our own boards beat \"Default rank, exactly\" in the sims partly by construction: the sims are our projections. The real-results columns are the check on that.",
          "- \"Duplicated\" is the share of the strategy's rosters with at least one identical seven expected somewhere in the contest. It depends on how closely real drafters follow the default rank, which is not known yet.",
          "- Nothing here uses information from after kickoff.", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Battle Royale strategy lab.")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--weeks", required=True, help="e.g. 4-13 or 13")
    ap.add_argument("--pod", type=int, default=6)
    ap.add_argument("--contest", choices=sorted(br.CONTESTS), default="opening-drive")
    ap.add_argument("--rooms", type=int, default=2500, help="rooms in the simulated field")
    ap.add_argument("--hero-rooms", type=int, default=300, help="rooms per strategy per seat")
    ap.add_argument("--engine", action="store_true", help="add the pick engine (slower)")
    ap.add_argument("--groups", help="only these strategy groups, comma separated (e.g. Control,Board)")
    ap.add_argument("--engine-rooms", type=int, default=60)
    ap.add_argument("--engine-set", help="which engine variants to run, by position in battle_royale_engine.VARIANTS (e.g. 3,4,5)")
    ap.add_argument("--snake-dir", help="folder of DKSnake_<slate>.csv files (default rank); weeks without one use salary order")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out-dir", default=".")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    log = lambda *a: print(*a, file=sys.stderr, flush=True)
    lo, _, hi = args.weeks.partition("-")
    fmt = br.Format(args.pod, br.FORMATS["dk"]["slots"], "dk")
    contest = br.make_contest(args.contest)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    extra = None
    if args.engine:
        which = [int(x) for x in args.engine_set.split(",")] if args.engine_set else None
        extra = lambda pool, f, adp, field: eng.lab_rows(pool, f, adp, field, contest, args.engine_rooms, which)
    client = bl.get_client()
    weeks = []
    for wk in range(int(lo), int(hi or lo) + 1):
        key = f"DK-{args.season}-{wk:02d}-main"
        try:
            got = load_week(client, key, fmt, str(out), args.snake_dir)
        except SystemExit as e:
            got = None
            log(f"{key}: skipped ({e})")
        if got is None:
            log(f"{key}: no sims, skipped")
            continue
        slate, pool, adp, act, info = got
        log(f"{key}: {len(pool['name'])} players, setup {info['setup']}, {'graded' if act is not None else 'not graded yet'}")
        rows, fld = run_week(pool, adp, act, fmt, contest, args.rooms, args.hero_rooms, args.seed + wk, extra, log,
                             only=[g.strip() for g in args.groups.split(",")] if args.groups else None)
        weeks.append({"slate": key, "graded": act is not None, "rows": rows, "field": fld})
        json.dump({"weeks": weeks}, open(out / "lab_partial.json", "w"))
    if not weeks:
        raise SystemExit("no week could be run")
    summ = summarize(weeks, contest)
    stem = f"battle_royale_lab_{args.season}_wk{args.weeks}_pod{args.pod}" + ("_engine" if args.engine else "")
    json.dump({"summary": summ, "weeks": weeks, "contest": {k: contest[k] for k in ("name", "fee", "entries", "prizes")}}, open(out / f"{stem}.json", "w"), indent=1)
    write_md(out / f"{stem}.md", summ, weeks, contest, fmt, args)
    for s in summ:
        print(f"{s['group']:<13} {s['strategy']:<62} top-3 {s['podium_x']:5.2f}x  dup {100 * s['dup']:4.1f}%"
              + (f"  real {s['actual_pts']:+5.1f} pts ({s['actual_ahead']}/{s['graded']})" if s.get("actual_pts") is not None else ""))
    print(f"wrote {out / (stem + '.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Watch pool: 1,000 extra lineups for each Sunday main slate, in a mix of shapes, kept only to see what ends up in it.

  python jobs/watch_pool.py build --latest --if-due     # game-day refresh: builds once the last pre-kickoff runs come round
  python jobs/watch_pool.py build --slate-key DK-2026-13-main --n 1000
  python jobs/watch_pool.py grade --pending             # nightly: grade every pool whose games are final
  python jobs/watch_pool.py grade --slate-key DK-2026-13-main --standings data/ownership/DK-2026-13-main_playaction_standings.csv
  python jobs/watch_pool.py report --slate-key DK-2026-13-main

Nothing here feeds the Sunday build, the late swaps or any entry. The pool is a second, wider net thrown with the
same projections and the same builder, so that after the games we can ask: was a top-3 lineup in it, which shape
was it, and where did our ranking put it?

The mix (share of the pool). Each arm is the Sunday build command with a different stack rule; the number of the
QB's own pass catchers is a MINIMUM, so an arm can produce a heavier stack than its name. Every lineup is therefore
labelled by the shape it really has (pass catchers with the QB, opponents brought back).

  QB+2 with a bring-back   30%   the shape we enter
  QB+1 with a bring-back   20%
  QB+1, no bring-back      10%
  QB+2, no bring-back      10%
  QB+2, two bring-backs    10%
  QB+3 with a bring-back   10%
  no stack rule            10%

Files: data/pools/<slate_key>.json. `grade` adds real points to every lineup and a summary; with a contest
standings file (data/ownership/<slate_key>_*standings.csv, or --standings) it also says where each lineup would
have finished in that field.
"""
from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import glob
import json
import os
import shlex
import sys
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

import build_lineups as bl
import ext_projections as xp
import held
from common import fetch_all

ET = ZoneInfo("America/New_York")
REPO = Path(__file__).resolve().parent.parent
POOL_DIR = REPO / "data" / "pools"
# the Sunday 9:30 build command (see the scheduled task); $SS from ext_projections is appended
SUNDAY_FLAGS = "--contest gpp --n 50 --candidates 8 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7 --rank k3"
MIX = [  # arm, minimum pass catchers with the QB, opponents brought back, share of the pool
    ("qb2_bb1", 2, 1, 0.30),
    ("qb1_bb1", 1, 1, 0.20),
    ("qb1_bb0", 1, 0, 0.10),
    ("qb2_bb0", 2, 0, 0.10),
    ("qb2_bb2", 2, 2, 0.10),
    ("qb3_bb1", 3, 1, 0.10),
    ("qb0_bb0", 0, 0, 0.10),
]
ARM_NAMES = {"qb2_bb1": "QB+2 with a bring-back", "qb1_bb1": "QB+1 with a bring-back", "qb1_bb0": "QB+1, no bring-back",
             "qb2_bb0": "QB+2, no bring-back", "qb2_bb2": "QB+2, two bring-backs", "qb3_bb1": "QB+3 with a bring-back",
             "qb0_bb0": "no stack rule", "top_up": "top-up (QB+2 with a bring-back)"}
DUE_BEFORE_MIN = 150        # build inside the last 2.5 hours before the first kickoff (the 11:36 and 12:05 refreshes)
REBUILD_AFTER_MIN = 20      # a later pre-kickoff refresh replaces an earlier pool (it knows more inactives)


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def shape_of(ids, byid):
    """(pass catchers on the QB's team, RB/WR/TE on the QB's opponent) for one lineup."""
    ps = [byid[i] for i in ids]
    qb = next(p for p in ps if p["position"] == "QB")
    stack = sum(1 for p in ps if p["team"] == qb["team"] and p["position"] in ("WR", "TE"))
    back = sum(1 for p in ps if p["team"] == qb.get("opponent") and p["position"] in ("RB", "WR", "TE"))
    return stack, back


def shape_label(stack, back):
    s = "no stack" if stack == 0 else f"QB+{min(stack, 3)}" + ("+" if stack > 3 else "")
    b = "no bring-back" if back == 0 else ("1 bring-back" if back == 1 else "2+ bring-backs")
    return f"{s}, {b}"


def arm_sizes(n, mix=MIX):
    sizes = [int(round(n * share)) for *_, share in mix]
    sizes[0] += n - sum(sizes)          # rounding lands on the Sunday shape
    return sizes


def build_pool(base_args, slate, rows, ext, own_model, matrix, n=1000, mix=MIX, seed=7, quiet=True):
    """Run the builder once per arm on a fresh copy of the board (the builder blends projections into the rows and
    the sim draws in place, so a second run on the same objects would blend twice). Returns (lineups, players, arms)."""
    seen, out, arms, players = set(), [], [], {}

    def run(arm, stack, back, want, arm_seed):
        a = copy.copy(base_args)
        a.n, a.candidates, a.stack, a.bringback, a.bringback_n, a.seed = want, 1.0, stack, back > 0, max(back, 1), arm_seed
        a.exposure, a.lock, a.save, a.out, a.json = [], [], False, None, None
        r2 = copy.deepcopy(rows)
        m2 = {k: np.array(v, dtype=np.float32, copy=True) for k, v in matrix.items()} if matrix else None
        t0 = time.time()
        lineups, _, proj, own_map = bl.build(a, slate, r2, ext, own_model, m2, quiet=quiet)
        byid = {r["site_player_id"]: r for r in r2}
        if not players:
            for r in r2:
                if r.get("mean") is not None:
                    players[str(r["site_player_id"])] = {"name": (r["player_name"] or "").strip(), "pos": r["position"], "team": r["team"],
                                                         "opp": r.get("opponent"), "salary": int(r["salary"]), "proj": round(float(proj(r)), 2),
                                                         "own": round(float(own_map.get(r["site_player_id"], 0.0)), 1)}
        got = 0
        for L in lineups:
            key = tuple(sorted(str(i) for i in L["ids"]))
            if key in seen:
                continue
            seen.add(key)
            st, bk = shape_of(L["ids"], byid)
            out.append({"arm": arm, "ids": [str(i) for i in L["ids"]], "salary": int(L["salary"]), "proj": L["proj"], "own": L["own"],
                        "p90": L.get("p90"), "k3": L.get("k3"), "stack": st, "back": bk})
            got += 1
        arms.append({"arm": arm, "name": ARM_NAMES.get(arm, arm), "stack": stack, "back": back, "want": want, "got": got, "seconds": round(time.time() - t0)})
        log(f"  {ARM_NAMES.get(arm, arm)}: {got}/{want} new lineups in {time.time() - t0:.0f}s")

    for k, ((arm, stack, back, _), want) in enumerate(zip(mix, arm_sizes(n, mix))):
        if want > 0:
            run(arm, stack, back, want, seed + k)
    for extra in range(3):                      # duplicates across arms leave the pool short: top up with the Sunday shape
        short = n - len(out)
        if short <= 0:
            break
        run("top_up", 2, 1, min(600, max(10, int(short * 1.5))), seed + 100 + extra)
    out = out[:n]
    # rank inside the pool by the Sunday key (k3), highest first; ties by projection
    order = sorted(range(len(out)), key=lambda i: (-(out[i]["k3"] or 0), -(out[i]["proj"] or 0)))
    for rank, i in enumerate(order, 1):
        out[i]["rank"] = rank
    return out, players, arms


def used_players(players, lineups):
    used = {i for L in lineups for i in L["ids"]}
    return {i: p for i, p in players.items() if i in used}


def first_kickoff(client, slate):
    gids = slate.get("game_ids") or []
    games = client.table("games").select("game_id,gameday,gametime").in_("game_id", gids).execute().data if gids else []
    ks = []
    for g in games:
        if g.get("gameday") and g.get("gametime"):
            h, m = (g["gametime"].split(":") + ["0"])[:2]
            ks.append(dt.datetime.combine(dt.date.fromisoformat(g["gameday"]), dt.time(int(h), int(m)), ET))
    return min(ks) if ks else None


def is_due(now, kickoff, existing_built_at=None):
    """Build only in the run-up to the first kickoff, never after it; a later refresh replaces an earlier pool."""
    if kickoff is None:
        return False, "no kickoff time for the slate"
    mins = (kickoff - now).total_seconds() / 60
    if mins <= 0:
        return False, "the slate has kicked off"
    if mins > DUE_BEFORE_MIN:
        return False, f"{mins:.0f} minutes to kickoff (builds inside the last {DUE_BEFORE_MIN})"
    if existing_built_at is not None and (now - existing_built_at).total_seconds() / 60 < REBUILD_AFTER_MIN:
        return False, "a pool was built in the last few minutes"
    return True, f"{mins:.0f} minutes to kickoff"


def pool_path(slate_key, out_dir=None):
    return Path(out_dir or POOL_DIR) / f"{slate_key}.json"


def cmd_build(args):
    client = bl.get_client()
    slate, rows, ext, own_model, matrix = bl.load_board(client, None if args.latest and not args.slate_key else args.slate_key)
    key = slate["slate_key"]
    path = pool_path(key, args.out_dir)
    now = dt.datetime.fromisoformat(args.now).astimezone(dt.timezone.utc) if getattr(args, "now", None) else dt.datetime.now(dt.timezone.utc)
    kickoff = first_kickoff(client, slate)
    hold = bool(getattr(args, "hold", False)) and bool(kickoff and now < kickoff)     # after kickoff there is nothing left to hide
    if hold and not held.secret():
        log(f"watch pool {key}: not built - asked to hold the file until kickoff but there is no key to seal it with")
        return 1
    if args.if_due:
        due, why = is_due(now, kickoff, held.built_at(path))
        if not due:
            log(f"watch pool {key}: not building — {why}")
            return 0
        log(f"watch pool {key}: due — {why}")
    with tempfile.TemporaryDirectory() as tmp:
        flags, info = xp.choose(xp.Rest(), key, out_dir=tmp)
        base = bl.parse_args(shlex.split(SUNDAY_FLAGS + " --slate-key " + key + " " + flags))
        log(f"watch pool {key}: {args.n} lineups · projection setup {info.get('setup')} · flags: {flags or '(none)'}")
        lineups, players, arms = build_pool(base, slate, rows, ext, own_model, matrix, n=args.n, seed=args.seed, quiet=True)
    doc = {"slate_key": key, "season": slate.get("season"), "week": slate.get("week"), "built_at": now.isoformat(),
           "kickoff": kickoff.isoformat() if kickoff else None, "built_before_kickoff": bool(kickoff and now < kickoff),
           "setup": info.get("setup"), "flags": SUNDAY_FLAGS + (" " + flags if flags else ""), "rank_key": "k3", "n": len(lineups), "arms": arms,
           "players": used_players(players, lineups), "lineups": lineups, "graded": None}
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, separators=(",", ":"))
    if hold:                                            # the repository is public: sealed until the first kickoff
        path = held.write(path, text.encode(), key, doc["built_at"], doc["kickoff"])
    else:
        if held.hold_path(path).exists():
            held.hold_path(path).unlink()
        open(path, "w").write(text)
    shapes = {}
    for L in lineups:
        shapes[shape_label(L["stack"], L["back"])] = shapes.get(shape_label(L["stack"], L["back"]), 0) + 1
    log(f"watch pool {key}: saved {len(lineups)} lineups to {path} · " + " · ".join(f"{k} {v}" for k, v in sorted(shapes.items(), key=lambda kv: -kv[1])))
    return 0 if lineups else 1


# ------------------------------------------------------------------ grading
def read_standings(path):
    """DraftKings contest standings export -> (sorted scores, {player name: DK points})."""
    scores, fpts = [], {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            p = (row.get("Points") or "").strip()
            if p:
                try:
                    scores.append(float(p))
                except ValueError:
                    pass
            name, pts = (row.get("Player") or "").strip(), (row.get("FPTS") or "").strip()
            if name and pts:
                try:
                    fpts[name] = float(pts)
                except ValueError:
                    pass
    return np.sort(np.array(scores, dtype=float)), fpts


def find_standings(slate_key, root=REPO):
    hits = sorted(glob.glob(str(Path(root) / "data" / "ownership" / f"{slate_key}_*standings*.csv")))
    return hits[0] if hits else None


def field_lines(scores):
    n = len(scores)
    desc = scores[::-1]
    return {"entries": int(n), "first": float(desc[0]), "third": float(desc[min(2, n - 1)]), "top01": float(desc[int(n * 0.001)]),
            "top1": float(desc[int(n * 0.01)]), "top10": float(desc[int(n * 0.10)]), "median": float(np.median(scores))}


def group_stats(rows, lines):
    pts = np.array([r["pts"] for r in rows], dtype=float)
    g = {"n": int(len(rows)), "avg": round(float(pts.mean()), 1), "best": round(float(pts.max()), 1)}
    if lines:
        g.update({"top10": int((pts >= lines["top10"]).sum()), "top1": int((pts >= lines["top1"]).sum()),
                  "top01": int((pts >= lines["top01"]).sum()), "top3": int((pts > lines["third"]).sum())})
    return g


def grade_pool(doc, actual, scores=None, fpts=None, entered=None, source=None):
    """Adds real points to every lineup and writes doc['graded']. actual = {site_player_id: points};
    fpts = DraftKings' own points by player name (used where given: ours approximate defenses)."""
    players = doc["players"]
    pts_of = {}
    for i, p in players.items():
        v = (fpts or {}).get(p["name"])
        pts_of[i] = float(v) if v is not None else float(actual.get(i) or 0.0)
    lines = field_lines(scores) if scores is not None and len(scores) >= 100 else None
    for L in doc["lineups"]:
        L["pts"] = round(sum(pts_of.get(i, 0.0) for i in L["ids"]), 2)
        if lines:
            # where this lineup would have finished had it been entered: one place behind every real entry that beat it
            L["field_rank"] = int(lines["entries"] - int(np.searchsorted(scores, L["pts"], side="right")) + 1)
    lus = doc["lineups"]
    by_shape, by_arm = {}, {}
    for L in lus:
        by_shape.setdefault(shape_label(L["stack"], L["back"]), []).append(L)
        by_arm.setdefault(L["arm"], []).append(L)
    top = sorted(lus, key=lambda L: -L["pts"])[:15]
    n = len(lus)
    g = {"at": dt.datetime.now(dt.timezone.utc).isoformat(), "field": lines, "field_source": source, "points_from": "DraftKings standings" if fpts else "our results table",
         "all": group_stats(lus, lines),
         "by_shape": {k: group_stats(v, lines) for k, v in sorted(by_shape.items(), key=lambda kv: -len(kv[1]))},
         "by_arm": {ARM_NAMES.get(k, k): group_stats(v, lines) for k, v in by_arm.items()},
         # would our ranking have found them? where the pool's best lineups sat in the pool's own k3 order
         "top": [{"pts": L["pts"], "rank_in_pool": L["rank"], "shape": shape_label(L["stack"], L["back"]), "arm": ARM_NAMES.get(L["arm"], L["arm"]),
                  "proj": L["proj"], "k3": L["k3"], "own": L["own"], "field_rank": L.get("field_rank"),
                  "players": [players[i]["name"] for i in L["ids"]]} for L in top],
         "by_rank": [{"ranks": f"{a + 1}-{b}", **group_stats([L for L in lus if a < L["rank"] <= b], lines)}
                     for a, b in ((0, 50), (50, 150), (150, 300), (300, 600), (600, n)) if any(a < L["rank"] <= b for L in lus)]}
    if entered:
        e = np.array([round(sum(pts_of.get(str(i), float(actual.get(str(i)) or 0.0)) for i in ids), 2) for ids in entered], dtype=float)
        g["sunday_50"] = {"n": int(len(e)), "avg": round(float(e.mean()), 1), "best": round(float(e.max()), 1),
                          "pool_lineups_above_best": int(sum(1 for L in lus if L["pts"] > e.max()))}
        if lines:
            g["sunday_50"].update({"top1": int((e >= lines["top1"]).sum()), "top01": int((e >= lines["top01"]).sum()), "top3": int((e > lines["third"]).sum())})
    doc["graded"] = g
    return doc


def report(doc):
    g = doc.get("graded")
    when = "replayed afterwards from the pre-kickoff board" if doc.get("backfill") else f"built {doc['built_at'][:16]}Z ({'before' if doc.get('built_before_kickoff') else 'AFTER'} kickoff)"
    out = [f"Watch pool {doc['slate_key']}: {doc['n']} lineups, {when}, setup {doc.get('setup')}"]
    if not g:
        return "\n".join(out + ["  not graded yet"])
    f = g.get("field")
    if f:
        out.append(f"  field ({g.get('field_source')}): {f['entries']:,} entries · 1st {f['first']:.1f} · 3rd {f['third']:.1f} · top 0.1% {f['top01']:.1f} · top 1% {f['top1']:.1f}")
    def line(name, s):
        extra = f" · top 1%: {s['top1']} · top 0.1%: {s['top01']} · would have placed top 3: {s['top3']}" if "top1" in s else ""
        return f"  {name:<34} {s['n']:>4} lineups · avg {s['avg']:6.1f} · best {s['best']:6.1f}{extra}"
    out.append(line("whole pool", g["all"]))
    if g.get("sunday_50"):
        s = g["sunday_50"]
        out.append(line("the Sunday 50 (for comparison)", s) + f" · pool lineups above its best: {s['pool_lineups_above_best']}")
    out.append("  by shape:")
    out += ["  " + line(k, v) for k, v in g["by_shape"].items()]
    out.append("  by rank in the pool (our ranking key):")
    out += ["  " + line("#" + r["ranks"], r) for r in g["by_rank"]]
    out.append("  best lineups:")
    for t in g["top"][:10]:
        fr = f" · would have finished {t['field_rank']:,}" if t.get("field_rank") else ""
        out.append(f"    {t['pts']:6.1f} · pool rank {t['rank_in_pool']:>4} · {t['shape']}{fr} · {', '.join(t['players'])}")
    return "\n".join(out)


def scored_since(graded_at, rows):
    """True when slate_results was written after graded_at: results.py scores a slate again when it was first scored
    before every team's stats were in (DK-2026-14-main), and a grade made from the early numbers has to follow."""
    when = [str(r["computed_at"]) for r in rows if r.get("computed_at")]
    if not graded_at or not when:
        return False
    ts = lambda t: dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
    return max(ts(t) for t in when) > ts(str(graded_at))


def cmd_grade(args):
    client = bl.get_client()
    held.release([args.out_dir or POOL_DIR], log=log)          # open files that were sealed until kickoff
    paths = [pool_path(args.slate_key, args.out_dir)] if args.slate_key else sorted(Path(args.out_dir or POOL_DIR).glob("*.json"))
    done = 0
    for path in paths:
        if not path.exists():
            log(f"no pool file {path}")
            continue
        doc = json.load(open(path))
        standings = args.standings or find_standings(doc["slate_key"])
        old = doc.get("graded") or {}
        if args.pending and old.get("field"):
            continue                              # graded on DraftKings' own standings: final
        sl = client.table("slates").select("slate_id,slate_key").eq("slate_key", doc["slate_key"]).limit(1).execute().data
        if not sl:
            log(f"{doc['slate_key']}: slate not in the database")
            continue
        res = fetch_all(client.table("slate_results").select("site_player_id,actual,computed_at").eq("slate_id", sl[0]["slate_id"]), order=["site_player_id"])
        if not res:
            log(f"{doc['slate_key']}: no results yet")
            continue
        if args.pending and old and not standings and not scored_since(old.get("at"), res):
            continue                              # already graded, nothing new since
        actual = {str(r["site_player_id"]): r["actual"] for r in res}
        scores, fpts = read_standings(standings) if standings else (None, None)
        ours = fetch_all(client.table("slate_lineups").select("idx,player_ids,source,contest").eq("slate_id", sl[0]["slate_id"]).eq("source", "claude").eq("contest", "gpp"), order=["idx"])
        grade_pool(doc, actual, scores, fpts, entered=[L["player_ids"] for L in ours if L.get("player_ids")], source=os.path.basename(standings) if standings else None)
        json.dump(doc, open(path, "w"), separators=(",", ":"))
        print(report(doc))
        done += 1
    log(f"graded {done} pool(s)")
    return 0


def cmd_report(args):
    print(report(json.load(open(pool_path(args.slate_key, args.out_dir)))))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Watch pool: 1,000 extra lineups a week in a mix of shapes, to see what ends up in it.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--latest", action="store_true")
    b.add_argument("--slate-key")
    b.add_argument("--n", type=int, default=1000)
    b.add_argument("--seed", type=int, default=7)
    b.add_argument("--if-due", action="store_true", help="build only in the last 2.5 hours before the first kickoff (the game-day refresh calls it every run)")
    b.add_argument("--now", help="pretend it is this time (ISO, with offset): for tests and replays")
    b.add_argument("--hold", action="store_true", help="before kickoff, write the file sealed (<name>.json.hold); held.py opens it after kickoff")
    b.add_argument("--out-dir")
    g = sub.add_parser("grade")
    g.add_argument("--slate-key")
    g.add_argument("--pending", action="store_true", help="every pool not graded yet, or graded without a field whose standings file has since arrived")
    g.add_argument("--standings", help="DraftKings contest standings CSV (default: data/ownership/<slate_key>_*standings*.csv)")
    g.add_argument("--out-dir")
    r = sub.add_parser("report")
    r.add_argument("--slate-key", required=True)
    r.add_argument("--out-dir")
    args = ap.parse_args(argv)
    return {"build": cmd_build, "grade": cmd_grade, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main() or 0)

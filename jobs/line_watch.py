"""Line-move watch (info only, changes no picks). Roadmap Q643, from the Q615 closing-line-value check (12/16).

On 2026 wk 4-14, when our sim mean was 1+ DK points away from a player's FIRST props snapshot of the week, the props line
moved toward the sim by the last snapshot 61% of the time (n 873, 95% CI .58-.64; 3+ points: 65%, n 215). The game-log
baseline managed 55%. By lock the line has absorbed it (props alone beat every props+sim blend at the close), so this is
for early-week reads (TNF / Showdown builds, ownership, the dashboard), not for the Sunday build.

  python jobs/line_watch.py                    # latest main slate -> data/line_watch/<slate_key>.csv / .md
  python jobs/line_watch.py --grade            # every graded main slate -> data/line_watch/grade.csv
  python jobs/line_watch.py --slate-key DK-2026-15-main --min-gap 3

List: players with a props snapshot whose CURRENT sim mean differs from their FIRST props mean by >= --min-gap (default 3).
Grade (leak-free): the sim mean in force when the first props snapshot landed vs that snapshot; hit = the last props
snapshot moved the same way (moves under 0.05 don't count). Read-only on Supabase.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
import os

from common import fetch_all, get_client

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "line_watch")
SEL = "site_player_id,player_name,position,team,salary,method,mean,updated_at"
MIN_MOVE = 0.05


def _ts(t) -> dt.datetime:
    return t if isinstance(t, dt.datetime) else dt.datetime.fromisoformat(str(t).replace("Z", "+00:00"))


def versions(hist: list, live: list) -> dict:
    """{site_player_id: {"info": row, "props": [(t, mean)], "sim": [(t, mean)]}} in time order."""
    out = {}
    for r in hist + live:
        if r["method"] not in ("props", "sim") or r.get("mean") is None:
            continue
        e = out.setdefault(r["site_player_id"], {"info": r, "props": [], "sim": []})
        e[r["method"]].append((_ts(r["updated_at"]), float(r["mean"])))
    for e in out.values():
        e["props"].sort(); e["sim"].sort()
    return out


def sim_at(sims: list, t: dt.datetime):
    """Latest sim mean with updated_at <= t."""
    v = None
    for ts, m in sims:
        if ts <= t:
            v = m
        else:
            break
    return v


def watch_rows(v: dict, min_gap: float) -> list[dict]:
    rows = []
    for pid, e in v.items():
        if not e["props"] or not e["sim"]:
            continue
        (t0, p0), (t1, p1) = e["props"][0], e["props"][-1]
        s = e["sim"][-1][1]
        gap = s - p0
        if abs(gap) < min_gap:
            continue
        i = e["info"]
        moved = p1 - p0
        rows.append({"player": i["player_name"], "pos": i["position"], "team": i["team"], "salary": i["salary"],
                     "props_first": round(p0, 2), "props_now": round(p1, 2), "sim_now": round(s, 2),
                     "direction": "UP" if gap > 0 else "DOWN", "gap": round(gap, 2), "moved_so_far": round(moved, 2),
                     "moved_toward_sim": (moved * gap > 0) if abs(moved) >= MIN_MOVE else None, "first_props_at": t0.isoformat()})
    return sorted(rows, key=lambda r: -abs(r["gap"]))


def grade_slate(v: dict, gaps=(1.0, 3.0)) -> dict:
    out = {}
    for g in gaps:
        n = h = 0
        tow = 0.0
        for e in v.values():
            if len(e["props"]) < 2:
                continue
            (t0, p0), (_, p1) = e["props"][0], e["props"][-1]
            s = sim_at(e["sim"], t0)
            if s is None or abs(s - p0) < g or abs(p1 - p0) < MIN_MOVE:
                continue
            n += 1
            h += (p1 - p0) * (s - p0) > 0
            tow += math.copysign(1, s - p0) * (p1 - p0)
        out[g] = (n, h, round(tow / n, 3) if n else None)
    return out


def wilson(h: int, n: int, z: float = 1.96):
    if not n:
        return (None, None)
    p = h / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - r) / d, 3), round((c + r) / d, 3))


def load(c, sid):
    hist = []
    for m in ("props", "sim"):   # one method at a time, ordered by the (slate_id, method, archived_at) index: no statement timeout
        hist += fetch_all(c.table("slate_projections_history").select(SEL).eq("slate_id", sid).eq("method", m), order=["archived_at", "hist_id"])
    live = fetch_all(c.table("slate_projections").select(SEL).eq("slate_id", sid).in_("method", ["props", "sim"]), order=["site_player_id", "method"])
    return versions(hist, live)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate-key"); ap.add_argument("--min-gap", type=float, default=3.0); ap.add_argument("--grade", action="store_true")
    a = ap.parse_args()
    c = get_client()
    os.makedirs(OUT, exist_ok=True)
    if a.grade:
        slates = c.table("slates").select("slate_id,slate_key").like("slate_key", "DK-%-main").order("slate_key").execute().data
        rows = []
        for s in slates:
            g = grade_slate(load(c, s["slate_id"]))
            for gap, (n, h, tow) in g.items():
                if n:
                    lo, hi = wilson(h, n)
                    rows.append({"slate_key": s["slate_key"], "min_gap": gap, "n": n, "hits": h, "hit_rate": round(h / n, 3),
                                 "ci_lo": lo, "ci_hi": hi, "mean_move_toward_sim": tow})
        with open(os.path.join(OUT, "grade.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["slate_key", "min_gap", "n", "hits", "hit_rate", "ci_lo", "ci_hi", "mean_move_toward_sim"])
            w.writeheader(); w.writerows(rows)
        for gap in (1.0, 3.0):
            n = sum(r["n"] for r in rows if r["min_gap"] == gap); h = sum(r["hits"] for r in rows if r["min_gap"] == gap)
            if n:
                print(f"gap >= {gap:g}: {h}/{n} = {h / n:.3f} {wilson(h, n)} over {sum(r['min_gap'] == gap for r in rows)} slates")
        return
    q = c.table("slates").select("slate_id,slate_key")
    q = q.eq("slate_key", a.slate_key) if a.slate_key else q.like("slate_key", "DK-%-main").order("imported_at", desc=True).limit(1)
    s = q.execute().data[0]
    rows = watch_rows(load(c, s["slate_id"]), a.min_gap)
    fields = ["player", "pos", "team", "salary", "props_first", "props_now", "sim_now", "direction", "gap", "moved_so_far", "moved_toward_sim", "first_props_at"]
    with open(os.path.join(OUT, f"{s['slate_key']}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    md = [f"# Lines likely to move: {s['slate_key']}", "",
          f"{len(rows)} players whose sim mean is {a.min_gap:g}+ DK pts off their first props line. Info only: no picks change.",
          "2026 wk 4-14: the line moved toward the sim 61% of the time at 1+ pts, 65% at 3+ (Q615). By lock it is priced in.", "",
          "| Player | Pos | Team | Salary | First line | Line now | Sim | Gap | Moved so far |", "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['player']} | {r['pos']} | {r['team']} | ${r['salary']} | {r['props_first']} | {r['props_now']} | {r['sim_now']} | "
           f"{r['gap']:+} {r['direction']} | {r['moved_so_far']:+} |" for r in rows]
    open(os.path.join(OUT, f"{s['slate_key']}.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md[:3]))


if __name__ == "__main__":
    main()

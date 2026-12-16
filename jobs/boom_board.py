"""Boom-possible board (info only, changes no picks). For the latest NFL main slate it lists the WR/RB/TE who can
realistically boom (has a betting prop OR projects 4+, not ruled out) and how each one's outlook moved since the first
snapshot of the week: projection, team implied total, receiving-yards line. Read-only on Supabase; writes
data/boom_board/<slate_key>.md and .csv.
Backtest (2026 wk 4-13, thread "Track boom candidates through the week"): the list keeps ~39% of WR/RB/TE and 91% of
held-out booms (15+ DK pts and 2x proj). No weekly shift predicted booms out of sample; the receiving-yards line rising
Thu->lock is a weak lead (UP flag), logged for re-checking, not a pick signal.
  python jobs/boom_board.py [--slate-key DK-2026-14-main]
"""
from __future__ import annotations
import argparse, csv, json, os
from common import fetch_all, get_client

OUT_TAGS = {"O", "OUT", "IR", "D", "PUP", "SUS"}


def comp(c):
    return c if isinstance(c, dict) else (json.loads(c) if isinstance(c, str) and c else {})


def build(hist: list, live: list, sal: dict) -> list:
    rows = {}
    for r in sorted(hist + live, key=lambda r: r["updated_at"]):
        k = r["site_player_id"]; m = r["method"]
        if m not in ("sim", "baseline", "props"):
            continue
        e = rows.setdefault(k, {"name": r["player_name"], "pos": r["position"], "team": r["team"], "salary": r["salary"]})
        e.setdefault(m + "_first", r)
        e[m + "_last"] = r
    out = []
    for k, e in rows.items():
        if e["pos"] not in ("WR", "RB", "TE") or "sim_last" not in e:
            continue
        sim_l, sim_e = float(e["sim_last"]["mean"] or 0), float(e["sim_first"]["mean"] or 0)
        bl, be = comp(e.get("baseline_last", {}).get("components")), comp(e.get("baseline_first", {}).get("components"))
        status = (sal.get(k, {}).get("status") or bl.get("status") or "").upper()
        has_prop = "props_last" in e
        if status in OUT_TAGS or sim_l <= 0.05 or not (has_prop or sim_l >= 4):
            continue
        pl, pe = comp(e.get("props_last", {}).get("components")), comp(e.get("props_first", {}).get("components"))
        ry_l, ry_e = (pl.get("lines") or {}).get("reception_yds"), (pe.get("lines") or {}).get("reception_yds")
        d_ry = round(ry_l - ry_e, 1) + 0.0 if ry_l is not None and ry_e is not None else None
        it_l, it_e = bl.get("implied_total"), be.get("implied_total")
        out.append({"player": e["name"], "pos": e["pos"], "team": e["team"], "salary": e["salary"], "status": status,
                    "proj": round(sim_l, 1), "proj_mon": round(sim_e, 1), "proj_move": round(sim_l - sim_e, 1),
                    "team_total": it_l, "total_move": round(it_l - it_e, 1) if it_l is not None and it_e is not None else None,
                    "rec_yds_line": round(ry_l, 1) if ry_l is not None else None, "rec_yds_move": d_ry, "has_prop": has_prop,
                    "flag": "UP" if d_ry is not None and d_ry >= 1.5 else ""})
    return sorted(out, key=lambda r: (-r["salary"]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--slate-key"); a = ap.parse_args()
    c = get_client()
    q = c.table("slates").select("slate_id,slate_key,week")
    q = q.eq("slate_key", a.slate_key) if a.slate_key else q.like("slate_key", "DK-%-main").order("imported_at", desc=True).limit(1)
    s = q.execute().data[0]; sid = s["slate_id"]
    sel = "site_player_id,player_name,position,team,salary,method,mean,components,updated_at"
    hist = fetch_all(c.table("slate_projections_history").select(sel).eq("slate_id", sid), order="hist_id")
    live = fetch_all(c.table("slate_projections").select(sel).eq("slate_id", sid), order=["site_player_id", "method"])
    sal = {r["site_player_id"]: r for r in fetch_all(c.table("slate_salaries").select("site_player_id,status").eq("slate_id", sid), order="site_player_id")}
    rows = build(hist, live, sal)
    d = os.path.join(os.path.dirname(__file__), "..", "data", "boom_board"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{s['slate_key']}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["player"]); w.writeheader(); w.writerows(rows)
    mid = [r for r in rows if 4000 <= r["salary"] <= 7000]
    lines = [f"# Boom-possible board: {s['slate_key']}", "",
             f"{len(rows)} WR/RB/TE can realistically boom ({len(mid)} at $4-7K). Info only: this changes no picks.",
             "UP = receiving-yards line up 1.5+ since its first posting (weak lead, not proven out of sample).", "",
             "| Player | Pos | Team | Salary | Proj (Mon->now) | Team total move | Rec yds line (move) | Flag |",
             "|---|---|---|---|---|---|---|---|"]
    for r in mid:
        ry = f"{r['rec_yds_line']} ({r['rec_yds_move']:+})" if r["rec_yds_move"] is not None else (r["rec_yds_line"] or "")
        tm = f"{r['total_move']:+}" if r["total_move"] is not None else ""
        lines.append(f"| {r['player']} | {r['pos']} | {r['team']} | ${r['salary']} | {r['proj_mon']} -> {r['proj']} | {tm} | {ry} | {r['flag']} |")
    open(os.path.join(d, f"{s['slate_key']}.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:4])); print(f"{len(mid)} rows at $4-7K, {sum(r['flag'] == 'UP' for r in rows)} UP flags")


if __name__ == "__main__":
    main()

"""Q579 lock-time entry check (info only): does the DK upload CSV hold exactly the 20 of the rule marked "entered" in shadow20.json?

  python backtests/live/entry_check.py --shadow research/live/wk14/shadow20.json --upload DK_<key>_upload.csv
         [--plan t3x4+8|distinct] [--swaps late_swap_report.json] [--meta research/live/wk14/meta.json]

Why: roadmap's g1.0 cover changes about half its 20 between runs, so a re-run could quietly put a different 20 in the upload file.
--shadow   build_lineups --shadow-out JSON (roadmap Q569): rules{rule: [[names] x 20]}, entered.
--upload   the file Alex uploads, in DK upload layout (QB,RB,RB,WR,WR,WR,TE,FLEX,DST) or the edit layout with Entry ID columns;
           cells "Name (ID)" or plain names.
--plan     t3x4+8 (default) = the entered rule's #1-#3 x4 + #4-#11; distinct = its 20 in order.
--swaps    late_swap's JSON report: an upload lineup that differs from a plan lineup only by swapped-out players (replaced by their
           swap-in) counts as SWAP, not FAIL.
Verdict PASS when the upload multiset equals the plan multiset (after allowed swaps), else FAIL with the off-plan lineups and their
nearest plan lineup (players shared of 9). Writes {"entry_check": {...}} into --meta (merged, created if missing). Exit 1 on FAIL."""
import argparse, collections, csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audit import norm, POS, plan  # noqa: E402

SLOTS = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]


def read_upload(path):
    rows = [r for r in csv.reader(open(path, encoding="utf-8-sig"))]
    head = next((r for r in rows if r and sum(c.strip().upper() in POS for c in r) >= 6), None)
    cols = [i for i, c in enumerate(head) if c.strip().upper() in POS][:9] if head else None
    out = []
    for r in rows:
        if r is head or not any(c.strip() for c in r): continue
        if cols:
            cells = [r[i] for i in cols if i < len(r)]
        else:
            cells = [c for c in r if c.strip()][:9]
        cells = [c for c in cells if c.strip()]
        if len(cells) == 9 and not all(c.strip().upper() in POS for c in cells):
            out.append(frozenset(norm(c) for c in cells))
    return out


def swap_map(path):
    """late_swap report -> {norm(out): norm(in)} over all applied swaps (in is not None)."""
    if not path: return {}
    rep = json.load(open(path)); m = {}
    for r in rep.get("lineups", rep.get("report", rep if isinstance(rep, list) else [])):
        for s in r.get("swaps", []):
            o, i = s.get("out"), s.get("in")
            for a, b in zip(o if isinstance(o, list) else [o], i if isinstance(i, list) else [i]):
                if a and b: m[norm(a)] = norm(b)
    return m


def check(shadow, upload, kind="t3x4+8", swaps=None):
    swaps = swaps or {}
    ent = shadow["entered"]; base = [frozenset(norm(n) for n in L) for L in shadow["rules"][ent]]
    want = collections.Counter(plan(base, kind)); got = collections.Counter(upload)
    extra = got - want; missing = want - got; swapped, off = [], []
    miss_list = list(missing.elements())
    for L in extra.elements():
        hit = None
        for P in miss_list:
            outs = P - L; ins = L - P
            if outs and all(swaps.get(o) in ins for o in outs) and len(ins) == len(outs):
                hit = P; break
        if hit is not None:
            swapped.append(sorted(L - hit)); miss_list.remove(hit)
        else:
            near = max(base, key=lambda P: len(P & L)); off.append({"lineup": sorted(L), "nearest_shared": len(near & L)})
    ok = not off and not miss_list and len(upload) == sum(want.values())
    return {"verdict": "PASS" if ok else "FAIL", "entered_rule": ent, "plan": kind, "n_upload": len(upload),
            "n_plan": sum(want.values()), "swapped": len(swapped), "off_plan": off, "plan_missing": [sorted(P) for P in miss_list]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shadow", required=True); ap.add_argument("--upload", required=True)
    ap.add_argument("--plan", default="t3x4+8", choices=["t3x4+8", "distinct"]); ap.add_argument("--swaps"); ap.add_argument("--meta")
    a = ap.parse_args()
    res = check(json.load(open(a.shadow)), read_upload(a.upload), a.plan, swap_map(a.swaps))
    print(f"entry check {res['verdict']}: rule {res['entered_rule']} plan {res['plan']}; upload {res['n_upload']} vs plan {res['n_plan']}; "
          f"late swaps {res['swapped']}; off-plan {len(res['off_plan'])}; plan lineups missing {len(res['plan_missing'])}")
    for o in res["off_plan"]: print(f"  off-plan (nearest plan lineup shares {o['nearest_shared']}/9): {', '.join(o['lineup'])}")
    if a.meta:
        meta = json.load(open(a.meta)) if os.path.exists(a.meta) else {}
        meta["entry_check"] = res; os.makedirs(os.path.dirname(os.path.abspath(a.meta)), exist_ok=True)
        json.dump(meta, open(a.meta, "w"), indent=1)
    sys.exit(0 if res["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()

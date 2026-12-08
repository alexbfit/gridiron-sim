"""Why classic pools never reach 1st: the hindsight-optimal lineup and where the real top lineups' players sat in our sim."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
import lib  # harness
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def solve(v, pos, sal):
    n = len(v); rows = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]
    lo = [9, 0, 1, 2, 3, 1, 1]; hi = [9, 50000, 1, 3, 4, 2, 1]
    r = milp(-v, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=np.ones(n), bounds=Bounds(0, 1))
    return np.nonzero(r.x > .5)[0]
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    ids = [i for i in P if P[i]["salary"] and P[i].get("act") is not None]
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); act = np.array([P[i]["act"] for i in ids], float)
    opt = solve(act, pos, sal); B = bars[W]
    # top-10 real lineups: per player projection rank at position and sim percentile of actual
    bn = lib.byname(P); pct, prk, own = [], [], []
    for t in B["top"][:10]:
        for nm in t["lineup"]:
            i = bn.get(nm.strip())
            if i is None: continue
            p = P[i]
            if i in M: pct.append(float((np.asarray(M[i]) < p["act"]).mean()))
            same = sorted([P[j]["proj"] for j in P if P[j]["pos"] == p["pos"]], reverse=True)
            prk.append(1 + sum(1 for x in same if x > p["proj"]))
    print(f"wk {W}: 1st {B['first']:.1f}  hindsight optimum {act[opt].sum():.1f}  | top-10 lineups' players: median sim pct of actual {np.median(pct):.2f}, "
          f"share above our p90 {np.mean(np.array(pct) > .9):.0%}, above p97 {np.mean(np.array(pct) > .97):.0%}; median proj rank at pos {int(np.median(prk))}, share proj rank >30 {np.mean(np.array(prk) > 30):.0%}")

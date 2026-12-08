"""Classic main slate: one optimal lineup per simulated draw (the "sim-optimal pool"), graded on the real field.

  python backtests/weekly/simopt.py 10 [draws]     # writes cache/weekly/simopt_<W>.json

Asks one question the earlier rounds did not: at max entries, does the pool even CONTAIN a lineup that would have won?
The live 400-candidate pools held a 1st-place score in 1 of 24 week-seeds. Pre-lock inputs only (the seed-7 replay's
players and 2,000 stored draws). DraftKings classic rules; no stacking rule is forced (the draws carry the correlations).
"""
import os, sys, json, pickle, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix

W = int(sys.argv[1]); D = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]
ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
n = len(ids)
rows, lo, hi = [], [], []
def add(v, l, h): rows.append(v); lo.append(l); hi.append(h)
add(np.ones(n), 9, 9); add(sal, 0, 50000)
for p, l, h in (("QB", 1, 1), ("RB", 2, 3), ("WR", 3, 4), ("TE", 1, 2), ("DST", 1, 1)):
    add((pos == p).astype(float), l, h)
A = csr_matrix(np.array(rows)); con = LinearConstraint(A, lo, hi)
out = []; t = time.time()
for d in range(D):
    r = milp(-X[d].astype(float), constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1), options={"time_limit": 10})
    sel = tuple(sorted(np.nonzero(r.x > 0.5)[0].tolist()))
    out.append([ids[k] for k in sel])
print(f"week {W}: {D} draws solved in {time.time() - t:.0f}s, {len({tuple(o) for o in out})} distinct lineups")
json.dump(dict(week=W, lineups=out), open(os.path.join(paths.cache("weekly"), f"simopt_{W}.json"), "w"))

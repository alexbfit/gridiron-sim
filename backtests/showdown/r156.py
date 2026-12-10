"""Round 156: RB-captain quota and no-kicker on the 2 lab fields. Round 152: min-uniq 1 vs 2 vs 3 on the 2 real lab fields. Was round 146 (Q146): R134's tight copies cap on the 2 real Showdown fields. argv tag. Full 10k + 4 blocks of 2.5k draws, near97 u1 with
model-copies cap none / 0.5 / 1 / 2 / 5 (live). Picks in real top 1% / 0.1%, best and 2nd-best rank, and picks in the top 1% that
the real field did not duplicate (real copies 0)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
tag = sys.argv[1]
z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; mc = z["model_copies"]; rc = z["real_copies"]; N = rc.sum(); agg = {}
for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
    nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    pos = np.array([p["pos"] for p in pl]); rbc = pos[z["L"][:, 0]] == "RB"; nk = (pos[z["L"]] == "K").sum(1)
    def quota(order, m, k, u=1, mask=None):
        a = pick(order, z, None, k, min_uniq=u, mask=m if mask is None else (m & mask)); sa = set(int(j) for j in a)
        return list(a) + [int(j) for j in pick(order, z, None, 150 + k, min_uniq=u, mask=mask) if int(j) not in sa][:150 - len(a)]
    for c in ("u1cap5", "rbcpt40 cap5", "noK cap5", "noK rbcpt40 cap5", "u1", "rbcpt40", "noK"):
        cm = (mc <= 5) if "cap" in c else np.ones(len(mc), bool); cm = cm & (nk == 0) if "noK" in c else cm
        p = np.asarray(quota(on, rbc, 40, 1, cm) if "rbcpt" in c else pick(on, z, None, 150, min_uniq=1, mask=cm)); r = z["rank"][p]; o = np.argsort(r); r, p = r[o], p[o]
        agg.setdefault(c, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1]), int(((r <= .01 * N) & (rc[p] == 0)).sum())))
for c, v in agg.items():
    a = np.array(v); print(f"{tag} cap {str(c):4} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].tolist()} | best {a[:,2].tolist()} | 2nd {a[:,3].tolist()} | top1% undup {a[:,4].mean():.1f}", flush=True)

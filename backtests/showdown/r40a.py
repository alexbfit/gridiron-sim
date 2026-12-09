"""Round 40a: real labs, near97 with salary ceilings 50000/49500/49000/48500/48000, with and without copies cap 5."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); rc = z["real_copies"].astype(float); sal = z["sal"]; mc = z["model_copies"]
    pl, X = replay.load_inputs(tag); X = X[:10000]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for cap in (None, 5):
            for mx in (50000, 49500, 49000, 48500, 48000):
                msk = (sal <= mx) if cap is None else (mc <= cap) & (sal <= mx)
                p = np.array(pick(o, z, None, 150, min_uniq=1, mask=msk)); r = z["rank"][p]; j = p[np.argmin(r)]
                agg.setdefault((cap, mx), []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
    for (cap, mx), v in agg.items():
        v = np.array(v); print(tag, f"copies cap {cap} sal<={mx}", f"best {v[:, 0].tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].tolist()}", flush=True)

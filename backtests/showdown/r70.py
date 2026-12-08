"""Round 70: q24 (max 1 captain per 6-set) combined with the live options on the real labs, full + 4 blocks:
near97 / p99 order x (no mask, copies cap 5, cap 5 + salary <= 49K) x (q24 off/on)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
def q24(o, z, m):
    seen, q = set(), []
    for j in o:
        if len(q) >= 150: break
        if m is not None and not m[j]: continue
        s6 = frozenset(int(x) for x in z["L"][j])
        if s6 in seen: continue
        seen.add(s6); q.append(int(j))
    return q
if __name__ == "__main__":
  for tag in ("2026-12-03", "2026-12-07"):
        z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; mc = z["model_copies"]; sal = z["sal"]; agg = {}
        for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
            nr, p99 = near_multi(XX, z["L"], fracs=(.97,)); orders = {"near97": np.lexsort((-z["mean"], -nr[.97].astype(float))), "p99": np.argsort(-p99)}
            for on, o in orders.items():
                for mn, m in (("none", None), ("cap5", mc <= 5), ("cap5+49K", (mc <= 5) & (sal <= 49000))):
                    for qn in ("off", "q24"):
                        p = pick(o, z, None, 150, min_uniq=1, mask=m) if qn == "off" else q24(o, z, m)
                        agg.setdefault((on, mn, qn), []).append(int(z["rank"][p].min()))
        for k, v in agg.items(): print(tag, *k, v, "median", int(np.median(v)), flush=True)

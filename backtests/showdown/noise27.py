"""Round 27: Showdown noise floor on the real labs. near97 u1, p99 u1, k3 u1 from 4 disjoint 2,500-sim blocks of the 10k
sims (plus the full 10k), 150 entries; best finish on the real field."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from kick13 import stats
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]
    res = {}
    for lab, XX in [("full 10k", X)] + [(f"block {b + 1}", X[b * 2500:(b + 1) * 2500]) for b in range(4)]:
        p99, k3, near = stats(XX, z["L"]); row = []
        for on, o in (("near97", np.lexsort((-z["mean"], -near))), ("p99", np.argsort(-p99)), ("k3", np.argsort(-k3))):
            p = pick(o, z, None, 150, min_uniq=1); r = z["rank"][p]; res.setdefault(on, []).append(int(r.min())) if lab != "full 10k" else None
            row.append(f"{on} {r.min():>5}")
        print(tag, f"{lab:9}", " | ".join(row), flush=True)
    for on, v in res.items(): print(tag, on, "blocks best finish", v, "median", int(np.median(v)))

"""Round 28: near threshold robustness and a 50/50 portfolio on 4 disjoint 2,500-sim blocks of the real labs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import orders
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; res = {}
    for b in range(4):
        for on, o in orders(z, X[b * 2500:(b + 1) * 2500]).items():
            p = pick(o, z, None, 150, min_uniq=1); r = z["rank"][p]; res.setdefault(on, []).append((int(r.min()), int((r <= 100).sum())))
    for on, v in res.items(): print(tag, f"{on:18} best by block {[x[0] for x in v]} median {int(np.median([x[0] for x in v]))} | top-100 lineups {[x[1] for x in v]}", flush=True)

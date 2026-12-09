"""RM13: does Showdown near97 (cap5) improve with more sim draws? Real labs, 10,000 stored draws: 4 x 2,500, 2 x 5,000, 1 x 10,000."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from near28 import near_multi
from rm7 import pick
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]; mc = z["model_copies"]
    for size in (2500, 5000, 10000):
        r = {"near97": [], "cap5": []}
        for a in range(0, 10000, size):
            nr, _ = near_multi(X[a:a + size], L, fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97]))
            for on, m in (("near97", None), ("cap5", mc <= 5)): r[on].append(int(z["rank"][np.array(pick(o, L, mask=m))].min()))
        print(tag, size, {k: (v, int(np.median(v))) for k, v in r.items()}, flush=True)

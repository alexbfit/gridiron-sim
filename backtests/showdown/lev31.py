"""Round 31: Showdown leverage. Rank by near97 / (1 + model_copies)^a (a 0.25/0.5/1) and near97 with soft copy caps
(model_copies <= 5, 10). Real labs, full 10k + 4 blocks, 150 entries, min-uniq 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; rc = z["real_copies"]; mc = z["model_copies"]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{b + 1}", X[b * 2500:(b + 1) * 2500]) for b in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); n97 = nr[.97].astype(float)
        rules = {"near97": (np.lexsort((-z["mean"], -n97)), None)}
        for a in (.25, .5, 1): rules[f"near/(1+copies)^{a}"] = (np.lexsort((-z["mean"], -(n97 / (1 + mc) ** a))), None)
        for c in (5, 10): rules[f"near97 copies<={c}"] = (np.lexsort((-z["mean"], -n97)), mc <= c)
        for on, (o, m) in rules.items():
            p = np.array(pick(o, z, None, 150, min_uniq=1, mask=m)); r = z["rank"][p]; j = p[np.argmin(r)]
            agg.setdefault(on, []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
    for on, v in agg.items():
        v = np.array(v); print(tag, f"{on:22} best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | copies per pick {v[:, 1].mean():.1f} | copies on best {v[:, 2].astype(int).tolist()}", flush=True)

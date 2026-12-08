"""Round 35: split portfolio near97 cap5 (k) + win_cal cap5 (150-k), k in 150/100/75/50/0. Real labs, full + 4 blocks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
from r34 import fieldstats
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; rc = z["real_copies"]; N = int(rc.sum()); mc = z["model_copies"]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); n97 = nr[.97].astype(float)
        win, _, _ = fieldstats(XX, z["L"], z, 4.0, 1.0, N)
        oA = np.lexsort((-z["mean"], -n97)); oB = np.lexsort((-n97, -win)); cap = mc <= 5
        for k in (150, 100, 75, 50, 0):
            pA = pick(oA, z, None, k, min_uniq=1, mask=cap) if k else []
            m = cap.copy(); m[pA] = False
            p = np.array(pA + pick(oB, z, None, 150 - k, min_uniq=1, mask=m)); r = z["rank"][p]; j = p[np.argmin(r)]
            agg.setdefault(k, []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
    for k, v in agg.items():
        v = np.array(v); print(tag, f"near{k}/win{150 - k}".ljust(16), f"best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].astype(int).tolist()}", flush=True)

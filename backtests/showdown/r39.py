"""Round 39: Showdown unused salary. Real copies by salary band; near97 cap5 with a salary ceiling. Real labs, full + 4 blocks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
BANDS = [(50000, 50001), (49500, 50000), (48500, 49500), (0, 48500)]
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); rc = z["real_copies"].astype(float); sal = z["sal"]; mc = z["model_copies"]
    N = rc.sum(); print(tag, "field share by band / mean real copies per lineup / lineups:")
    for lo, hi in BANDS:
        m = (sal >= lo) & (sal < hi); print(f"   {lo}-{hi - 1}: field {rc[m].sum() / N:.1%}  copies/lineup {rc[m].mean():.2f}  n {m.sum():,}  winners in band (rank<=10) {int(((z['rank'] <= 10) & m).sum())}")
    pl, X = replay.load_inputs(tag); X = X[:10000]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        if lab == "full":
            top = o[:150]
            for lo, hi in BANDS:
                m = (sal[top] >= lo) & (sal[top] < hi)
                if m.any(): print(f"   near97 top150 in {lo}-{hi - 1}: {m.sum()} lineups, mean real copies {rc[top][m].mean():.1f}")
        for mx in (None, 49800, 49500, 49000):
            msk = (mc <= 5) & (sal <= (mx or 50000))
            p = np.array(pick(o, z, None, 150, min_uniq=1, mask=msk)); r = z["rank"][p]; j = p[np.argmin(r)]
            agg.setdefault(mx, []).append((int(r.min()), float(rc[p].mean()), int(rc[j]), int(sal[j])))
    for k, v in agg.items():
        v = np.array(v); print(tag, f"cap5 sal<={k or 50000}", f"best {v[:, 0].tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].tolist()} | best sal {v[:, 3].tolist()}", flush=True)

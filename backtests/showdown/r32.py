"""Round 32: builder copies (jobs/showdown.py: min_sal 44000, field-1 rivals) vs lab model_copies (min_sal 42000, N);
agreement with real copies; copies-cap sweep 4/5/6/8 on full + 4 blocks, 150 entries, min-uniq 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
from scipy.stats import spearmanr
mode = sys.argv[1]
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); mc = z["model_copies"].astype(float); rc = z["real_copies"].astype(float); sal = z["sal"]
    if mode == "scale":
        lg = np.log(np.maximum(mc, 1e-30)); w = np.exp(lg - lg.max())
        ratio = w.sum() / w[sal >= 44000].sum()
        N = rc.sum()
        top = np.argsort(-mc)[:2000]; pos = rc > 0
        print(tag, f"field {int(N)}; builder/lab copies ratio (min-sal 44000 vs 42000, field-1 vs N) = {ratio * (N - 1) / N:.3f}; "
              f"lab lineups <44000: {(sal < 44000).mean():.1%}")
        print("  spearman model vs real: top-2000 model", round(spearmanr(mc[top], rc[top])[0], 3),
              "| lineups the field played", round(spearmanr(mc[pos], rc[pos])[0], 3))
        for lo, hi in [(0, 1), (1, 3), (3, 5), (5, 10), (10, 30), (30, 1e9)]:
            m = (mc >= lo) & (mc < hi)
            if m.any(): print(f"  model {lo}-{hi}: n {m.sum():,}  mean real {rc[m].mean():.2f}  real/model {rc[m].sum() / mc[m].sum():.2f}")
    else:
        pl, X = replay.load_inputs(tag); X = X[:10000]; agg = {}
        for lab, XX in [("full", X)] + [(f"b{b + 1}", X[b * 2500:(b + 1) * 2500]) for b in range(4)]:
            nr, _ = near_multi(XX, z["L"], fracs=(.97,)); n97 = nr[.97].astype(float); o = np.lexsort((-z["mean"], -n97))
            for c in (None, 4, 5, 6, 8):
                p = np.array(pick(o, z, None, 150, min_uniq=1, mask=None if c is None else mc <= c)); r = z["rank"][p]; j = p[np.argmin(r)]
                agg.setdefault(c, []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
        for c, v in agg.items():
            v = np.array(v); print(tag, f"cap {str(c):4} best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].astype(int).tolist()}", flush=True)

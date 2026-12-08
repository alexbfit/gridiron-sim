"""Round 33: fit field-model temperature T and salary penalty b (Poisson likelihood on real copies) on one real field,
apply to the other; near97 + copies<=5 cap, 150 entries, min-uniq 1, full + 4 blocks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
CAP = 50000
def copies(z, T, b, N):
    lg = (z["mean"] - z["mean"].max()) / T - (CAP - z["sal"]) / 1000 * b
    p = np.exp(lg - lg.max()); return p / p.sum() * N
def ll(z, T, b):
    rc = z["real_copies"].astype(float); N = rc.sum(); m = copies(z, T, b, N)
    return float((rc * np.log(m + 1e-12) - m).sum())
Z = {t: R.load(t) for t in ("2026-12-03", "2026-12-07")}
fit = {}
for t, z in Z.items():
    best = max(((T, b) for T in (2, 2.5, 3, 3.5, 4, 5, 6, 8, 10) for b in (0, .25, .5, .75, 1.0, 1.25, 1.5, 2.0, 3.0)), key=lambda q: ll(z, *q))
    fit[t] = best; print(t, "fit T,b =", best, "ll", round(ll(z, *best)), "vs default", round(ll(z, 4, .25)), flush=True)
mode = sys.argv[1] if len(sys.argv) > 1 else "fit"
if mode == "sweep":
    for tag, z in Z.items():
        other = [t for t in Z if t != tag][0]; T, b = fit[other]; rc = z["real_copies"]; N = float(rc.sum())
        mcs = {"T4 b1.0": copies(z, 4, 1.0, N)}
        pl, X = replay.load_inputs(tag); X = X[:10000]; agg = {}
        for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
            nr, _ = near_multi(XX, z["L"], fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
            for nm, mc in mcs.items():
                for c in (5,):
                    p = np.array(pick(o, z, None, 150, min_uniq=1, mask=mc <= c)); r = z["rank"][p]; j = p[np.argmin(r)]
                    agg.setdefault(f"{nm} cap{c}", []).append((int(r.min()), float(rc[p].mean()), int(rc[j])))
        for k, v in agg.items():
            v = np.array(v); print(tag, f"{k:28} best {v[:, 0].astype(int).tolist()} median {int(np.median(v[:, 0]))} | copies/pick {v[:, 1].mean():.1f} | on best {v[:, 2].astype(int).tolist()}", flush=True)

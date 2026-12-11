"""RM9 (Q25): re-weight Showdown sim draws toward the market's spread. Sim team fantasy-point share vs the market's implied
share: 12/3 KC 0.519 sim vs 0.517 market (KC -1.5, 43.5) -> moot. 12/7 DAL 0.476 sim vs 0.441 market (SEA -6, 51).
On 12/7: exponential tilt w_d ~ exp(theta * DAL share_d) so the weighted mean share hits 0.441 (full) or 0.4585 (half);
near97 counts weighted by w. near97 and near97 cap5, 150, min-uniq 1, full + 4 blocks. Median best rank."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import brentq
import replay, rules as R
from rm7 import pick
tag = "2026-12-07"; z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]; mc = z["model_copies"]; mean = z["mean"]
team = np.array([p["team"] for p in pl])
def wnear(XX, w, chunk=8000):
    S = XX.shape[0]; best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), chunk): best = np.maximum(best, replay.lscores(XX, L[a:a + chunk]).max(1))
    out = np.zeros(len(L))
    for a in range(0, len(L), chunk): out[a:a + chunk] = w @ (replay.lscores(XX, L[a:a + chunk]) >= .97 * best[:, None])
    return out
res = {}
for lab, sl in [("full", slice(0, 10000))] + [(f"b{k+1}", slice(k * 2500, (k + 1) * 2500)) for k in range(4)]:
    XX = X[sl]; a = XX[:, team == "DAL"].sum(1); sh = a / (a + XX[:, team == "SEA"].sum(1))
    for tgt in (None, .4585, .441):
        if tgt is None: w = np.ones(len(sh))
        else:
            th = brentq(lambda t: (np.exp(t * (sh - sh.mean())) * sh).sum() / np.exp(t * (sh - sh.mean())).sum() - tgt, -200, 200); w = np.exp(th * (sh - sh.mean()))
        w = w / w.sum() * len(w); n = wnear(XX, w); o = np.lexsort((-mean, -n))
        for cap in (False, True):
            p = np.array(pick(o, L, mask=(mc <= 5) if cap else None)); res.setdefault((tgt, cap), []).append(int(z["rank"][p].min()))
    print(lab, "ess", round(w.sum() ** 2 / (w ** 2).sum()), flush=True)
for (tgt, cap), v in res.items(): print(f"target {tgt} {'cap5' if cap else 'plain'}: best {v} median {int(np.median(v))}")

"""T3-113b: 2026 wk 3-13: QB model (q325 D table) vs our live blend proj, within-slate Spearman on main-slate QBs (t3lib week)."""
import sys, os, re, unicodedata, numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q325.py")).read().split("# labs:")[0]
exec(src)
r = []
for W in range(3, 14):
    b, P, M = week(W); rows = []
    for i, p in P.items():
        if p.get("pos") != "QB" or p.get("act") is None or (p.get("proj") or 0) < 8: continue
        m = D[(D.k == nk(p["name"])) & (D.season == 2026) & (D.week == W)]
        if len(m) != 1: continue
        rows.append((p["proj"], float(np.mean(M[i])) if i in M else np.nan, float(m.m.iloc[0]), p.get("act_fix", p["act"])))
    R = np.array(rows, float)
    r.append((W, len(R), stats.spearmanr(R[:, 0], R[:, 3])[0], stats.spearmanr(R[:, 1], R[:, 3])[0], stats.spearmanr(R[:, 2], R[:, 3])[0], stats.spearmanr(R[:, 0] + R[:, 2], R[:, 3])[0], stats.spearmanr(.75 * R[:, 0] + .25 * R[:, 2], R[:, 3])[0]))
Z = pd.DataFrame(r, columns=["W", "n", "blend", "sim", "model", "avg", "b75"]); print(Z.round(3)); print(Z.mean().round(3))
for c in ("model", "avg", "b75"):
    d = Z[c] - Z.blend; print(c, "vs blend %+.3f t %.1f" % (d.mean(), d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))))

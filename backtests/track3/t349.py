"""T3-49 (Q101): how likely did the sim think the real winner was? Per 2026 week: the real 1st-place lineup and the real
top 10 scored on the seed-7 matrix: k3, its percentile among the live 400 (seed 7), P(sim total >= winning total), vs the
same for our best kept-150 lineup (by actual) and the live 400's best by k3."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups
rows = []
for W in TUNE + HOLD:
    b, P, M = week(W); fl = field_lineups(W, P); fl.sort(key=lambda x: -x[1]); win = BARS[W]["first"]
    L = live(W, 7, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); kept = select(L, k3, 150)
    def stat(c):
        if not all(i in M for i in c): return None
        t = sum(np.asarray(M[i], float) for i in c); k = t.mean() + 3 * t.std()
        return dict(k3=k, pct=float((k3 < k).mean()), pwin=float((t >= win).mean()), mean=t.mean(), sd=t.std())
    w1 = stat(tuple(fl[0][0])); t10 = [stat(tuple(x[0])) for x in fl[:10]]; t10 = [x for x in t10 if x]
    ob = stat(L[kept[int(np.argmax(A[kept]))]]); top = stat(L[int(np.argmax(k3))])
    print(f"wk {W:2} win {win:.1f} | winner k3 {w1['k3']:.0f} pct {w1['pct']:.2f} P(>=win) {w1['pwin']:.4f} mean {w1['mean']:.0f} sd {w1['sd']:.0f}"
          f" | top10 med pct {np.median([x['pct'] for x in t10]):.2f} P {np.median([x['pwin'] for x in t10]):.4f}"
          f" | our best-actual k3 {ob['k3']:.0f} pct {ob['pct']:.2f} P {ob['pwin']:.4f} | k3#1 {top['k3']:.0f} P {top['pwin']:.4f}" if w1 else f"wk {W} winner has a player outside the matrix", flush=True)
    rows.append((W, w1, t10, ob, top))
import pickle; pickle.dump(rows, open(f"{C}/t349.pkl", "wb"))

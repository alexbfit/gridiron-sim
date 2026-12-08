"""T3-64: k in mean + k sd (2 / 3 live / 4 / 5) and cap 25 / 35 / 45% on all 2026 weeks 3-13, gap to the hindsight optimum
(adds 7, 9, 13 to the tuning weeks). Live 400 (wk 13 seeds 11/13 offline copy)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}; VS = [(k, c) for k in (2, 3, 4, 5) for c in (.25, .35, .45)]
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); A = act(L, P)
        for k, c in VS:
            sc = T.mean(0) + k * T.std(0)
            for N in (150, 50):
                kept = select(L, sc, N, c); out[(W, s, N, (k, c))] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, (k, c))] = A[kept[0:40:2]].max() - opt
for N in (150, 50, 20):
    row = []
    for V in VS:
        d = np.array([out[(W, s, N, V)] - out[(W, s, N, (3, .35))] for W in range(3, 14) for s in SEEDS])
        row.append(f"k{V[0]} c{int(V[1]*100)} {d.mean():+.1f}(t{d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f})")
    print(f"n {N}: " + " | ".join(row))
pickle.dump(out, open(f"{C}/t364.pkl", "wb"))

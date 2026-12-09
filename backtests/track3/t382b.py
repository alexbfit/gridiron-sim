"""T3-84b: entered-20 pick rule on 2026 weeks 3-13 (live 400 pools, gap to hindsight optimum). live = kept50[0:40:2]."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); k50 = select(L, k3, 50)
        for V, kept in {"live": k50[0:40:2], "top20": k50[:20], "sel20": select(L, k3, 20), "cap50": select(L, k3, 20, .5), "cap25": select(L, k3, 20, .25)}.items():
            out[(W, s, V)] = A[kept].max() - opt
for V in ("top20", "sel20", "cap50", "cap25"):
    d = np.array([out[(W, s, V)] - out[(W, s, "live")] for W in range(3, 14) for s in SEEDS])
    print(f"2026 n 20 {V}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")

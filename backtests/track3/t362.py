"""T3-62: QB-game floor (Q21, f 0.8 / 1.2) on every 2026 week 3-13 by best-of-n gap to the hindsight optimum (DK rules), so
weeks 7, 9, 13 (no stored field bars) count. Live 400 per seed (week 13: offline-copy 400 for seeds 11/13, live for 7)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t347.py")).read(); exec(src[src.index("def fsel"):src.index("FS = ")])
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    games = sorted({P[i]["game"] for i in M}); Gm = np.stack([sum(np.asarray(M[i], float) for i in M if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1]))
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for f in (0, .8, 1.2):
            for N in (150, 50):
                kept = fsel(L, k3, N, P, {g: np.ceil(p * N * f) for g, p in ptop.items()} if f else None); out[(W, s, N, f)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, f)] = A[kept[0:40:2]].max() - opt
    print(W, {f: round(np.mean([out[(W, s, 150, f)] for s in SEEDS]), 1) for f in (0, .8, 1.2)}, flush=True)
pickle.dump(out, open(f"{C}/t362.pkl", "wb"))
for N in (150, 50, 20):
    for f in (.8, 1.2):
        for lab, ws in (("old 3-12 w/ fields", (3, 4, 5, 6, 8, 10, 11, 12)), ("new 7, 9, 13", (7, 9, 13)), ("all", tuple(range(3, 14)))):
            d = np.array([out[(W, s, N, f)] - out[(W, s, N, 0)] for W in ws for s in SEEDS])
            print(f"n {N} f {f} {lab}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()}")

"""T3-94b: Q210 QB coverage floor on 2026 weeks 3-13 (live 400 pools, proj = pool blend), gap to hindsight optimum, 3 seeds."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
src = open(os.path.dirname(os.path.abspath(__file__)) + "/t394.py").read(); exec(src[src.index("def qsel"):src.index("for f in sorted")])
out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    qrank = sorted([i for i in M if P[i]["pos"] == "QB"], key=lambda i: -(P[i]["proj"] or 0))
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P); qof = [next(i for i in c if P[i]["pos"] == "QB") for c in L]; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
        for N in (150, 50):
            sel = {"live": select(L, k3, N), "K6m3": qsel(L, k3, N, qof, qrank[:6], .03), "K10m3": qsel(L, k3, N, qof, qrank[:10], .03), "K6m5": qsel(L, k3, N, qof, qrank[:6], .05)}
            for V, kept in sel.items():
                out[(W, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, V)] = A[kept[0:40:2]].max() - opt
for N in (150, 50, 20):
    for V in ("K6m3", "K6m5", "K10m3"):
        d = np.array([out[(W, s, N, V)] - out[(W, s, N, "live")] for (W, s, n_, v) in out if n_ == N and v == "live"])
        print(f"2026 n {N} {V}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")

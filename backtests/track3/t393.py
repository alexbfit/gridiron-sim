"""T3-93 (Q203 generation): pools generated on the re-sim old vs new matrices (genrs, 5 seeds), each ranked by k3 + 35% on its own
matrix; also cross arms. Gap to the hindsight optimum, weeks 3-13, n 150/50/20, paired new vs old."""
import os, sys, pickle, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    Ms = {a: resim(W, a) for a in ("old", "new")}
    for s in (7, 11, 13, 17, 19):
        pools = {}
        for a in ("old", "new"):
            f = f"{G}/genrs_{W}_{s}_400_{a}.pkl"
            if os.path.exists(f): pools[a] = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
        if len(pools) < 2: continue
        for pa, L in pools.items():
            A = act(L, P)
            for ra in ("old", "new"):
                T = tot(L, Ms[ra]); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = select(L, k3, N); out[(W, s, N, pa + "/" + ra)] = A[kept].max() - opt
                    if N == 50: out[(W, s, 20, pa + "/" + ra)] = A[kept[0:40:2]].max() - opt
pickle.dump(out, open(f"{C}/t393.pkl", "wb"))
for N in (150, 50, 20):
    for V in ("new/new", "old/new", "new/old"):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "old/old"]
        d = np.array([out[(W, s, N, V)] - out[(W, s, N, "old/old")] for W, s in ks])
        tune = np.array([out[(W, s, N, V)] - out[(W, s, N, "old/old")] for W, s in ks if W <= 8]); hold = np.array([out[(W, s, N, V)] - out[(W, s, N, "old/old")] for W, s in ks if W > 8])
        print(f"n {N} {V} vs old/old: all {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} | wk3-8 {tune.mean():+.2f} | wk9-13 {hold.mean():+.2f} (n {len(d)})")

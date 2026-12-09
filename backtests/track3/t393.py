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
                    kept = select(L, k3, N)
                    for n_, a in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                        t5 = float(np.sort(a)[-5:].mean()); t01 = int((a >= BARS[W]["top01"]).sum()) if W in BARS else -1
                        out[(W, s, n_, pa + "/" + ra)] = (a.max() - opt, t5, t01)
pickle.dump(out, open(f"{C}/t393.pkl", "wb"))
for N in (150, 50, 20):
    for V in ("new/new", "old/new", "new/old"):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "old/old"]
        r = []
        for k, name in ((0, "gap"), (1, "top5")):
            d = np.array([out[(W, s, N, V)][k] - out[(W, s, N, "old/old")][k] for W, s in ks])
            r.append(f"{name} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()}")
        kb = [(W, s) for W, s in ks if out[(W, s, N, V)][2] >= 0]
        r.append(f"top.1% {sum(out[(W, s, N, V)][2] for W, s in kb)} vs {sum(out[(W, s, N, 'old/old')][2] for W, s in kb)}")
        print(f"n {N} {V} vs old/old: " + " | ".join(r) + f" (n {len(ks)})")

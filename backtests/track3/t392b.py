"""T3-92b: re-rank replication on main's independent re-sim (seed 20261209): m_base vs m_new, live 400 pools, 3 seeds."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
from milp3 import setup, solve
out = {}
for W in range(3, 14):
    b, P, M = week(W); Ms = {a: resim(W, a) for a in ("m_base", "m_new")}
    S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        L = [c for c in L if all(i in Ms["m_base"] and i in Ms["m_new"] for i in c)]; A = act(L, P)
        for a in Ms:
            T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, a)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, a)] = A[kept[0:40:2]].max() - opt
for N in (150, 50, 20):
    d = np.array([out[(W, s, N, "m_new")] - out[(W, s, N, "m_base")] for (W, s, n_, v) in out if n_ == N and v == "m_new"])
    print(f"re-rank n {N} m_new vs m_base: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")

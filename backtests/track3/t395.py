"""T3-95 (Q212): rank the genrs 'old' pools (5 seeds) and the live 400 pools by k3 + 35% on re-sim old / new / bump / split /
splitbump matrices. Metrics vs old: gap to optimum, top-5 mean, top-0.1% hits (weeks with bars)."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; ARMS = ("old", "new", "bump", "split", "splitbump"); out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    Ms = {a: resim(W, a) for a in ARMS}
    for src in ("gen", "live"):
        for s in ((7, 11, 13, 17, 19) if src == "gen" else SEEDS):
            if src == "gen":
                f = f"{G}/genrs_{W}_{s}_400_old.pkl"
                if not os.path.exists(f): continue
                L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
            else:
                try: L = live(W, s, M)
                except FileNotFoundError: continue
            L = [c for c in L if all(all(i in Ms[a] for i in c) for a in ARMS)]; A = act(L, P)
            for a in ARMS:
                T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = select(L, k3, N)
                    for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                        out[(src, W, s, n_, a)] = (x.max() - opt, float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else -1)
pickle.dump(out, open(f"{C}/t395.pkl", "wb"))
for src in ("gen", "live"):
    for N in (150, 50, 20):
        for a in ARMS[1:]:
            ks = [(W, s) for (sr, W, s, n_, v) in out if sr == src and n_ == N and v == "old"]; r = []
            for k, nm in ((0, "gap"), (1, "top5")):
                d = np.array([out[(src, W, s, N, a)][k] - out[(src, W, s, N, "old")][k] for W, s in ks])
                r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
            kb = [(W, s) for W, s in ks if out[(src, W, s, N, a)][2] >= 0]
            r.append(f"top.1% {sum(out[(src, W, s, N, a)][2] for W, s in kb)} vs {sum(out[(src, W, s, N, 'old')][2] for W, s in kb)}")
            print(f"{src} n {N} {a:9} " + " | ".join(r) + f" (n {len(ks)})")

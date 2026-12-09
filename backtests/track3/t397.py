"""T3-97 (Q256): spread stretch on top of the Q203 fix: Y = mean + k (x - mean) per player on the re-sim 'new' matrix, arms
all1.1 (non-DST x1.1), wr1.25 (WR only). Rank genrs old pools (5 seeds) and live pools by k3 + 35%, vs plain 'new'. Metrics gap /
top5 / top-0.1% hits. Means unchanged."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
def stretch(M, P, k, which):
    Y = {}
    for i, x in M.items():
        p = P.get(i, {}).get("pos")
        Y[i] = (x.mean() + k * (x - x.mean())).astype(np.float32) if (which == "all" and p != "DST") or (which == "WR" and p == "WR") else x
    return Y
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    Mn = resim(W, "new"); Ms = {"new": Mn, "all1.1": stretch(Mn, P, 1.1, "all"), "wr1.25": stretch(Mn, P, 1.25, "WR")}
    for src in ("gen", "live"):
        for s in ((7, 11, 13, 17, 19) if src == "gen" else SEEDS):
            if src == "gen":
                f = f"{G}/genrs_{W}_{s}_400_old.pkl"
                if not os.path.exists(f): continue
                L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
            else:
                try: L = live(W, s, M)
                except FileNotFoundError: continue
            L = [c for c in L if all(i in Mn for i in c)]; A = act(L, P)
            for a, MM in Ms.items():
                T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = select(L, k3, N)
                    for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                        out[(src, W, s, n_, a)] = (x.max() - opt, float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else -1)
for src in ("gen", "live"):
    for N in (150, 50, 20):
        for a in ("all1.1", "wr1.25"):
            ks = [(W, s) for (sr, W, s, n_, v) in out if sr == src and n_ == N and v == "new"]; r = []
            for k, nm in ((0, "gap"), (1, "top5")):
                d = np.array([out[(src, W, s, N, a)][k] - out[(src, W, s, N, "new")][k] for W, s in ks])
                r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
            kb = [(W, s) for W, s in ks if out[(src, W, s, N, a)][2] >= 0]
            r.append(f"top.1% {sum(out[(src, W, s, N, a)][2] for W, s in kb)} vs {sum(out[(src, W, s, N, 'new')][2] for W, s in kb)}")
            print(f"{src} n {N} {a:7} vs new: " + " | ".join(r) + f" (n {len(ks)})")

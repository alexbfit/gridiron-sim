"""T3-99b: g5 share on 2026 weeks 3-13: live 400 pool with its last 15% / 30% replaced by geng5 candidates (120, same seed),
k3 + 35% on the live matrix; gap to the hindsight optimum, top-5 mean, top-0.1% hits (weeks with bars); n 150/50/20."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); av = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = av[list(solve(S, av))].sum()
    for s in SEEDS:
        f = f"{G}/geng5_{W}_{s}_120.pkl"
        if not os.path.exists(f): continue
        try: Lb = [tuple(sorted(c)) for c in live(W, s, M)]
        except FileNotFoundError: continue
        Lr = [tuple(sorted(c)) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]
        pools = {"base": Lb}
        for sh in (15, 30):
            k = round(len(Lb) * sh / 100); pools[f"s{sh}"] = list(dict.fromkeys(Lb[:len(Lb) - k] + Lr[:k]))
        for V, L in pools.items():
            A = act(L, P); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                    out[(W, s, n_, V)] = (x.max() - opt, float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else -1, float(x.mean()))
pickle.dump(out, open(f"{C}/t399b.pkl", "wb"))
for N in (150, 50, 20):
    for V in ("s15", "s30"):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "base"]; r = []
        for k, nm in ((0, "gap"), (1, "top5"), (3, "mean")):
            d = np.array([out[(W, s, N, V)][k] - out[(W, s, N, "base")][k] for W, s in ks])
            r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
        kb = [(W, s) for W, s in ks if out[(W, s, N, V)][2] >= 0]
        r.append(f"top.1% {sum(out[(W, s, N, V)][2] for W, s in kb)} vs {sum(out[(W, s, N, 'base')][2] for W, s in kb)}")
        print(f"2026 n {N} {V} vs live: " + " | ".join(r) + f" (n {len(ks)})")

"""T3-55: candidate randomness z 0.30 vs 0.15 on the real 2026 fields, both pools regenerated with the offline builder copy
(genz.py = roadmap/gen.py, RM3), seeds 7/11/13, 400 candidates, k3 on the seed-7 matrix + 35% cap, n 150 / 50 / entered 20;
also vs the stored live 400 as a check that the copy matches."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        pools = {"live": live(W, s, M)}
        for z in (.15, .3):
            f = f"{G}/genz_{W}_{s}_400_{z}.pkl"
            if os.path.exists(f): pools[f"z{z}"] = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]
        for V, L in pools.items():
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t355.pkl", "wb")); summary(out, ("live", "z0.15", "z0.3"), Ns=(150, 50, 20))

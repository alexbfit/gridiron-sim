"""T3-56 (Q120): classic candidates generated on the game-pace-corrected sim (opp offense corr 0.22, gfmat). Arms (pool/rank
matrix): base/base (genz z 0.15, = live copy), base/gf (R120-style re-rank), gf/gf (generate and rank on the corrected sim),
gf/base. k3 + 35%, n 150 / 50 / entered 20, seeds 7/11/13, real 2026 fields. Also the bring-back position mix of the kept 50."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}; mix = collections.defaultdict(collections.Counter)
for W in TUNE + HOLD:
    b, P, M = week(W); MG = pickle.load(open(f"{C}/gfmat_{W}.pkl", "rb"))
    for s in SEEDS:
        pools = {"base": f"{G}/genz_{W}_{s}_400_0.15.pkl", "gf": f"{G}/gengf_{W}_{s}_400_0.15.pkl"}
        for pn, f in pools.items():
            if not os.path.exists(f): continue
            L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]; A = act(L, P)
            for rn, MM in (("base", M), ("gf", MG)):
                V = f"{pn}/{rn}"; T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
                for N in (150, 50):
                    kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                    if N == 50:
                        out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
                        for j in kept:
                            q = next(i for i in L[j] if P[i]["pos"] == "QB"); mix[V].update(P[i]["pos"] for i in L[j] if P[i]["team"] == P[q]["opp"] and P[i]["pos"] != "DST")
pickle.dump(out, open(f"{C}/t356.pkl", "wb")); summary(out, ("base/base", "base/gf", "gf/gf", "gf/base"), Ns=(150, 50, 20))
for V, c in mix.items(): print(V, "bring-back players by pos:", dict(c))

"""T3-61 (Q116): projection-ensemble pool. Union of three 134-candidate sub-pools from the offline builder copy, each generated
on a different projection: blend (live), baseline (slate_projections_history method 'baseline', last snapshot before the sim
run), props (pool props, blend where missing); p85 shifted with the mean. Ranked by the common k3 on the stored seed-7 matrix,
35% cap. Vs the 400 blend-only copy pool (T3-55 z 0.15, same seeds). Weeks 4-6 tune, 8-12 hold (no week 3 history)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}; ov = []
for W in (4, 5, 6) + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        ld = lambda f: [tuple(sorted(c)) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]
        pools = {"blend400": ld(f"{G}/genz_{W}_{s}_400_0.15.pkl")}
        subs = {m: ld(f"{G}/genens_{W}_{s}_134_{m}.pkl") for m in ("blend", "baseline", "props")}
        pools["ens"] = list(dict.fromkeys(subs["blend"] + subs["baseline"] + subs["props"]))
        pools["base+props"] = list(dict.fromkeys(subs["baseline"] + subs["props"] + subs["blend"][:0]))
        ov.append((len(pools["ens"]), len(set(subs["baseline"]) & set(subs["blend"])), len(set(subs["props"]) & set(subs["blend"]))))
        for V, L in pools.items():
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t361.pkl", "wb"))
import t3lib; t3lib.TUNE = (4, 5, 6); summary(out, ("blend400", "ens", "base+props"), Ns=(150, 50, 20))
print("ens size / baseline-blend overlap / props-blend overlap:", ov)

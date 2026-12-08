"""T3-65: T3-55 (z 0.30) and T3-56 (gf generation) re-read on 5 seeds (7/11/13/17/19) per arm, base = copy z 0.15 at the same
5 seeds (RM38 noise check). Real 2026 fields, k3 + 35%."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; S5 = (7, 11, 13, 17, 19); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); MG = pickle.load(open(f"{C}/gfmat_{W}.pkl", "rb"))
    for s in S5:
        arms = {"z0.15": (f"{G}/genz_{W}_{s}_400_0.15.pkl", M), "z0.3": (f"{G}/genz_{W}_{s}_400_0.3.pkl", M), "gf/gf": (f"{G}/gengf_{W}_{s}_400_0.15.pkl", MG), "gf/base": (f"{G}/gengf_{W}_{s}_400_0.15.pkl", M)}
        for V, (f, MM) in arms.items():
            if not os.path.exists(f): continue
            L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]; T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t365.pkl", "wb")); summary(out, ("z0.15", "z0.3", "gf/gf", "gf/base"), Ns=(150, 50, 20), seeds=S5)
for V in ("z0.3", "gf/gf", "gf/base"):
    for N in (150, 50, 20):
        r = []
        for lab, ws in (("tune", TUNE), ("hold", HOLD)):
            d = np.array([out[(W, s, N, V)][0] - out[(W, s, N, "z0.15")][0] for W in ws for s in S5 if (W, s, N, V) in out])
            r.append(f"{lab} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()}")
        print(V, N, " | ".join(r))

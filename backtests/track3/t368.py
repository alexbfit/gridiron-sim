"""T3-68: sim recalibration to SaberSim means (2026). Each player's draws rescaled by SS mean / our mean (ss) or by the 50/50
average (avg). Arms: re-rank the base copy pools on the rescaled matrix (rr-ss, rr-avg), and pools generated + ranked on it
(gen-ss, gen-avg). Base = copy z 0.15 ranked on our matrix. 5 seeds 7/11/13/17/19, real 2026 fields, k3 + 35%."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; S5 = (7, 11, 13, 17, 19); SS = pickle.load(open(f"{C}/ss_means.pkl", "rb")); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); Ms = {}
    for m in ("ss", "avg"):
        Ms[m] = {}
        for i in M:
            a = SS[W].get(i, P[i]["proj"]); a = a if m == "ss" else (a + P[i]["proj"]) / 2
            Ms[m][i] = np.asarray(M[i], float) * (a / max(np.mean(M[i]), .1))
    ld = lambda f: [tuple(c) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]
    for s in S5:
        base = ld(f"{G}/genz_{W}_{s}_400_0.15.pkl")
        arms = {"base": (base, M), "rr-ss": (base, Ms["ss"]), "rr-avg": (base, Ms["avg"])}
        for m in ("ss", "avg"):
            f = f"{G}/genss_{W}_{s}_400_{m}.pkl"
            if os.path.exists(f): arms[f"gen-{m}"] = (ld(f), Ms[m])
        for V, (L, MM) in arms.items():
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
VS = ("base", "rr-ss", "rr-avg", "gen-ss", "gen-avg")
pickle.dump(out, open(f"{C}/t368.pkl", "wb")); summary(out, VS, Ns=(150, 50, 20), seeds=S5)
for V in VS[1:]:
    for N in (150, 50, 20):
        r = []
        for lab, ws in (("tune", TUNE), ("hold", HOLD)):
            d = np.array([out[(W, s, N, V)][0] - out[(W, s, N, "base")][0] for W in ws for s in S5 if (W, s, N, V) in out])
            if len(d) > 1: r.append(f"{lab} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")
        print(V, N, " | ".join(r))

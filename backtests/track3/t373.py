"""T3-73: re-rank on props-only means (props where present, blend otherwise) and the 50/50 props + blend. Was T3-71 (Q159): re-rank on draws rescaled to the DISTILLED SaberSim mean (cross-fitted per position from our blend, props,
salary, pool ownership, sim sd; T3-70) and to the 50/50 of ours + distilled. Same setup as T3-68a (copy pools z 0.15, 5 seeds,
real 2026 fields), plus rr-avg (real SS) for reference."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; S5 = (7, 11, 13, 17, 19); SS = pickle.load(open(f"{C}/ss_means.pkl", "rb")); DI = pickle.load(open(f"{C}/dist_means.pkl", "rb")); out = {}
def resc(M, P, tgt): return {i: np.asarray(M[i], float) * (tgt(i) / max(np.mean(M[i]), .1)) for i in M}
for W in TUNE + HOLD:
    b, P, M = week(W)
    Ms = {"base": M, "rr-avg": resc(M, P, lambda i: (SS[W].get(i, P[i]["proj"]) + P[i]["proj"]) / 2),
          "rr-props": resc(M, P, lambda i: P[i].get("props") or P[i]["proj"]), "rr-pavg": resc(M, P, lambda i: ((P[i].get("props") or P[i]["proj"]) + P[i]["proj"]) / 2)}
    for s in S5:
        L = [tuple(c) for c in pickle.load(open(f"{G}/genz_{W}_{s}_400_0.15.pkl", "rb"))["cands"] if all(i in M for i in c)]; A = act(L, P)
        for V, MM in Ms.items():
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
pickle.dump(out, open(f"{C}/t373.pkl", "wb"))
for V in ("rr-props", "rr-pavg"):
    for N in (150, 50, 20):
        r = []
        for lab, ws in (("tune", TUNE), ("hold", HOLD)):
            d = np.array([out[(W, s, N, V)][0] - out[(W, s, N, "base")][0] for W in ws for s in S5])
            r.append(f"{lab} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()}")
        print(V, N, " | ".join(r))

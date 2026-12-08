"""T3-74: the market-shift re-rank on all 2026 weeks 3-13 by gap to the hindsight optimum (adds 7, 9, 13; 13 is the only week
after the live blend's tuning). rr-avg (50/50 ours + SaberSim), rr-ss, rr-props, rr-pavg. Live 400 (wk 13: copy for 11/13)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; SS = pickle.load(open(f"{C}/ss_means.pkl", "rb")); out = {}
def resc(M, tgt): return {i: np.asarray(M[i], float) * (tgt(i) / max(np.mean(M[i]), .1)) for i in M}
VS = ("base", "rr-avg", "rr-ss", "rr-props", "rr-pavg")
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    pr = lambda i: P[i].get("props") or P[i]["proj"]
    Ms = {"base": M, "rr-avg": resc(M, lambda i: (SS[W].get(i, P[i]["proj"]) + P[i]["proj"]) / 2), "rr-ss": resc(M, lambda i: SS[W].get(i, P[i]["proj"])),
          "rr-props": resc(M, pr), "rr-pavg": resc(M, lambda i: (pr(i) + P[i]["proj"]) / 2)}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        A = act(L, P)
        for V in VS:
            T = tot(L, Ms[V]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, V)] = A[kept[0:40:2]].max() - opt
    print(W, {V: round(np.mean([out[(W, s, 150, V)] - out[(W, s, 150, "base")] for s in SEEDS]), 1) for V in VS[1:]}, flush=True)
pickle.dump(out, open(f"{C}/t374.pkl", "wb"))
for V in VS[1:]:
    for N in (150, 50, 20):
        r = []
        for lab, ws in (("3-6", (3, 4, 5, 6)), ("7-12", (7, 8, 9, 10, 11, 12)), ("13", (13,)), ("all", tuple(range(3, 14)))):
            d = np.array([out[(W, s, N, V)] - out[(W, s, N, "base")] for W in ws for s in SEEDS])
            r.append(f"{lab} {d.mean():+.1f} t{d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
        print(V, N, " | ".join(r))

"""T3-61b (Q116 extension): ensemble vs blend-only pools on all 2026 weeks with a baseline snapshot (4-13), graded by best-of-n
gap to the hindsight optimum (DK rules, milp3) so weeks 7, 9, 13 count (no stored field bars). k3 + 35%, seeds 7/11/13."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}
for W in range(4, 14):
    if W == 3: continue
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    for s in SEEDS:
        ld = lambda f: [tuple(sorted(c)) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]
        f400 = f"{G}/genz_{W}_{s}_400_0.15.pkl" if os.path.exists(f"{G}/genz_{W}_{s}_400_0.15.pkl") else f"{G}/genens_{W}_{s}_400_blend.pkl"
        subs = {m: ld(f"{G}/genens_{W}_{s}_134_{m}.pkl") for m in ("blend", "baseline", "props")}
        pools = {"blend400": ld(f400), "ens": list(dict.fromkeys(subs["blend"] + subs["baseline"] + subs["props"])), "base+props": list(dict.fromkeys(subs["baseline"] + subs["props"]))}
        for V, L in pools.items():
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, V)] = A[kept[0:40:2]].max() - opt
    print(W, f"opt {opt:.1f}", {V: round(np.mean([out[(W, s, 150, V)] - out[(W, s, 150, "blend400")] for s in SEEDS]), 1) for V in ("ens", "base+props")}, flush=True)
pickle.dump(out, open(f"{C}/t361b.pkl", "wb"))
for V in ("ens", "base+props"):
    for N in (150, 50, 20):
        for lab, ws in (("wk4-7", (4, 5, 6, 7)), ("wk8-13", (8, 9, 10, 11, 12, 13)), ("all", tuple(range(4, 14)))):
            d = np.array([out[(W, s, N, V)] - out[(W, s, N, "blend400")] for W in ws for s in SEEDS])
            print(f"{V} n {N} {lab}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()}")

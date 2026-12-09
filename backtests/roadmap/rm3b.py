"""RM3b: pool size vs seed diversity, seed 7 only (one 1,000 run per week; 2,000 was too slow). Pools: live 400 (seed 7),
g400 (offline, seed 7), g1000 (offline single seed, 1,000), g1000[:400], u3 (offline 7/11/13 union, ~1,175). k3 + 35%;
n 150, n 50, Sunday 20 (build 50, enter every other). Paired per week vs live seed 7."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen"
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
gl = lambda W, s, n: pickle.load(open(f"{G}/gen_{W}_{s}_{n}.pkl", "rb"))["cands"]
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
VS = ("live", "g400", "g1000[:400]", "g1000", "u3"); out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = 2000
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    g1 = gl(W, 7, 1000)
    pools = {"live": [tuple(c) for c in b7["cands"] if len(c) == 9], "g400": gl(W, 7, 400), "g1000[:400]": g1[:400], "g1000": g1,
             "u3": list(dict.fromkeys(tuple(sorted(c)) for t in (7, 11, 13) for c in gl(W, t, 400)))}
    for V, cands in pools.items():
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1); key = T.mean(0) + 3 * T.std(0); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        for N in (150, 50, "sun20"):
            k = sel(key, cands, 50 if N == "sun20" else N); k = k[0:40:2] if N == "sun20" else k
            out[(W, N, V)] = (A[k].max() - bars[W]["first"], A[k].mean(), A.max() - bars[W]["first"], len(cands))
for N in (150, 50, "sun20"):
    for V in VS:
        r = []
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
            dw = np.array([out[(W, N, V)][0] - out[(W, N, "live")][0] for W in ws]); dm = np.mean([out[(W, N, V)][1] - out[(W, N, "live")][1] for W in ws])
            r.append(f"{lab} {np.mean([out[(W, N, V)][0] for W in ws]):+.1f} paired {dw.mean():+.1f} (+{(dw > 1e-9).sum()}/-{(dw < -1e-9).sum()}) avgpts {dm:+.1f} poolbest {np.mean([out[(W, N, V)][2] for W in ws]):+.1f}")
        print(f"n {N!s:5} {V:12} size {np.mean([out[(W, N, V)][3] for W in (3,4,5,6,8,10,11,12)]):5.0f} | " + " | ".join(r))

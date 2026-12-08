"""RM18 (Q61): sim DST-own links are +0.10/+0.13 (QB / RB1) vs real -0.06/-0.03 (weeks 3-13, n 236); opp links match
(-0.37 vs -0.37, -0.25 vs -0.31). Re-correlate DST only: DST' = DST - beta * z(own offense total), beta from the regression,
rescaled to the original mean and sd. Then k3 + 35% on the live 400: n 150, n 50, Sunday 20 (build 50, enter every other)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    M2 = {i: np.asarray(v, float) for i, v in M.items()}
    for d in [i for i in M if P[i]["pos"] == "DST"]:
        own = sum(M2[i] for i in M if P[i]["team"] == P[d]["team"] and P[i]["pos"] != "DST")
        if np.isscalar(own) or own.std() == 0: continue
        z = (own - own.mean()) / own.std(); x = M2[d]; beta = np.cov(x, z)[0, 1]; y = x - beta * z
        M2[d] = (y - y.mean()) / max(y.std(), 1e-9) * x.std() + x.mean()
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
        A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        for V, MM in (("live", {i: np.asarray(v, float) for i, v in M.items()}), ("dstfix", M2)):
            T = np.stack([sum(MM[i] if i in MM else np.full(S, P[i]["proj"]) for i in c) for c in cands], 1); key = T.mean(0) + 3 * T.std(0)
            for N in (150, 50, "sun20"):
                k = sel(key, cands, 50 if N == "sun20" else N); k = k[0:40:2] if N == "sun20" else k
                out[(W, s, N, V)] = A[k].max() - bars[W]["first"]
for N in (150, 50, "sun20"):
    r = []
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
        dw = np.array([np.mean([out[(W, s, N, "dstfix")] - out[(W, s, N, "live")] for s in (7, 11, 13)]) for W in ws])
        r.append(f"{lab} live {np.mean([out[(W, s, N, 'live')] for W in ws for s in (7, 11, 13)]):+.1f} fix paired {dw.mean():+.1f} (wks+ {(dw > 1e-9).sum()}, wks- {(dw < -1e-9).sum()})")
    print(f"n {N!s:5} " + " | ".join(r))

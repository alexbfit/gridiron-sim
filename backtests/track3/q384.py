"""T3-141 (Q384): apply the empirical role copula (q384a, nflverse 2021-23) to the stored 2026 matrices, marginals kept.
Arms: q384_emp (empirical roles; DST / deeper roles fall back to t375's hand cor()), q384_hand (t375 cor() for every pair, control).
Gaussian copula per game; each player's own draws are re-ordered by the rank of his latent. Usage: python q384.py t406|t409|diag arms"""
import os, sys, runpy, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rslib, t3lib
from _t375cor import cor
EMP = pickle.load(open("/home/user/nfv/q384_cop.pkl", "rb")); CAP = {"QB": 1, "RB": 2, "WR": 3, "TE": 1}
_orig = rslib.resim; _cache = {}
def roles(P, ids):
    out = {}
    for i in ids:
        p = P[i]; out[i] = dict(pos=p["pos"], team=p["team"], opp=p.get("opp"), rk=sum(1 for j in ids if P[j]["team"] == p["team"] and P[j]["pos"] == p["pos"] and (P[j].get("proj") or 0) > (p.get("proj") or 0)))
    return out
def rho(a, b, mode):
    if mode == "emp" and a["pos"] in CAP and b["pos"] in CAP and a["rk"] < CAP[a["pos"]] and b["rk"] < CAP[b["pos"]]:
        ra, rb = a["pos"] + str(a["rk"] + 1), b["pos"] + str(b["rk"] + 1)
        return EMP.get(("same" if a["team"] == b["team"] else "opp", ra, rb), cor(a, b))
    return cor(a, b)
def transform(P, M, mode, seed):
    ids = [i for i in M if i in P]; n = len(M[ids[0]]); rng = np.random.default_rng(seed); X = dict(M); R0 = roles(P, ids)
    games = {}
    for i in ids: games.setdefault(P[i]["game"], []).append(i)
    for g, gi in games.items():
        k = len(gi); R = np.eye(k)
        for a in range(k):
            for b in range(a + 1, k): R[a, b] = R[b, a] = rho(R0[gi[a]], R0[gi[b]], mode)
        w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(R)); R = R / d[:, None] / d[None, :]
        Z = rng.standard_normal((n, k)) @ np.linalg.cholesky(R).T
        for c, i in enumerate(gi): X[i] = np.sort(M[i])[np.argsort(np.argsort(Z[:, c]))]
    return X
def resim(W, arm):
    if not arm.startswith("q384_"): return _orig(W, arm)
    if (W, arm) in _cache: return _cache[(W, arm)]
    b, P, M = t3lib.week(W); X = M if arm == "q384_live" else transform(P, M, arm[5:], 2000 + W); _cache.clear(); _cache[(W, arm)] = X; return X
rslib.resim = resim
if __name__ == "__main__":
    tool = sys.argv[1]
    if tool == "diag":   # realized role links in the live matrix vs empirical
        acc = {}
        for W in range(3, 14):
            b, P, M = t3lib.week(W); ids = [i for i in M if i in P]; R0 = roles(P, ids)
            for i in ids:
                for j in ids:
                    if i >= j or P[i]["game"] != P[j]["game"]: continue
                    a, c = R0[i], R0[j]
                    if not (a["pos"] in CAP and c["pos"] in CAP and a["rk"] < CAP[a["pos"]] and c["rk"] < CAP[c["pos"]]): continue
                    k = ("same" if a["team"] == c["team"] else "opp",) + tuple(sorted([a["pos"] + str(a["rk"] + 1), c["pos"] + str(c["rk"] + 1)]))
                    from scipy.stats import spearmanr
                    acc.setdefault(k, []).append(spearmanr(M[i][:2000], M[j][:2000])[0])
        for k in sorted(acc): print(k, f"live {np.mean(acc[k]):+.2f}  emp {EMP[(k[0], k[1], k[2])]:+.2f}  n {len(acc[k])}")
        sys.exit()
    sys.argv = [tool + ".py"] + sys.argv[2:]; runpy.run_path(tool + ".py", run_name="__main__")

"""RM14 (own idea, follows RM6/RM13): emulate more sim draws for classic. Fit a Gaussian copula to the 2,000 stored draws
(normal scores of each player's ranks; correlation matrix shrunk 10% to identity) and draw 8,000 more, mapped back through each
player's empirical quantiles. k3 + 35% cap on: 1,000 real | 2,000 real | 2,000 real + 8,000 copula (10k) | 2,000 copula only.
If the extended set helps at n 50 on tune and hold, real 10,000 draws likely help more. Live 400, seeds 7/11/13."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import norm, rankdata
from multiprocessing import Pool
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def week(W):
    rng = np.random.default_rng(W)
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    pools = {s: (b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))) for s in (7, 11, 13)}
    pid = sorted({i for b in pools.values() for c in b["cands"] if len(c) == 9 for i in c})
    X = np.stack([np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"]) for i in pid], 1)
    var = X.std(0) > 1e-9; Z = np.zeros_like(X); Z[:, var] = norm.ppf((rankdata(X[:, var], axis=0) - .5) / S)
    R = np.corrcoef(Z[:, var], rowvar=False); R = .9 * R + .1 * np.eye(len(R))
    G = rng.multivariate_normal(np.zeros(len(R)), R, size=8000, method="cholesky"); U = norm.cdf(G)
    Xn = np.repeat(X[:1], 8000, 0).copy(); Xs = np.sort(X[:, var], 0)
    Xn[:, var] = np.take_along_axis(Xs, np.minimum((U * S).astype(int), S - 1), 0)
    sets = {"1000": X[:1000], "2000": X, "10k_ext": np.vstack([X, Xn]), "2000_cop": Xn[:2000]}
    pk = {i: k for k, i in enumerate(pid)}; res = {}
    for s, b in pools.items():
        cands = [tuple(c) for c in b["cands"] if len(c) == 9]; B = np.zeros((len(pid), len(cands)))
        for j, c in enumerate(cands):
            for i in c: B[pk[i], j] = 1
        A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        for k, XX in sets.items():
            T = XX @ B; key = T.mean(0) + 3 * T.std(0)
            for N in (150, 50, 20): res[(s, N, k)] = A[sel(key, cands, N)].max() - bars[W]["first"]
    print(W, "done", flush=True); return W, res
if __name__ == "__main__":
    with Pool(2) as pool: out = dict(pool.map(week, (3, 4, 5, 6, 8, 10, 11, 12)))
    for N in (150, 50, 20):
        for k in ("1000", "2000", "10k_ext", "2000_cop"):
            r = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                dw = np.array([np.mean([out[W][(s, N, k)] - out[W][(s, N, "2000")] for s in (7, 11, 13)]) for W in ws])
                r.append(f"{lab} {np.mean([out[W][(s, N, k)] for W in ws for s in (7, 11, 13)]):+.1f} vs 2000 {dw.mean():+.1f} (wks+ {int((dw > 1e-9).sum())}, wks- {int((dw < -1e-9).sum())})")
            print(f"n {N:3} {k:9} " + " | ".join(r))

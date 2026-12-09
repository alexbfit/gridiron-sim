"""T3-87: re-correlate the LIVE 2026 sim to the real 2024-25 role-pair links (roadmap Q157 table; 2026 is out of sample).
Per week: copula-scale corr C of the live matrix; target R = C + (real24/25 mean - live category mean) for same-game pairs; PSD fix;
draw a Gaussian copula with R and reorder each player's own draws by its ranks (marginals unchanged). Arm 'ic0' = same reorder
with R = C (pure resampling control). Rank the live 400 pools by k3 + 35%, grade gap to the hindsight optimum, weeks 3-13, 3 seeds."""
import os, sys, pickle, numpy as np, collections, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
from scipy import stats
exec(open(os.path.dirname(os.path.abspath(__file__)) + "/t386.py").read().split("sim = collections")[0].split('from scipy import stats')[1])
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"
SKIP = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else set()   # categories to leave alone
def recor(M, P, ids, delta, seed):
    X = np.stack([np.asarray(M[i], float) for i in ids], 1); D, n = X.shape
    Z = stats.norm.ppf((stats.rankdata(X, axis=0) - .5) / D); Cc = np.nan_to_num(np.corrcoef(Z.T)); np.fill_diagonal(Cc, 1); R = Cc.copy()
    if delta is not None:
        for x in range(n):
            for y in range(x + 1, n):
                px, py = P[ids[x]], P[ids[y]]
                if px["game"] == py["game"]: R[x, y] = R[y, x] = np.clip(Cc[x, y] + delta.get(cat(px, py), 0), -.95, .95)
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-4, None)) @ V.T; d = np.sqrt(np.diag(R)); R = R / d[:, None] / d[None, :]
    E = np.random.default_rng(seed).standard_normal((D, n)) @ np.linalg.cholesky(R).T; rk = np.argsort(np.argsort(E, 0), 0)
    Xs = np.sort(X, 0); Y = np.take_along_axis(Xs, rk, 0); return {i: Y[:, k] for k, i in enumerate(ids)}, Cc
out = {}; delta_all = []
for W in range(3, 14):
    b, P, M = week(W); S = setup(P, M, 0, 0); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); opt = a[list(solve(S, a))].sum()
    ids = list(M); Mi, Cw = recor(M, P, ids, None, W)
    sc = collections.defaultdict(list)
    for x in range(len(ids)):
        for y in range(x + 1, len(ids)):
            if P[ids[x]]["game"] == P[ids[y]]["game"]: sc[cat(P[ids[x]], P[ids[y]])].append(Cw[x, y])
    delta = {c: (FIT[c][0] + FIT[c][1]) / 2 - np.mean(v) for c, v in sc.items() if c in FIT and c not in SKIP}; delta_all.append(delta)
    Mr, _ = recor(M, P, ids, delta, W)
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        A = act(L, P)
        for V, MM in (("live", M), ("ic0", Mi), ("refit", Mr)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = A[kept].max() - opt
                if N == 50: out[(W, s, 20, V)] = A[kept[0:40:2]].max() - opt
    print(W, {k: round(v, 3) for k, v in delta.items() if abs(v) > .05}, flush=True)
    print(W, {V: round(np.mean([out[(W, s, 150, V)] for s in SEEDS]), 1) for V in ("live", "ic0", "refit")}, flush=True)
pickle.dump((out, delta_all), open(f"{C}/t387_{'_'.join(sorted(SKIP)) or 'all'}.pkl", "wb"))
for N in (150, 50, 20):
    for V, base in (("ic0", "live"), ("refit", "live"), ("refit", "ic0")):
        d = np.array([out[(W, s, N, V)] - out[(W, s, N, base)] for W in range(3, 14) for s in SEEDS])
        print(f"n {N} {V} vs {base}: {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} w{(d>0).sum()}/l{(d<0).sum()} (n {len(d)})")

"""Round 19: permutation test for the live-pool co-boom re-rank (p85, lambda 2). Shuffle lift across lineups within each
week, rerun the same selection; compare hold mean gap and top-0.1% count at 150 and 20 entries."""
import os, sys, json, pickle, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
HOLD = (8, 10, 11, 12, 13); D = {}
for W in HOLD:
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; pool = b["cands"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    U = sorted({i for lu in pool for i in lu}); XU = np.stack([dr(i) for i in U], 1); ix = {i: k for k, i in enumerate(U)}
    B = (XU > np.quantile(XU, .85, axis=0)).astype(np.float32); pb = np.maximum(B.mean(0), 1e-3); L = (B.T @ B) / len(B) / np.outer(pb, pb)
    lift = np.array([sum(max(L[ix[a], ix[c]] - 1, 0) for a, c in itertools.combinations(lu, 2) if P[a]["game"] == P[c]["game"]) for lu in pool])
    D[W] = (pool, A, rankdata(k3), lift)
def sel(pool, sc, n):
    picks, sets = [], []
    for j in np.argsort(-sc):
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
        if len(picks) >= n: break
    return picks
def score(perm_rng=None, n=150, lam=2):
    gaps, t01 = [], 0
    for W in HOLD:
        pool, A, rk, lift = D[W]; l = perm_rng.permutation(lift) if perm_rng is not None else lift
        a = A[sel(pool, rk + lam * rankdata(l), n)]; gaps.append(a.max() - bars[W]["first"]); t01 += sum(int((a >= f["top01"]).sum()) for f in fields[W])
    return np.mean(gaps), t01
rng = np.random.default_rng(19)
for n in (150, 20):
    base = score(None, n, 0); real = score(None, n); perms = [score(rng, n) for _ in range(300)]
    g = np.array([p[0] for p in perms]); t = np.array([p[1] for p in perms])
    print(f"{n} entries: live gap {base[0]:+.1f} top-0.1% {base[1]} | co-boom gap {real[0]:+.1f} top-0.1% {real[1]} | random re-rank gap mean {g.mean():+.1f} "
          f"(90% {np.percentile(g, 5):+.1f} to {np.percentile(g, 95):+.1f}), top-0.1% mean {t.mean():.1f} | p(gap) {(g >= real[0]).mean():.3f} p(top-0.1%) {(t >= real[1]).mean():.3f}", flush=True)

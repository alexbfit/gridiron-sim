"""Round 16b: re-rank the live 400 pool by k3 plus summed same-game sim boom lift (pairs with lift > 1), 150 at min-uniq 3."""
import os, sys, json, pickle, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
out = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; pool = b["cands"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    U = sorted({i for lu in pool for i in lu}); X = np.stack([dr(i) for i in U], 1); B = (X > np.quantile(X, .9, axis=0)).astype(np.float32)
    pb = np.maximum(B.mean(0), 1e-3); L = (B.T @ B) / len(B) / np.outer(pb, pb); ix = {i: k for k, i in enumerate(U)}
    lift = np.array([sum(max(L[ix[a], ix[c]] - 1, 0) for a, c in itertools.combinations(lu, 2) if P[a]["game"] == P[c]["game"]) for lu in pool])
    for lam in (0, .5, 1, 2):
        sc = rankdata(k3) + lam * rankdata(lift); picks, sets = [], []
        for j in np.argsort(-sc):
            s = set(pool[j])
            if any(len(s - t) < 3 for t in sets): continue
            picks.append(j); sets.append(s)
            if len(picks) >= 150: break
        a = A[picks]; out.setdefault(lam, {})[W] = (a.max() - bars[W]["first"], int((a >= bars[W]["top01"]).sum()), int((a >= bars[W]["first"] - .005).sum()))
for lam, v in out.items():
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
        print(f"lambda {lam}: {lab} 1st hits {sum(v[w][2] > 0 for w in ws)}/{len(ws)} avg gap {np.mean([v[w][0] for w in ws]):+.1f} top-0.1% {sum(v[w][1] for w in ws)}")

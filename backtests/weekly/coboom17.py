"""Round 17a: robustness of the co-boom re-rank (live 400, rank(k3) + lambda * rank(summed same-game lift above 1)).
Per week, boom threshold p85/p90/p95, extra week-12/13 fields, bootstrap of the hold gap difference vs live."""
import os, sys, json, pickle, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
best = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; pool = b["cands"]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    U = sorted({i for lu in pool for i in lu}); X = np.stack([dr(i) for i in U], 1); ix = {i: k for k, i in enumerate(U)}
    for q in (.85, .9, .95):
        B = (X > np.quantile(X, q, axis=0)).astype(np.float32); pb = np.maximum(B.mean(0), 1e-3); L = (B.T @ B) / len(B) / np.outer(pb, pb)
        lift = np.array([sum(max(L[ix[a], ix[c]] - 1, 0) for a, c in itertools.combinations(lu, 2) if P[a]["game"] == P[c]["game"]) for lu in pool])
        for lam in (0, 1):
            if lam == 0 and q != .9: continue
            sc = rankdata(k3) + lam * rankdata(lift); picks, sets = [], []
            for j in np.argsort(-sc):
                s = set(pool[j])
                if any(len(s - t) < 3 for t in sets): continue
                picks.append(j); sets.append(s)
                if len(picks) >= 150: break
            best[(W, q, lam)] = A[picks]
rules = [("live", .9, 0), ("lift p85", .85, 1), ("lift p90", .9, 1), ("lift p95", .95, 1)]
print("Gap of best-of-150 to 1st, per week (top-0.1% count in brackets)")
fields = [(W, f"wk{W} main", bars[W]) for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)] + [(v["week"], k, v) for k, v in ex.items()]
for W, fn, f in fields:
    print(f"{fn:16}", " | ".join(f"{r} {best[(W, q, l)].max() - f['first']:+6.1f} [{(best[(W, q, l)] >= f['top01']).sum()}]" for r, q, l in rules))
hold = [(W, f) for W, fn, f in fields if W >= 8]
rng = np.random.default_rng(0)
for r, q, l in rules[1:]:
    d = np.array([(best[(W, q, l)].max() - f["first"]) - (best[(W, .9, 0)].max() - f["first"]) for W, f in hold])
    bs = [rng.choice(d, len(d)).mean() for _ in range(10000)]
    print(f"{r}: hold fields {len(d)}, mean gap gain {d.mean():+.1f}, better in {(d > 0).sum()}, worse in {(d < 0).sum()}, bootstrap 90% CI {np.percentile(bs, 5):+.1f} to {np.percentile(bs, 95):+.1f}")

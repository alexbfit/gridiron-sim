"""Round 122 (Q121): marginal value of more entries, classic. Each pool's live candidates re-ranked by k3 with the 35% cap (n 150
selection, cap 53); the first n of that order for n = 1, 5, 10, 20, 50, 150. Real Play-Action field weeks: per-lineup rates of
top-1% / top-0.1% / top-3, best-of-n gap to 1st, and the sim's P(at least one lineup >= that week's 1st-place total)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import pickle, glob, collections, json
import numpy as np
OUT = paths.cache('weekly'); BARS = {int(k): v for k, v in json.load(open(f'{OUT}/bars.json')).items()}
def select(cands, key, n, cap):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > n: return kept
        c += 1
NS = (1, 5, 10, 20, 50, 150); acc = collections.defaultdict(list)
for W in sorted(BARS):
    B = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb')); P = B['players']; M = B['matrix']; S = len(next(iter(M.values()))); b = BARS[W]
    dr = lambda i: M[i] if i in M else np.full(S, P[i]['proj'], np.float32)
    for f in sorted(glob.glob(f'{OUT}/pool_{W}_*.pkl')):
        d = pickle.load(open(f, 'rb')); C = d['cands']; T = np.stack([sum(dr(i) for i in L) for L in C]); k3 = T.mean(1) + 3 * T.std(1)
        for n in NS:
            ks = select(C, k3, n, max(1, int(round(.35 * n))) if n >= 5 else n); pts = np.array([sum((P[i]['act'] or 0) for i in C[k]) for k in ks])
            anyfirst = float((T[ks] >= b['first']).any(0).mean())
            acc[n].append((len(ks), (pts >= b['top1']).sum(), (pts >= b['top01']).sum(), (pts >= b['third']).sum(), pts.max() - b['first'], anyfirst, int((pts >= b['top01']).any())))
for n in NS:
    a = np.array(acc[n], float); L_ = a[:, 0].sum()
    print(f"n {n:3} pool-weeks {len(a)} | per lineup: top-1% {a[:,1].sum()/L_:.4f} top-0.1% {a[:,2].sum()/L_:.5f} top-3 {a[:,3].sum()/L_:.5f} | weeks with a top-0.1% lineup {a[:,6].mean():.3f} | best gap to 1st {a[:,4].mean():.1f} | sim P(any >= 1st) {a[:,5].mean():.4f} (per lineup {a[:,5].mean()/n:.5f})")

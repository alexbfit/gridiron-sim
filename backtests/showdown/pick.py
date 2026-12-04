import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, itertools, numpy as np
rng = np.random.default_rng(11)
d = json.load(open('pool.json')); names, P = d['names'], d['P']; X = np.load('X.npy')[:6000]
pool = [n for n in names if P[n]['proj'] >= 2.5]; idx = {n: names.index(n) for n in pool}
sal = np.array([P[n]['sal'] for n in pool]); proj = np.array([P[n]['proj'] for n in pool]); team = np.array([P[n]['team'] == 'KC' for n in pool])
Xp = X[:, [idx[n] for n in pool]]; m = len(pool)
caps = [i for i in range(m) if proj[i] >= 5.5]
L = []
for c in caps:
    others = [i for i in range(m) if i != c]
    for f in itertools.combinations(others, 5):
        s = 1.5 * sal[c] + sal[list(f)].sum()
        if s > 50000 or s < 44000: continue
        t = team[c] + team[list(f)].sum()
        if t == 0 or t == 6: continue
        pos = [P[pool[i]]['pos'] for i in (c,) + f]
        if pos.count('K') > 2 or pos.count('DST') > 2: continue
        L.append((c,) + f + (int(s),))
L = np.array(L); print("lineups", len(L))
W = np.zeros((len(L), m), dtype=np.float32); W[np.arange(len(L))[:, None], L[:, 1:6]] = 1.0; W[np.arange(len(L)), L[:, 0]] = 1.5
lp = W @ proj
# a field that looks like people: projection-driven, uses the salary, likes QB/RB/WR captains
cap_like = np.array([{'QB': 1.0, 'RB': 1.0, 'WR': 0.8, 'TE': 0.6, 'K': 0.08, 'DST': 0.08}[P[pool[c]]['pos']] for c in L[:, 0]])
wt = np.exp((lp - lp.max()) / 3.2) * cap_like * np.exp(-np.maximum(0, 49000 - L[:, 6]) / 1500.0)
wt /= wt.sum()
F = rng.choice(len(L), size=6000, p=wt)
FS = (W[F] @ Xp.T)                      # field x sims
thr999 = np.percentile(FS, 99.9, axis=0); thr99 = np.percentile(FS, 99, axis=0); fmax = FS.max(0)
own_cpt = np.bincount(L[F, 0], minlength=m) / len(F); own_any = (W[F] > 0).mean(0)
print("field captain share:", {pool[i]: round(float(own_cpt[i]), 3) for i in np.argsort(-own_cpt)[:8]})
print("field total ownership:", {pool[i]: round(float(own_any[i]), 2) for i in np.argsort(-own_any)[:14]})
dupes = np.bincount(F, minlength=len(L)) / len(F)
mean = np.zeros(len(L)); sd = np.zeros(len(L)); p999 = np.zeros(len(L)); p99 = np.zeros(len(L)); pmax = np.zeros(len(L))
for a in range(0, len(L), 4000):
    T = W[a:a + 4000] @ Xp.T
    mean[a:a + 4000] = T.mean(1); sd[a:a + 4000] = T.std(1); p999[a:a + 4000] = (T >= thr999).mean(1); p99[a:a + 4000] = (T >= thr99).mean(1); pmax[a:a + 4000] = (T > fmax).mean(1)
k3 = mean + 3 * sd
np.savez('cand.npz', L=L, mean=mean, sd=sd, p999=p999, p99=p99, pmax=pmax, wt=wt, dupes=dupes)
def show(i):
    c = L[i]; return f"CPT {pool[c[0]]:18} | " + ", ".join(pool[j] for j in c[1:6]) + f" | ${c[6]:,} proj {lp[i]:.1f} k3 {k3[i]:.0f} top0.1% {p999[i]:.2%} beats-all {pmax[i]:.2%} field share {wt[i]*100:.3f}%"
for title, key in (("by chance to beat 99.9% of the field", p999), ("by chance to beat the whole sampled field", pmax), ("by k3", k3), ("by projection", lp)):
    print("\n" + title)
    for i in np.argsort(-key)[:8]: print("  " + show(i))
print("\nbest by captain (top-0.1% chance):")
for c in caps:
    ii = np.where(L[:, 0] == c)[0]
    if len(ii): print("  " + show(ii[np.argmax(p999[ii])]))
json.dump(dict(pool=pool), open('pool2.json', 'w'))

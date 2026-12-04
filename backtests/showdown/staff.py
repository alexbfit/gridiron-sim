import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, numpy as np
d = json.load(open('pool.json')); names, P = d['names'], d['P']; X = np.load('X.npy')
pool = json.load(open('pool2.json'))['pool']; idx = [names.index(n) for n in pool]; Xp = X[:, idx]; m = len(pool)
z = np.load('cand.npz'); L, wt, mean, sd = z['L'], z['wt'], z['mean'], z['sd']; k3 = mean + 3 * sd
proj = np.array([P[n]['proj'] for n in pool])
W = np.zeros((len(L), m), dtype=np.float32); W[np.arange(len(L))[:, None], L[:, 1:6]] = 1.0; W[np.arange(len(L)), L[:, 0]] = 1.5
def find(cpt, fl):
    c = pool.index(cpt); f = sorted(pool.index(x) for x in fl)
    for i in np.where(L[:, 0] == c)[0]:
        if sorted(L[i, 1:6].tolist()) == f: return i
A = find('Blake Corum', ['Patrick Mahomes', 'Travis Kelce', 'Konata Mumpfield', 'Josh Downs', 'Justin Tucker'])
B = find('Travis Kelce', ['Patrick Mahomes', 'Kyren Williams', 'Rashee Rice', 'Konata Mumpfield', 'Justin Tucker'])
TA, TB = W[A] @ Xp.T, W[B] @ Xp.T; best2 = np.maximum(TA, TB); thr = np.percentile(TA, 99.8)
s = pool.index('Matthew Stafford'); rank = np.empty(len(L), int); rank[np.argsort(-k3)] = np.arange(1, len(L) + 1)
has = (L[:, :6] == s).any(1); cpt = L[:, 0] == s
print("lineups with Stafford:", has.sum(), "| in k3 top 10:", (has & (rank <= 10)).sum(), "top 50:", (has & (rank <= 50)).sum(), "top 200:", (has & (rank <= 200)).sum(), "| best Stafford-captain rank", rank[cpt].min())
print("Stafford proj", P['Matthew Stafford'], "sim mean/sd/p95", Xp[:, s].mean().round(1), Xp[:, s].std().round(1), np.percentile(Xp[:, s], 95).round(1))
print("Mahomes sim mean/sd/p95", Xp[:, pool.index('Patrick Mahomes')].mean().round(1), Xp[:, pool.index('Patrick Mahomes')].std().round(1), np.percentile(Xp[:, pool.index('Patrick Mahomes')], 95).round(1))
show = lambda i: f"CPT {pool[L[i,0]]:16} | " + ", ".join(pool[j] for j in L[i,1:6]) + f" | ${L[i,6]:,} proj {W[i]@proj:.1f} k3 {k3[i]:.0f} (#{rank[i]}) share {wt[i]*100:.3f}%"
def pairs(ii):
    out = []
    for a in range(0, len(ii), 2000):
        j = ii[a:a + 2000]; T = W[j] @ Xp.T; M = np.maximum(T, best2[None, :])
        out += list(zip(j.tolist(), (M >= thr).mean(1).tolist(), (T >= thr).mean(1).tolist()))
    return np.array(out)
print("two lineups so far reach", round(float(thr)), ":", (best2 >= thr).mean())
for title, mask in (("Stafford anywhere, by k3", has), ("Stafford flex, no Mahomes", has & ~cpt & ~(L[:, :6] == pool.index('Patrick Mahomes')).any(1)), ("Stafford captain", cpt), ("Stafford + Mumpfield (stack)", has & (L[:, :6] == pool.index('Konata Mumpfield')).any(1))):
    ii = np.where(mask)[0]; ii = ii[np.argsort(-k3[ii])]
    print("\n" + title + f" ({len(ii)})")
    for i in ii[:5]: print("   " + show(i))
    r = pairs(ii[:6000]); r = r[np.argsort(-r[:, 1])]
    print("  best as a third lineup (chance one of three reaches the mark | alone):")
    for row in r[:4]: print(f"   {row[1]:.2%} | {row[2]:.2%}  " + show(int(row[0])))

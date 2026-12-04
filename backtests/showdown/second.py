import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, numpy as np
d = json.load(open('pool.json')); names, P = d['names'], d['P']; X = np.load('X.npy')
pool = json.load(open('pool2.json'))['pool']; idx = [names.index(n) for n in pool]; Xp = X[:, idx]; m = len(pool)
z = np.load('cand.npz'); L, wt, mean, sd = z['L'], z['wt'], z['mean'], z['sd']; k3 = mean + 3 * sd
W = np.zeros((len(L), m), dtype=np.float32); W[np.arange(len(L))[:, None], L[:, 1:6]] = 1.0; W[np.arange(len(L)), L[:, 0]] = 1.5
def find(cpt, fl):
    c = pool.index(cpt); f = sorted(pool.index(x) for x in fl)
    for i in np.where(L[:, 0] == c)[0]:
        if sorted(L[i, 1:6].tolist()) == f: return i
A = find('Blake Corum', ['Patrick Mahomes', 'Travis Kelce', 'Konata Mumpfield', 'Josh Downs', 'Justin Tucker'])
TA = W[A] @ Xp.T; setA = set(L[A, :6].tolist())
ovl = np.array([len(setA & set(r[:6].tolist())) for r in L])
show = lambda i: f"CPT {pool[L[i,0]]:16} | " + ", ".join(pool[j] for j in L[i,1:6]) + f" | ${L[i,6]:,} proj {W[i]@np.array([P[n]['proj'] for n in pool]):.1f} k3 {k3[i]:.0f} (#{int((k3>k3[i]).sum())+1}) share {wt[i]*100:.3f}% overlap {ovl[i]}"
print("first:", show(A))
# pair score: chance that the better of the two beats a score only 1 in 500 of the first lineup's outcomes reaches, and the top end of the pair
thr = np.percentile(TA, 99.8); print("threshold", round(float(thr), 1), "| first alone", (TA >= thr).mean())
cand = np.argsort(-k3)[:20000]; res = []
for a in range(0, len(cand), 2000):
    ii = cand[a:a + 2000]; T = W[ii] @ Xp.T; M = np.maximum(T, TA[None, :])
    hit = (M >= thr).mean(1); pk3 = M.mean(1) + 3 * M.std(1); corr = [np.corrcoef(T[k], TA)[0, 1] for k in range(len(ii))]
    res += list(zip(ii.tolist(), hit.tolist(), pk3.tolist(), corr))
res = np.array(res)
for title, mask in (("any second lineup", np.ones(len(res), bool)), ("different captain", L[res[:, 0].astype(int), 0] != L[A, 0]), ("different captain, at most 3 shared players", (L[res[:, 0].astype(int), 0] != L[A, 0]) & (ovl[res[:, 0].astype(int)] <= 3)),
                    ("at most 2 shared", ovl[res[:, 0].astype(int)] <= 2)):
    r = res[mask]
    print(f"\n{title}: best pairs by chance one of the two reaches {thr:.0f}+")
    for row in r[np.argsort(-r[:, 1])][:6]: print(f"  {row[1]:.2%} pairk3 {row[2]:.0f} corr {row[3]:+.2f} | " + show(int(row[0])))
    print("  by own k3:")
    for row in r[np.argsort(-k3[r[:, 0].astype(int)])][:4]: print(f"  {row[1]:.2%} pairk3 {row[2]:.0f} corr {row[3]:+.2f} | " + show(int(row[0])))

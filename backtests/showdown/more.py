import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import json, csv, numpy as np, sys

STANDINGS = paths.field('showdown/2026-12-03_KC-LAR_standings_198416490.csv.gz')
A = json.load(open('actual.json')); pts = A['pts']
tiers = json.load(open('payouts.json')) if __import__('os').path.exists('payouts.json') else []
def prize_rank(r):
    for a, b, v in tiers:
        if a <= r <= b: return v
    return 0.0
import re, collections
rows = list(csv.reader(paths.opentext(STANDINGS)))[1:]
ents = [(int(r[0]), r[2], float(r[4])) for r in rows if r[0] and r[5]]
# tie-split prize for Alex's entries
byrank = collections.Counter(e[0] for e in ents)
for e in ents:
    if 'ablakes524' in e[1]:
        k = byrank[e[0]]; p = sum(prize_rank(r) for r in range(e[0], e[0] + k)) / k
        print(e, "tied with", k, "-> prize %.2f" % p)
if tiers: print("min cash rank", tiers[-1][1], "of", len(ents))
# my projections vs actual, and where real winners sat in my ranking
SD = '.'
d = json.load(open(f'{SD}/pool.json')); P = d['P']; pool = json.load(open(f'{SD}/pool2.json'))['pool']
z = np.load(f'{SD}/cand.npz'); L, wt, mean, sd = z['L'], z['wt'], z['mean'], z['sd']; k3 = mean + 3 * sd
rank = np.empty(len(L), int); rank[np.argsort(-k3)] = np.arange(1, len(L) + 1)
print("\nprojection vs actual (pool players):")
err = []
for n in sorted(pool, key=lambda n: -P[n]['proj']):
    a = pts.get(n); err.append((P[n]['proj'], a if a is not None else 0))
    print(f"  {n:22} ${P[n]['sal']:>6} proj {P[n]['proj']:5.1f} actual {a if a is not None else float('nan'):5.1f}  diff {((a or 0) - P[n]['proj']):+5.1f}")
e = np.array(err); print("mean abs error %.2f | corr %.2f | total proj %.1f actual %.1f" % (np.abs(e[:,0]-e[:,1]).mean(), np.corrcoef(e[:,0], e[:,1])[0,1], e[:,0].sum(), e[:,1].sum()))
print("not in my pool but scored:", {n: v for n, v in pts.items() if n not in pool and v > 0})
act = np.array([pts.get(n, 0.0) for n in pool])
W = np.zeros((len(L), len(pool)), dtype=np.float32); W[np.arange(len(L))[:, None], L[:, 1:6]] = 1.0; W[np.arange(len(L)), L[:, 0]] = 1.5
real = W @ act; o = np.argsort(-real)
show = lambda i: f"CPT {pool[L[i,0]]} | " + ", ".join(pool[j] for j in L[i,1:6]) + f" | ${L[i,6]:,} actual {real[i]:.1f} proj {mean[i]:.1f} k3 rank {rank[i]} share {wt[i]*100:.4f}%"
print("\nbest lineups in my 115,789 by real points:")
for i in o[:6]: print("  ", show(i))
print("how my ranking did: my top-N by k3 -> best real score / avg real / how many beat 89.1 (top 1%) / 94.5 (top 0.1%)")
for n in (1, 3, 20, 150, 1000, len(L)):
    ii = np.argsort(-k3)[:n]; print(f"   top {n:>6}: best {real[ii].max():.1f} avg {real[ii].mean():.1f} top1% {(real[ii]>=89.1).sum()} top0.1% {(real[ii]>=94.5).sum()}")
print("corr k3 vs real %.3f | corr proj vs real %.3f" % (np.corrcoef(k3, real)[0,1], np.corrcoef(mean, real)[0,1]))
print("all lineups: share scoring >= 89.1: %.3f%%, >= 94.5: %.3f%%" % ((real>=89.1).mean()*100, (real>=94.5).mean()*100))

"""Round 87 (queue Q59): how many sims does a stable 1-3 entry Showdown pick need? argv season.
props_synthk2big_<season> (40,000 draws per game, real K/DST links, real outcomes). For N in 1k/2.5k/5k/10k/20k, two disjoint
blocks of N draws: pick top1 (near97 #1), top3 (near97 straight) and cpt3 (distinct captains). Report overlap between the
two blocks' picks and the best real rank (both blocks pooled), plus 40k (full) as the reference."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from synth import LADDER
from near28 import near_multi
def picks(X, z):
    L = z["L"]; nr, _ = near_multi(X, L, fracs=(.97,), chunk=1500); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    c, q = set(), []
    for j in on:
        if L[j, 0] in c: continue
        c.add(L[j, 0]); q.append(int(j))
        if len(q) == 3: break
    return {"top1": [int(on[0])], "top3": [int(j) for j in on[:3]], "cpt3": q}
SEASON = int(sys.argv[1]); SH, NSH = int(sys.argv[2]), int(sys.argv[3]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2big_{SEASON}.pkl"), "rb"))
Ns = (1000, 2500, 5000, 10000); res = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % NSH != SH or gi >= 48: continue
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
    X = v["X"]
    for N in Ns:
        a, b = picks(X[:N], z), picks(X[N:2 * N], z)
        for k in a:
            res.setdefault((N, k), []).append((len(set(a[k]) & set(b[k])) / len(a[k]), int(ar[a[k]].min()), int(ar[b[k]].min())))
    f = picks(X[:20000], z)
    for k in f: res.setdefault((20000, k), []).append((np.nan, int(ar[f[k]].min()), int(ar[f[k]].min())))
    print(g, flush=True)
for (N, k), v in sorted(res.items()):
    a = np.array(v, float); r = a[:, 1:].ravel()
    print(f"{SEASON} sh{SH} N {N:6} {k:5} overlap {np.nanmean(a[:, 0]):.2f} | top10 per game {(r <= 10).mean():.3f} top100 {(r <= 100).mean():.3f} median {int(np.median(r))}", flush=True)

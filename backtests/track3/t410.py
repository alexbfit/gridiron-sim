"""T3-122 (Q341): rank the live 400 by lineup p99 / p99.5 of the draws instead of k3 (mean + 3 sd), on leak-free re-sims
(base_asof, new_asof) and the live matrix; 35% cap; n 150/50/20; gap / top5 / top-0.1% / top-1% hits."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim
out = {}
for W in range(3, 14):
    b, P, M = week(W); Ms = {"live": M, "base_asof": resim(W, "base_asof"), "new_asof": resim(W, "new_asof")}
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        L = [c for c in L if all(i in Ms[a] for a in Ms for i in c)]; A = act(L, P)
        for a, MM in Ms.items():
            T = tot(L, MM)
            for rk, sc in (("k3", T.mean(0) + 3 * T.std(0)), ("p99", np.percentile(T, 99, axis=0)), ("p995", np.percentile(T, 99.5, axis=0))):
                for N in (150, 50):
                    kept = select(L, sc, N)
                    for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                        out[(W, s, n_, a, rk)] = (x.max() - BARS[W]["first"] if W in BARS else np.nan, float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W]["top1"]).sum()) if W in BARS else 0)
    print(W, flush=True)
for a in ("live", "base_asof", "new_asof"):
    for N in (150, 50, 20):
        for rk in ("p99", "p995"):
            ks = [(W, s) for (W, s, n_, aa, r) in out if n_ == N and aa == a and r == rk]; r = []
            d = np.array([out[(W, s, N, a, rk)][1] - out[(W, s, N, a, "k3")][1] for W, s in ks]); r.append(f"top5 {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
            r.append(f"top.1% {sum(out[(W, s, N, a, rk)][2] for W, s in ks)} vs {sum(out[(W, s, N, a, 'k3')][2] for W, s in ks)}; top1% {sum(out[(W, s, N, a, rk)][3] for W, s in ks)} vs {sum(out[(W, s, N, a, 'k3')][3] for W, s in ks)}")
            print(f"{a:9} n {N:3} {rk:4} vs k3: " + " | ".join(r) + f" (n {len(ks)})")

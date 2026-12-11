"""T3-103 (Q317): generator score proj + c*sd (genc, c 1 / 2) vs the copy baseline .6 proj + .4 p85 (genz z .15), same seeds
7/11/13/17/19, weeks 3-6, 8, 10-12 (copy pools exist). k3 + 35% on the live matrix; gap to 1st (BARS), top-5, top-0.1% / top-1% hits."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; out = {}; CS = [c for c in sys.argv[1].split(",")] if len(sys.argv) > 1 else ["1.0", "2.0"]
for W in (3, 4, 5, 6, 8, 10, 11, 12):
    b, P, M = week(W)
    for s in (7, 11, 13, 17, 19):
        fs = {"base": f"{G}/genz_{W}_{s}_400_0.15.pkl", **{f"c{c}": f"{G}/genc_{W}_{s}_400_{c}.pkl" for c in CS}}
        if not all(os.path.exists(f) for f in fs.values()): continue
        for V, f in fs.items():
            L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"] if all(i in M for i in c)]; A = act(L, P); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]]}).items():
                    out[(W, s, n_, V)] = (x.max() - BARS[W]["first"], float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()), int((x >= BARS[W].get("top1", 1e9)).sum()))
pickle.dump(out, open(f"{C}/t403.pkl", "wb"))
for N in (150, 50, 20):
    for V in [f"c{c}" for c in CS]:
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == V]; r = []
        for k, nm in ((0, "gap"), (1, "top5")):
            d = np.array([out[(W, s, N, V)][k] - out[(W, s, N, "base")][k] for W, s in ks]); r.append(f"{nm} {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")
        r.append(f"top.1% {sum(out[(W, s, N, V)][2] for W, s in ks)} vs {sum(out[(W, s, N, 'base')][2] for W, s in ks)}; top1% {sum(out[(W, s, N, V)][3] for W, s in ks)} vs {sum(out[(W, s, N, 'base')][3] for W, s in ks)}")
        print(f"n {N} {V} vs base: " + " | ".join(r) + f" (n {len(ks)})")

"""T3-147b (Q410 arm): Q-tagged skill players kept at .987 x full (fit wk 3-8) instead of the live blend discount.
scale those players' draws, re-rank the live pools (k3 + 35%), grade n150/n50/n20/p20 by week half. Plus the 11 blend Early labs (labe, seed 7) in real $3 20-max rooms."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from q279 import selc, board, prize, d
KQ = 0.987
def adj(P, M):
    X = dict(M)
    for i, p in P.items():
        if i in X and (p.get("status") or "") == "Q" and p["pos"] in ("QB", "RB", "WR", "TE"):
            bl = float(np.mean(M[i]))
            if bl > 1:
                full = p["props"] if p.get("props") is not None else (p.get("sim_mean") or bl); X[i] = M[i] * np.float32(KQ * full / bl)
    return X
out = {}
for W in range(3, 14):
    b, P, M = week(W); M2 = adj(P, M)
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for a, MM in (("live", M), ("q", M2)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]], "p20": np.concatenate([np.repeat(A[kept[:3]], 4), A[kept[3:11]]])}).items():
                    out[(W, s, n_, a)] = (float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W].get("top1", 1e9)).sum()) if W in BARS else 0)
for N in (150, 50, 20, "p20"):
    for lab, ws in (("wk3-8", range(3, 9)), ("hold 9-13", range(9, 14))):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "live" and W in ws]; dd = np.array([out[(W, s, N, "q")][0] - out[(W, s, N, "live")][0] for W, s in ks])
        print(f"n {N} {lab}: top5 {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} | top1% {sum(out[(W,s,N,'q')][2] for W,s in ks)} vs {sum(out[(W,s,N,'live')][2] for W,s in ks)} (n {len(ks)})")

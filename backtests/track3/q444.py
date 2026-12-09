"""Q444: our draws run ~9% wider than SS (T3-150). (1) exceedance calibration of the 2026 stored main matrices (wk 3-13, skill + DST,
mean >= 5); (2) shrink every player's deviations by 5% / 9% (X' = m + (1-s)(X-m), correlations kept), re-rank the live pools with k3 + 35%,
grade n150 / n50 / p20 vs live, with a re-draw control (live on bootstrap-resampled draw rows)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
ex = {q: [] for q in (.5, .85, .95, .99)}; cvs = []
for W in range(3, 14):
    b, P, M = week(W)
    for i, x in M.items():
        a = P[i].get("act"); m = float(np.mean(x))
        if a is None or m < 5: continue
        for q in ex: ex[q].append(a >= np.quantile(x, q))
        cvs.append(np.std(x) / m)
print("2026 main stored matrices: share actual >= p50/p85/p95/p99:", " ".join(f"{np.mean(v):.3f}" for v in ex.values()), f"(n {len(cvs)}), median cv {np.median(cvs):.3f}")
ARMS = ("live", "s05", "s09", "redraw")
out = {}
for W in range(3, 14):
    b, P, M = week(W)
    rng = np.random.default_rng(W); nd = len(next(iter(M.values()))); rows = rng.integers(0, nd, nd)
    Ms = {"live": M, "redraw": {i: np.asarray(x)[rows] for i, x in M.items()}}
    for a, s in (("s05", .05), ("s09", .09)):
        Ms[a] = {i: (np.mean(x) + (1 - s) * (np.asarray(x, float) - np.mean(x))) for i, x in M.items()}
    for sd in SEEDS:
        try: L = live(W, sd, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for a in ARMS:
            T = tot(L, Ms[a]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); ka = A[kept]
                sets = {150: ka} if N == 150 else {50: ka, "p20": np.r_[np.repeat(ka[:3], 4), ka[3:11]]}
                for n_, x in sets.items():
                    bb = BARS.get(W, {}); out[(W, sd, n_, a)] = (float(np.sort(x)[-5:].mean()), int((x >= bb.get("top1", 1e9)).sum()), int((x >= bb.get("top01", 1e9)).sum()))
    print(W, flush=True)
for N in (150, 50, "p20"):
    ks = sorted({(W, s) for (W, s, n_, a) in out if n_ == N})
    row = []
    for a in ARMS[1:]:
        dd = np.array([out[(W, s, N, a)][0] - out[(W, s, N, "live")][0] for W, s in ks])
        row.append(f"{a}: top5 {dd.mean():+.2f} (t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f}) 1% {sum(out[(W,s,N,a)][1] for W,s in ks)} .1% {sum(out[(W,s,N,a)][2] for W,s in ks)}")
    print(f"n{N} (n {len(ks)}) live 1% {sum(out[(W,s,N,'live')][1] for W,s in ks)} .1% {sum(out[(W,s,N,'live')][2] for W,s in ks)} | " + " | ".join(row))

"""T3-136b (Q366): pick check. Shrink star-out beneficiaries' boost to k=.40 (fit wk 3-8) by scaling their draws, re-rank live pools (k3 + 35%)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
B = pd.read_pickle(f"{C}/q366{os.environ.get('TAG', '')}.pkl"); K = float(sys.argv[1]) if len(sys.argv) > 1 else 0.40
out = {}
for W in range(3, 14):
    b, P, M = week(W); sub = B[B.W == W]; nm = {p["name"] + "|" + p["pos"]: i for i, p in P.items()}
    M2 = dict(M)
    for r in sub.itertuples():
        i = nm.get(r.pid)
        if i in M2 and r.proj > 0: M2[i] = M[i] * np.float32(max(r.b_proj + K * r.boost, 0.5) / r.proj)
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for a, MM in (("live", M), ("shrink", M2)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]], "p20": np.concatenate([np.repeat(A[kept[:3]], 4), A[kept[3:11]]])}).items():
                    out[(W, s, n_, a)] = (float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W].get("top1", 1e9)).sum()) if W in BARS else 0)
for N in (150, 50, 20, "p20"):
    for lab, ws in (("fit 3-8", range(3, 9)), ("hold 9-13", range(9, 14)), ("all", range(3, 14))):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "live" and W in ws]
        d = np.array([out[(W, s, N, "shrink")][0] - out[(W, s, N, "live")][0] for W, s in ks])
        print(f"n {N} {lab}: top5 {d.mean():+.2f} t {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f} | top.1% {sum(out[(W,s,N,'shrink')][1] for W,s in ks)} vs {sum(out[(W,s,N,'live')][1] for W,s in ks)} | top1% {sum(out[(W,s,N,'shrink')][2] for W,s in ks)} vs {sum(out[(W,s,N,'live')][2] for W,s in ks)} (n {len(ks)})")

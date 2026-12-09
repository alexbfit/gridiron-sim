"""T3-146b (Q409 arm): give our blend SS-like WR levels. Fit on wk 3-8: WR x1.04, Q/D-tagged WR x1.20 (act/ours ratios);
scale those players' draws, re-rank the live pools (k3 + 35%), grade n150/n50/n20/p20 by week half. Plus the 11 blend Early labs (labe, seed 7) in real $3 20-max rooms."""
import os, sys, glob, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from q279 import selc, board, prize, d
MW, MQ = 1.04, 1.20
def adj(P, M):
    X = dict(M)
    for i, p in P.items():
        if i in X and p["pos"] == "WR": X[i] = M[i] * np.float32(MQ if (p.get("status") or "") in ("Q", "D") else MW)
    return X
out = {}
for W in range(3, 14):
    b, P, M = week(W); M2 = adj(P, M)
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: continue
        A = act(L, P)
        for a, MM in (("live", M), ("wr", M2)):
            T = tot(L, MM); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N)
                for n_, x in ({N: A[kept]} if N == 150 else {50: A[kept], 20: A[kept[0:40:2]], "p20": np.concatenate([np.repeat(A[kept[:3]], 4), A[kept[3:11]]])}).items():
                    out[(W, s, n_, a)] = (float(np.sort(x)[-5:].mean()), int((x >= BARS[W]["top01"]).sum()) if W in BARS else 0, int((x >= BARS[W].get("top1", 1e9)).sum()) if W in BARS else 0)
for N in (150, 50, 20, "p20"):
    for lab, ws in (("wk3-8", range(3, 9)), ("hold 9-13", range(9, 14))):
        ks = [(W, s) for (W, s, n_, v) in out if n_ == N and v == "live" and W in ws]; dd = np.array([out[(W, s, N, "wr")][0] - out[(W, s, N, "live")][0] for W, s in ks])
        print(f"n {N} {lab}: top5 {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} | top1% {sum(out[(W,s,N,'wr')][2] for W,s in ks)} vs {sum(out[(W,s,N,'live')][2] for W,s in ks)} (n {len(ks)})")
# Early blend labs
I = np.arange(20); PL = np.r_[np.tile(I[:3], 4), I[3:11]]; res = {"live": [0, 0], "wr": [0, 0]}; h1 = {"live": 0, "wr": 0}
for f in sorted(glob.glob("/home/user/labe/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); g = f"/home/user/labe/gen/lab/genlab_{cid}_7_400_avg.pkl"
    if not os.path.exists(g): continue
    P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; boards = [(c,) + tuple(board(c)) for c in rooms.contest_id]; boards = [x for x in boards if len(x[1]) >= 100]
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in pos_ for i in c)]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in L])
    for a in ("live", "wr"):
        X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) * (np.float32((MQ if (P[k].get("status") or "") in ("Q", "D") else MW)) if (a == "wr" and P[k]["pos"] == "WR") else 1) for k in keys])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k50 = selc(L, k3, 50); ar = A[k50[:20]]; h1[a] += int((A[k50] >= lab["top1"]).sum())
        for c_, pts, pay in boards: res[a][0] += prize(ar[PL], pts, pay).sum(); res[a][1] += 60
print("Early blend labs t3x4+8:", {a: f"ROI {v[0]/v[1]-1:+.0%} rooms {v[1]//60}" for a, v in res.items()}, "top1% hits kept50:", h1)

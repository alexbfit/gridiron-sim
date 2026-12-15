"""Q463: field duplicates of our #1-#3 in the Sun-Mon $3 20-max room. Identical lineups score identically, so a field lineup tying our score (to .005) is treated as a dupe.
Per slate x seed (avg pools, props ranking, d0): dupes of #1-#3, t3x4+8 prize with the real board vs the board with those tying field lineups (and their payouts' slots) removed."""
import os, glob, pickle, numpy as np, pandas as pd
from q279 import selc, board, prize, d
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; rows = []
for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    lab = pickle.load(open(f, "rb"))
    if not (lab.get("q400") and "Sun-Mon" in lab["kind"]) or str(lab["date"])[:4] not in ("2024", "2025"): continue
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [board(c) for c in rooms.contest_id]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); X = X0 * (np.array([float(np.mean(lab["X"][k]["pp"])) for k in keys]) / np.maximum(X0.mean(1), 1e-6))[:, None]
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; k50 = selc(L, T.mean(0) + 3 * T.std(0), 50); a = A[np.array(k50[:20])][T38]
        for pts, pay in bds:
            top3 = A[np.array(k50[:3])]; dup = [int((np.abs(pts - v) < .005).sum()) for v in top3]
            keep = np.ones(len(pts), bool)
            for v in top3: keep &= np.abs(pts - v) >= .005
            pts2 = pts[keep]; pay2 = pay[:len(pts2)]  # payout table by rank, field shrinks by the removed dupes
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, n=len(pts), d1=dup[0], d2=dup[1], d3=dup[2], real=prize(a, pts, pay).sum(), nodup=prize(a, pts2, pay2).sum(), cost=60.))
df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q463.pkl")
print("room-seeds", len(df), "| mean field dupes of #1/#2/#3:", df[["d1", "d2", "d3"]].mean().round(2).to_dict(), "| share with any dupe:", round(((df.d1 + df.d2 + df.d3) > 0).mean(), 2))
print(f"ROI real {df.real.sum()/df.cost.sum()-1:+.1%} vs no-dupe {df.nodup.sum()/df.cost.sum()-1:+.1%} | cost {100*(df.nodup.sum()-df.real.sum())/df.cost.sum():.1f} ROI pts")
print(df.groupby("yr").apply(lambda q: f"real {q.real.sum()/q.cost.sum()-1:+.0%} nodup {q.nodup.sum()/q.cost.sum()-1:+.0%}").to_string())

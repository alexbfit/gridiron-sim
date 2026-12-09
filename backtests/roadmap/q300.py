"""Q300 (researcher): concentration on non-SS means. T3-75 lab, k3 on the props / avg / ss mean arm of the same draws (pools genlab avg, seeds 7-19).
live20 vs t3x4+8 vs top4x5 in $3 20-max rooms, 2024 | 2025. argv: mean arm."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
ARM = sys.argv[1]; I = np.arange(20); PL = {"live20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "top4x5": np.tile(I[:4], 5)}
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k][ARM], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        a = A[selc(L, k3, 50)[0:40:2]]
        for nm, ix in PL.items():
            for pts, pay in boards: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=nm, prize=prize(a[ix], pts, pay).sum(), cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle(f"/home/user/q182/q300_{ARM}.pkl")
    for nm, g in df.groupby("arm"):
        out = []
        for y, h in g.groupby("yr"):
            by = h.groupby("date")[["prize", "cost"]].sum(); lo = min((by.prize.sum() - by.prize[dt]) / (by.cost.sum() - by.cost[dt]) - 1 for dt in by.index)
            out.append(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} (worst leave-one-Sunday-out {lo:+.1%})")
        print(f"{ARM:5} {nm:7} " + " | ".join(out))

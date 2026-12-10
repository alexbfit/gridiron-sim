"""Q554 robustness of Q550's g1.0 (greedy coverage of draws with total >= t, t = E[pool draw max]) vs k3d20.
Env: MEANS props|ss (draw rescale target), PT pool suffix ('' = avg pools, '_u4t2' = the live-flag builder pools), SEEDS,
THR sel|third: t from the selection set (Q550) or from a third set (select on A, t from B, score on C; 3 cyclic rotations).
Sim metrics on the scoring set(s); actual metrics as Q550."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13").split(",")]; MEANS = os.environ.get("MEANS", "props"); PT = os.environ.get("PT", "")
THR = os.environ.get("THR", "sel"); SETS = ("t1", "t2", "t3")
ROT = [("t1", "t2", "t3"), ("t2", "t3", "t1"), ("t3", "t1", "t2")]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth, first = pts[9], pts[0]; h1k = pts[999]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k][MEANS])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg{PT}.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        TT = {}
        for dn in SETS:
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; TT[dn] = sum(X[Lj[:, c]] for c in range(9)).T
        for sel, thr, sc in ROT:
            T = TT[sel]; m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd
            t = (TT[thr] if THR == "third" else T).max(1).mean(); ev = [TT[sc]] if THR == "third" else [TT[e] for e in SETS if e != sel]
            k50 = np.array(selc(L, k3, 50)); T38 = np.r_[np.tile(np.arange(3), 4), np.arange(3, 11)]
            arms = {"k3d20": k50[:20], "g1.0": greedy(T >= t, k3), "t3x4+8": k50[T38]}
            for arm, ix in arms.items():
                a = A[ix]; mx = [e[:, ix].max(1) for e in ev]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=sel, arm=arm,
                                 p10=np.mean([(v > tenth).mean() for v in mx]), p1=np.mean([(v > first).mean() for v in mx]), g10=a.max() - tenth,
                                 top10=float(a.max() >= tenth), win=float(a.max() >= first), c1k=int((a >= h1k).sum()), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(),
                                 bp=float((pts < a.max()).mean()), lrank=float(np.log10((np.searchsorted(-pts, -a.max(), side="left") + 1) / len(pts)))))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))

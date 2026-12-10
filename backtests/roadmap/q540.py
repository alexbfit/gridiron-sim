"""Q540: ranking k vs field size on the main slate. 32 main labs, 10k-draw sets t1-t3 (q516_gen), props means, avg pools seeds 7/11/13/17/19,
arms mean/k1/k2/k3/k4, t3x4+8 graded on EVERY $3 20-max main board (n = entries) for the slate."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    me = d[d.contest_id == cid]; fz = f"/home/user/q516/draws/draws_{cid}.npz"
    if not len(me) or not os.path.exists(fz): return rows
    bds = [b for b in (board(c) for c in d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    z = np.load(fz); ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T; m, sd = T.mean(0), T.std(0)
            for arm, sc in {"mean": m, "k1": m + sd, "k2": m + 2 * sd, "k3": m + 3 * sd, "k4": m + 4 * sd}.items():
                if dn != "t1" and arm == "mean": continue  # mean ranking does not depend on the draw set
                k50 = selc(L, sc, 50)
                if len(k50) < 20: continue
                a = A[np.array(k50[:20])[T38]]
                for pts, pay in bds: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], n=len(pts), seed=s, draw=dn, arm=arm, prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(), c01=int((np.r_[a[:3], a[12:]] >= pts[max(0, int(.001 * len(pts)) - 1)]).sum()), c1=int((np.r_[a[:3], a[12:]] >= pts[max(0, int(.01 * len(pts)) - 1)]).sum())))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(3) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle("/home/user/q182/q540.pkl"); print("rows", len(rows))

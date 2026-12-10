"""Q588: Q524's oracle mix (a = .10 toward actual) one position at a time (QB/RB/WR/TE/DST) vs all positions and none, selection only on the existing
avg pools (q524 frame). g1.0 and k3d20; real gap to 10th per year."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, d
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]; A_ = 0.10; ARMS = ("none", "all", "QB", "RB", "WR", "TE", "DST")
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts = bds[0][0]; tenth = pts[9]; posv = np.array([P[k]["pos"] for k in keys])
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32)
            for arm in ARMS:
                m = np.ones(len(keys), bool) if arm == "all" else (np.zeros(len(keys), bool) if arm == "none" else posv == arm)
                mu = np.maximum(np.where(m, (1 - A_) * pm + A_ * act, pm), 0.1); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
                k3 = T.mean(0) + 3 * T.std(0)
                for sel, ix in (("g1.0", greedy(T >= T.max(1).mean(), k3)), ("k3d20", np.array(selc(L, k3, 50)[:20]))):
                    rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, draw=dn, arm=arm, sel=sel, g10=A[ix].max() - tenth))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q588.pkl")
    t = df.groupby(["sel", "yr", "arm"]).g10.mean().unstack("arm")[list(ARMS)]; print(t.round(2))
    print("gain over none:"); print(t.sub(t["none"], axis=0).round(2))

"""Q524 (selection-only oracle): draws rescaled to means = (1-a) props + a actual, a in 0/.05/.10/.20, on the existing avg pools (pool generation unchanged:
regenerating pools per a is a follow-up). Select g1.0 and k3d20 on one 10k set; real gap to 10th, top-10 rate, best pct; Spearman(means, actual) per slate."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.stats import spearmanr
from q279 import selc, board, d
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]; AS = (0.0, 0.05, 0.10, 0.20)
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts = bds[0][0]; tenth = pts[9]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); rel = pm >= 3
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32)
            for a in AS:
                mu = np.maximum((1 - a) * pm + a * act, 0.1); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
                k3 = T.mean(0) + 3 * T.std(0); rho = spearmanr(mu[rel], act[rel]).correlation
                for arm, ix in (("g1.0", greedy(T >= T.max(1).mean(), k3)), ("k3d20", np.array(selc(L, k3, 50)[:20]))):
                    b = A[ix].max()
                    rows.append(dict(yr=str(lab["date"])[:4], cid=cid, seed=s, draw=dn, a=a, arm=arm, rho=rho, g10=b - tenth, top10=float(b >= tenth),
                                     bp=float((pts < b).mean()), poolbest=A.max() - tenth))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q524.pkl"); pd.set_option("display.width", 200)
    print(df.groupby(["yr", "arm", "a"])[["rho", "g10", "top10", "bp", "poolbest"]].mean().round(3))
    for arm in ("g1.0", "k3d20"):
        b = df[(df.arm == arm) & (df.a == 0)].set_index(["cid", "seed", "draw"])
        for a in AS[1:]:
            x = df[(df.arm == arm) & (df.a == a)].set_index(["cid", "seed", "draw"]); dd_ = x[["g10", "top10"]] - b[["g10", "top10"]]; dd_["yr"] = x.yr
            for yr in ("2024", "2025"):
                s_ = dd_[dd_.yr == yr].groupby(level=0)[["g10", "top10"]].mean(); print(arm, a, yr, s_.mean().round(3).to_dict(), "t", (s_.mean() / (s_.std() / np.sqrt(len(s_)) + 1e-9)).round(1).to_dict())

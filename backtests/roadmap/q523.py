"""Q523: selection keys for top-100 on the 10k PA lab (k2.5/k3/k4/k5/pb1.2/pb1.3/top2 draw share). From Q516: 10k-draw PA lab (q516_gen.py sets t1-t3), k3 / p999 / cvar995 / cvar99. Was Q515 (q508 + cvar995 arm): k3 vs p999 vs pb1.25, 5 seeds, top-100 metric. Q498: top-end grader on the biggest $3 20-max main room per slate (the PA, 100K+ where it exists). Props means, avg pools, seeds x 3 draw sets.
Ranking arms: k3/k4/k5 (mean + k sd), p99/p999 (sim quantiles), pb_r (P(sim > r x pool max mean), r grid; r fit on one year, held out on the other).
Per arm row: t3x4+8 20 actual points, real 1st/10th scores, per-entry sim P(beat real 10th / 1st) (proxy only), prize and field pct."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7,11,13").split(",")]
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; RG = ()
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz"); assert [int(x) for x in z["ids"]] == list(keys) or list(z["ids"]) == keys
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; first, tenth = pts[0], pts[9]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    D = {t: z[t].T.astype(np.float32) for t in ("t1", "t2", "t3")}
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg{os.environ.get('PT', '')}.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn, Xd in D.items():
            X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            m, sd = T.mean(0), T.std(0); mx = m.max(); q = np.quantile(T, [.99, .999], axis=0)
            mx_ = m.max(); t2 = np.argpartition(-T, 2, axis=1)[:, :2].ravel(); SC = {"k2.5": m + 2.5 * sd, "k3": m + 3 * sd, "k4": m + 4 * sd, "k5": m + 5 * sd, "pb1.2": (T > 1.2 * mx_).mean(0) + 1e-9 * m, "pb1.3": (T > 1.3 * mx_).mean(0) + 1e-9 * m, "top2": np.bincount(t2, minlength=T.shape[1]) / T.shape[0] + 1e-9 * m}
            for r in RG: SC[f"pb{r}"] = (T > r * mx).mean(0) + 1e-9 * m
            for arm, sc in SC.items():
                k50 = selc(L, sc, 50)
                if len(k50) < 20: continue
                ix = np.array(k50[:20])[T38]; a = A[ix]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=dn, arm=arm, top11=[L[j] for j in k50[:11]], first=first, tenth=tenth, h100=pts[99], h1k=pts[999], mx=mx, a=a,
                                 pb10=(T[:, ix] > tenth).mean(0), pb1=(T[:, ix] > first).mean(0), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 2))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/q182/q498.pkl")); print("rows", len(rows))

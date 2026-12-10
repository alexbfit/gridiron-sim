"""Q540 Thu-Mon (q495 copy, NOTNF pools, labp): Q495: ranking rule for Sun-Mon itself on 10k-draw sets (q516_gen.py -> /home/user/q516/draws_sm, t1-t3). ppfix means, Sun-Mon avg pools, seeds 7/11/13/17/19.
Arms mean / k1 / k2 / k3 / k4 / p99 / pb1.2; t3x4+8 graded on every Sun-Mon $3 20-max board. Rows: prize, field pct, top-1% count of the 11 distinct, top-11 ids."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [7, 11, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if lab.get("q435") is None: return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; fz = f"/home/user/q516/draws_tm/draws_{cid}.npz"
    if not os.path.exists(fz): return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ms = d[d.contest_id == cid]; bds = [b for b in (board(c) for c in d[(d.slate_id == ms.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    _g = pd.read_csv("/home/user/ext_dl/games.csv"); _g = _g[_g.gameday == str(lab["date"])[:10]]; TNF = set(_g.home_team.replace("LA", "LAR")) | set(_g.away_team.replace("LA", "LAR"))
    z = np.load(fz); ssm = np.array([float(np.mean(lab["X"][k]["ss"])) for k in keys])
    ppm = np.array([float(np.mean(lab["X"][k]["pp"])) for k in keys]); posv = np.array([P[k]["pos"] for k in keys])
    unm = np.array([np.array_equal(np.asarray(lab["X"][k]["sm"]), np.asarray(lab["X"][k]["ss"])) for k in keys]); PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}
    tgt = np.where(unm, ssm * np.array([PF.get(q, 1.0) for q in posv]), ppm)
    for s in SEEDS:
        g = f"/home/user/labp/gen/lab/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; L = [c for c in L if not any(P[i]["team"] in TNF for i in c)]
        if len(L) < 60: continue
        Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            m, sd = T.mean(0), T.std(0); mx = m.max()
            SC = {"mean": m, "k1": m + sd, "k2": m + 2 * sd, "k3": m + 3 * sd, "k4": m + 4 * sd}
            for arm, sc in SC.items():
                k50 = selc(L, sc, 50)
                if len(k50) < 20: continue
                ix = np.array(k50[:20])[T38]; a = A[ix]; dst = np.r_[a[:3], a[12:]]
                for pts, pay in bds:
                    rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, n=len(pts), seed=s, draw=dn, arm=arm, prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(),
                                     t1=int((dst >= pts[max(0, int(.01 * len(pts)) - 1)]).sum()), top11=[L[j] for j in k50[:11]]))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(3) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labp/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle("/home/user/q182/q540t.pkl"); print("rows", len(rows))

"""Q613: per Sunday, does our 20's mean field pct move with its top end? Live t3x4+8 (props ctl pools, seeds 7 [11 when present]), 3 draw sets,
24 PA lab slates; per (slate, seed, draw): mean field pct, top-0.1% count, $500+ sum, best entry vs real 10th."""
import os, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, d, prize, board
from q424 import pct
from q623 import LABS, base
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); keys, act, pm, pos = base(lab); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; n = len(pts); zz = np.load(f"/home/user/q516/draws_b/draws_{cid}.npz")
    for s in (7, 11):
        pf = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_orc0_u3t1.pkl"
        if not os.path.exists(pf): continue
        L = [tuple(c) for c in pickle.load(open(pf, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        for dn in ("t1", "t2", "t3"):
            Xd = zz[dn].T.astype(np.float32); X = Xd * (np.maximum(pm, .1) / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
            a = A[np.array(selc(L, T.mean(0) + 3 * T.std(0), 50))[T38]]; pz = prize(a, pts, pay)
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], seed=s, draw=dn, mp=float(pct(a, pts).mean()), med=float(np.median(pct(a, pts))), c01=int((a >= pts[max(int(.001 * n) - 1, 0)]).sum()),
                             s500=float(pz[pz >= 500].sum()), top10=int((a >= pts[9]).sum()), g10=float(a.max() - pts[9])))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, LABS): rows += r
    D = pd.DataFrame(rows); os.makedirs("/mnt/project-files/research/q613", exist_ok=True); D.to_pickle("/mnt/project-files/research/q613/q613_lab.pkl")
    for y, g in D.groupby("yr"):
        print(y, len(g), "corr(mp, c01) %.3f  corr(mp, s500) %.3f  corr(mp, g10) %.3f  corr(mp, top10) %.3f" % tuple(np.corrcoef(g.mp, g[c])[0, 1] for c in ("c01", "s500", "g10", "top10")))
    g = D.groupby("date")[["mp", "c01", "s500", "g10"]].mean(); print("per-slate means:\n", g.round(3).to_string()); print("slate-level corr mp~c01 %.3f mp~g10 %.3f" % (np.corrcoef(g.mp, g.c01)[0, 1], np.corrcoef(g.mp, g.g10)[0, 1]))

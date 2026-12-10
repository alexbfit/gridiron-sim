"""Q605 (track 3): Sun-Mon qb1 pools (QB + 1 pass-catcher stacks allowed; research/labx/pools_sunmon_qb1.tar) vs the live Sun-Mon pools, same seeds 13/17/19,
q565 frame (10k Sun-Mon sets t1-t3, ppfix means = pp, or SS x pos factor where a player has no props). Arms: live plan (rank by mean, t3x4+8) and k3 t3x4+8.
Graded on every Sun-Mon $3 20-max board: prize (ROI), field pct, best pct, top-1% entries, win/top10."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [13, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
POOLS = {"live": "/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl", "qb1": "/home/user/q605/qb1/genlab_{cid}_{s}_400_avg_qb1.pkl"}
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if not (lab.get("q400") and "Sun-Mon" in lab["kind"]): return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; fz = f"/home/user/q516/draws_sm/draws_{cid}.npz"
    if not os.path.exists(fz): return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ms = d[d.contest_id == cid]; bds = [b for b in (board(c) for c in d[(d.slate_id == ms.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    z = np.load(fz); ssm = np.array([float(np.mean(lab["X"][k]["ss"])) for k in keys])
    ppm = np.array([float(np.mean(lab["X"][k]["pp"])) for k in keys]); posv = np.array([P[k]["pos"] for k in keys])
    unm = np.array([np.array_equal(np.asarray(lab["X"][k]["sm"]), np.asarray(lab["X"][k]["ss"])) for k in keys]); PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}
    tgt = np.where(unm, ssm * np.array([PF.get(q, 1.0) for q in posv]), ppm)
    for s in SEEDS:
        for pool, pat in POOLS.items():
            g = pat.format(cid=cid, s=s)
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
            for dn in ("t1", "t2", "t3"):
                Xd = z[dn].T.astype(np.float32); X = Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
                m, sd = T.mean(0), T.std(0)
                for rk, sc in (("mean", m), ("k3", m + 3 * sd)):
                    km = selc(L, sc, 50)
                    if len(km) < 11: continue
                    a = A[np.array(km)[T38]]
                    for pts, pay in bds:
                        n = len(pts)
                        rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, seed=s, draw=dn, pool=pool, rank=rk, n=n, prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(),
                                         bp=float((pts < a.max()).mean()), top1=int((a >= pts[max(int(.01 * n) - 1, 0)]).sum()), top10=float(a.max() >= pts[9]), win=float(a.max() >= pts[0])))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 3))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    os.makedirs("/mnt/project-files/research/q605", exist_ok=True); pd.DataFrame(rows).to_pickle("/mnt/project-files/research/q605/q605_lab.pkl"); print("rows", len(rows))

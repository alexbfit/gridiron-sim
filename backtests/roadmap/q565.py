"""Q565: g1.0 on the Sun-Mon 20 (q495 frame: 10k Sun-Mon sets t1-t3, ppfix means, avg pools seeds 7-19), vs the live Sun-Mon plan
(rank by projected mean, t3x4+8), the mean distinct 20, the k3 distinct 20 and q4 (max 4 per QB on the mean / k3 order).
Actual metrics on every Sun-Mon $3 20-max board: prize, field pct, best-entry pct, gap to the real 10th, win."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]; I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def qcap(L, sc, P, N=4, n=20):
    order = list(selc(L, sc, 50)); seen = set(order); order += [j for j in np.argsort(-sc) if j not in seen]; cnt, out = {}, []
    for j in order:
        q = next(i for i in L[j] if P[i]["pos"] == "QB")
        if cnt.get(q, 0) >= N: continue
        cnt[q] = cnt.get(q, 0) + 1; out.append(j)
        if len(out) == n: break
    return np.array(out)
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
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd
            km, kk = selc(L, m, 50), selc(L, k3, 50)
            if len(km) < 20 or len(kk) < 20: continue
            arms = {"live_mean_t38": np.array(km)[T38], "mean_d20": np.array(km[:20]), "k3d20": np.array(kk[:20]), "g1.0": greedy(T >= T.max(1).mean(), k3),
                    "q4_mean": qcap(L, m, P), "q4_k3": qcap(L, k3, P)}
            for arm, ix in arms.items():
                a = A[ix]
                for pts, pay in bds:
                    rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, seed=s, draw=dn, arm=arm, n=len(pts), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean(),
                                     bp=float((pts < a.max()).mean()), g10=a.max() - pts[9], win=float(a.max() >= pts[0]), top10=float(a.max() >= pts[9])))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ["OUT"]); print("rows", len(rows))

"""Q524b: does the oracle projection gain need regenerated pools? Seed-7 pools from genlab_orc (u3t1) at orc0 (control) and orc0.1 (the generator's
means moved 10% toward actual), each selected with props means at a = 0 or a = .10 toward actual (q524 frame, 10k t1-t3). Arms g1.0 / k3d20 / t3x4+8.
Per row: real gap to 10th, top-10, best pct, top-0.1% count, prize, pool's best real lineup minus the 10th."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q550 import greedy
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; PD = "/home/user/t375p/pools"
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    fz = f"/home/user/q516/draws_b/draws_{cid}.npz"; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(fz) or not all(os.path.exists(f"{PD}/genlab_{cid}_7_400_{m}_u3t1.pkl") for m in ("orc0", "orc0.1")): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; n = len(pts); c01 = pts[max(int(.001 * n) - 1, 0)]; z = np.load(fz)
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for pool in ("orc0", "orc0.1"):
        L = [tuple(c) for c in pickle.load(open(f"{PD}/genlab_{cid}_7_400_{pool}_u3t1.pkl", "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        for a in (0.0, 0.10):
            mu = np.maximum((1 - a) * pm + a * act, 0.1)
            for dn in ("t1", "t2", "t3"):
                Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
                k3 = T.mean(0) + 3 * T.std(0); k50 = np.array(selc(L, k3, 50))
                for arm, ix in (("g1.0", greedy(T >= T.max(1).mean(), k3)), ("k3d20", k50[:20]), ("t3x4+8", k50[T38])):
                    s = A[ix]; pz = prize(s, pts, pay)
                    rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, pool=pool, a=a, draw=dn, arm=arm, g10=float(s.max() - pts[9]), top10=int((s >= pts[9]).sum()),
                                     bp=float((pts < s.max()).mean()), c01=int((s >= c01).sum()), prize=float(pz.sum()), poolbest=float(A.max() - pts[9])))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    os.makedirs("/mnt/project-files/research/q524b", exist_ok=True); df = pd.DataFrame(rows); df.to_pickle("/mnt/project-files/research/q524b/q524b_lab.pkl"); print("rows", len(df), "slates", df.cid.nunique())

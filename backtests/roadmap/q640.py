"""Q640: out-of-time check of the Sun-Mon rank rule (Q495: rank by projected mean, live via --rank proj) on 2026 wk 3-13 Sun-Mon slates.
Labs from q640_build.py (live main-week props means, SS ladders on the T3-75 copula, 3 x 10k draw sets), pools genlab_x 'pp' seeds 7/11 (u3t1).
Arms mean vs k3 (and k1), t3x4+8 on every 2026 Sun-Mon $3 20-max board. Copies count via prize() tie-splitting."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if lab.get("kind") != "Sun-Mon 2026": return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; A0 = np.array([P[k]["act"] for k in keys])
    bds = [(c, *board(c)) for c in d[(d.date == lab["date"]) & d.slate_name.str.contains("Sun-Mon") & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id]; bds = [b for b in bds if len(b[1]) >= 100]
    if not bds: return rows
    z = np.load(f"/home/user/q640/draws/draws_{cid}.npz")
    for s in (7, 11):
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_pp.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = A0[Lj].sum(1)
        for dn in ("t1", "t2", "t3"):
            T = z[dn][:, Lj].sum(2); m, sd = T.mean(0), T.std(0)
            for arm, sc in {"mean": m, "k1": m + sd, "k3": m + 3 * sd}.items():
                k50 = selc(L, sc, 50); ix = np.array(k50[:20])[T38]; a = A[ix]; dst = np.r_[a[:3], a[12:]]
                for bc, pts, pay in bds:
                    n = len(pts); pz = prize(a, pts, pay)
                    rows.append(dict(date=lab["date"], W=lab["W"], cid=cid, board=bc, n=n, seed=s, draw=dn, arm=arm, prize=pz.sum(), s500=pz[pz >= 500].sum(), mp=pct(a, pts).mean(),
                                     t1=int((dst >= pts[max(0, int(.01 * n) - 1)]).sum()), t01=int((a >= pts[max(0, int(.001 * n) - 1)]).sum()), top10=int((a >= pts[min(9, n - 1)]).sum()),
                                     best=float(a.max() - pts[min(9, n - 1)]), poolbest=float(A.max() - pts[min(9, n - 1)])))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    os.makedirs("/mnt/project-files/research/q640", exist_ok=True); D = pd.DataFrame(rows); D.to_pickle("/mnt/project-files/research/q640/q640.pkl"); print("rows", len(D), D.date.nunique() if len(D) else 0)

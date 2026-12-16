"""Q647: boom lift .2 (orc0L) vs control (orc0) out of time on the 24 PA lab slates 2024-25, seeds 7/11, 3 draw sets, live t3x4+8 (k3 top 50).
Paired lift - ctl per seed; re-draw control = ctl s11 - ctl s7. Metrics: top-0.1%, top-1%, top 10, prize (ties split, copies count), best vs 10th, mean pct."""
import os, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, d, prize, board
from q424 import pct
from q623 import LABS, base
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; PD = "/home/user/t375p/pools"
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); keys, act, pm, pos = base(lab); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; n = len(pts); zz = np.load(f"/home/user/q516/draws_b/draws_{cid}.npz")
    for s in (7, 11):
        for arm, meth in (("ctl", "orc0"), ("lift", "orc0L")):
            pf = f"{PD}/genlab_{cid}_{s}_400_{meth}_u3t1.pkl"
            if not os.path.exists(pf): continue
            L = [tuple(c) for c in pickle.load(open(pf, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
            for dn in ("t1", "t2", "t3"):
                Xd = zz[dn].T.astype(np.float32); X = Xd * (np.maximum(pm, .1) / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
                a = A[np.array(selc(L, T.mean(0) + 3 * T.std(0), 50))[T38]]; pz = prize(a, pts, pay)
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], seed=s, arm=arm, draw=dn, mp=float(pct(a, pts).mean()),
                                 t01=int((a >= pts[max(int(.001 * n) - 1, 0)]).sum()), t1=int((a >= pts[max(int(.01 * n) - 1, 0)]).sum()),
                                 top10=int((a >= pts[9]).sum()), prize=float(pz.sum()), g10=float(a.max() - pts[9])))
    return rows
def summ(D):
    M = ["t01", "t1", "top10", "prize", "g10", "mp"]; g = D.groupby(["yr", "date", "seed", "arm"])[M].mean().reset_index()
    P = g.pivot_table(index=["yr", "date", "seed"], columns="arm", values=M)
    rng = np.random.default_rng(0)
    def ci(x):
        x = np.asarray(x); x = x[~np.isnan(x)]; b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(4000)]; return x.mean(), *np.percentile(b, [5, 95])
    for lab, sub in (("all", P), ("ex 2025-11-30", P[P.index.get_level_values("date") != "2025-11-30"])):
        for yr in ("2024", "2025", "both"):
            q = sub if yr == "both" else sub[sub.index.get_level_values("yr") == yr]
            if not len(q): continue
            print(f"{lab:14s} {yr}  n{int(q[('t01','lift')].notna().sum())}  " + "  ".join(f"{m} ctl {q[(m,'ctl')][q[(m,'lift')].notna()].mean():.3f} lift-ctl %+.3f [%+.3f,%+.3f]" % ci(q[(m, 'lift')] - q[(m, 'ctl')]) for m in M))
    C = g[g.arm == "ctl"].pivot_table(index=["yr", "date"], columns="seed", values=M).dropna()
    print("re-draw control (ctl s11 - s7), n", len(C), "  " + "  ".join(f"{m} %+.3f [%+.3f,%+.3f]" % ci(C[(m, 11)] - C[(m, 7)]) for m in M))
if __name__ == "__main__":
    F = "/mnt/project-files/research/q647/q647.pkl"
    if not os.path.exists(F) or os.environ.get("RERUN"):
        rows = []
        with Pool(int(os.environ.get("NP", 2))) as p:
            for r in p.imap_unordered(job, LABS): rows += r
        os.makedirs(os.path.dirname(F), exist_ok=True); pd.DataFrame(rows).to_pickle(F)
    summ(pd.read_pickle(F))

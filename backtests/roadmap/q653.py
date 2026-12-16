"""Q653: Sun-Mon boom lift .2 vs none, live rank = projected mean, t3x4+8 on every Sun-Mon $3 20-max board. 2024-25 (q495s frame: ppfix target, draws_sm) and 2026 (q640 frame).
Paired lift - ctl per (slate, seed); copies count via prize()."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; GD = "/home/user/labx/gen/lab"
def score(rows, lab, cid, s, arm, L, Lj, A, X, bds):
    T = X[:, Lj].sum(2); m, sd = T.mean(0), T.std(0)
    for rk, sc in (("mean", m), ("k3", m + 3 * sd)):
        k50 = selc(L, sc, 50)
        if len(k50) < 20: continue
        ix = np.array(k50[:20])[T38]; a = A[ix]; dst = np.r_[a[:3], a[12:]]
        for pts, pay in bds:
            n = len(pts); pz = prize(a, pts, pay)
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, n=n, seed=s, arm=arm, rank=rk, prize=pz.sum(), mp=pct(a, pts).mean(),
                             t1=int((dst >= pts[max(0, int(.01 * n) - 1)]).sum()), t01=int((a >= pts[max(0, int(.001 * n) - 1)]).sum()), top10=int((a >= pts[min(9, n - 1)]).sum()), best=float(a.max() - pts[min(9, n - 1)])))
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    if lab.get("kind") == "Sun-Mon 2026":
        bds = [board(c) for c in d[(d.date == lab["date"]) & d.slate_name.str.contains("Sun-Mon") & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id]; bds = [b for b in bds if len(b[0]) >= 100]
        z = np.load(f"/home/user/q640/draws/draws_{cid}.npz"); Xs = {dn: z[dn] for dn in ("t1", "t2", "t3")}; arms = (("ctl", "pp"), ("lift", "ppL"))
    elif lab.get("q400") and "Sun-Mon" in lab["kind"] and os.path.exists(f"/home/user/q516/draws_sm/draws_{cid}.npz"):
        ms = d[d.contest_id == cid]; bds = [b for b in (board(c) for c in d[(d.slate_id == ms.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].contest_id) if len(b[0]) >= 100]
        z = np.load(f"/home/user/q516/draws_sm/draws_{cid}.npz"); ssm = np.array([float(np.mean(lab["X"][k]["ss"])) for k in keys]); ppm = np.array([float(np.mean(lab["X"][k]["pp"])) for k in keys])
        posv = np.array([P[k]["pos"] for k in keys]); unm = np.array([np.array_equal(np.asarray(lab["X"][k]["sm"]), np.asarray(lab["X"][k]["ss"])) for k in keys]); PF = {"QB": .95, "RB": .80, "WR": .90, "TE": .90}
        tgt = np.where(unm, ssm * np.array([PF.get(q, 1.0) for q in posv]), ppm); Xs = {}
        for dn in ("t1", "t2", "t3"): Xd = z[dn].T.astype(np.float32); Xs[dn] = (Xd * (tgt / np.maximum(Xd.mean(1), 1e-6))[:, None]).T
        arms = (("ctl", "avg"), ("lift", "avgL"))
    else: return rows
    if not bds: return rows
    for s in (7, 11):
        for arm, meth in arms:
            g = f"{GD}/genlab_{cid}_{s}_400_{meth}.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
            for dn, X in Xs.items(): score(rows, lab, cid, s, arm, L, Lj, A, X, bds)
    return rows
if __name__ == "__main__":
    F = "/mnt/project-files/research/q653/q653.pkl"
    if not os.path.exists(F) or os.environ.get("RERUN"):
        rows = []
        with Pool(int(os.environ.get("NP", 2))) as p:
            for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
        os.makedirs(os.path.dirname(F), exist_ok=True); pd.DataFrame(rows).to_pickle(F)
    D = pd.read_pickle(F); M = ["t01", "t1", "top10", "prize", "best", "mp"]; rng = np.random.default_rng(0)
    g = D.groupby(["yr", "date", "seed", "rank", "arm"])[M].mean().reset_index(); P = g.pivot_table(index=["yr", "date", "seed", "rank"], columns="arm", values=M)
    def ci(x):
        x = np.asarray(x); x = x[~np.isnan(x)]; b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(4000)]; return x.mean(), *np.percentile(b, [5, 95])
    for rk in ("mean", "k3"):
        for yr in ("2024", "2025", "2026"):
            q = P[(P.index.get_level_values("yr") == yr) & (P.index.get_level_values("rank") == rk)]
            if not len(q) or ("t01", "lift") not in q: continue
            ok = q[("t01", "lift")].notna() & q[("t01", "ctl")].notna(); best = q[("prize", "ctl")][ok].groupby(level="date").mean().idxmax() if ok.any() else None
            for lab_, qq in (("all", q[ok]), (f"ex {best}", q[ok][q[ok].index.get_level_values("date") != best])):
                print(f"{rk:4s} {yr} {lab_:16s} n{len(qq)}  " + "  ".join(f"{m} ctl {qq[(m, 'ctl')].mean():.3f} lift-ctl %+.3f [%+.3f,%+.3f]" % ci(qq[(m, 'lift')] - qq[(m, 'ctl')]) for m in M))

"""Q315 (researcher): re-grade live selection rules on main labs + labx (seed 7). Rules for the kept 50: rank k3 (live) / mean / p90 / k2 / k4,
exposure cap 35% (live) / 25% / 50%. Metrics: merged t3x4+8 ROI in $3 20-max rooms, n50 gap / top5 / top-1% hits (Q309 MDEs: n50 gap 4.5,
top5 2.8, hits .46). Paired vs live."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
PD = {"main": "/home/user/t375p/pools", "x": "/home/user/labx/gen/lab"}
SRC = [(f, "main") for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))] + [(f, "x") for f in sorted(glob.glob("/home/user/labx/lab_*.pkl"))]
T38 = [0, 1, 2] * 4 + list(range(3, 11))
def job(arg):
    f, src = arg; lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]; g = f"{PD[src]}/genlab_{cid}_7_400_avg.pkl"
    if not len(me) or not os.path.exists(g): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
    T = sum(X[Lj[:, c]] for c in range(9)).T; mu, sd = T.mean(0), T.std(0)
    scores = {"k3": mu + 3 * sd, "mean": mu, "p90": np.percentile(T, 90, 0), "k2": mu + 2 * sd, "k4": mu + 4 * sd}
    arms = {f"{r}_c35": (r, .35) for r in scores} | {"k3_c25": ("k3", .25), "k3_c50": ("k3", .5)}
    kind = "main" if src == "main" else ("early" if "Early" in lab.get("kind", "") else "afternoon")
    for nm, (r, c) in arms.items():
        k50 = selc(L, scores[r], 50, cap=c)
        if len(k50) < 20: continue
        a = np.sort(A[k50])[::-1]; ent = A[[k50[j] for j in T38]] if len(k50) >= 11 else None
        rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), arm=nm, gap=lab["first"] - a[0], top5=a[:5].mean(), h1=int((A[k50] >= lab["top1"]).sum()),
                         prize=sum(prize(ent, p, q).sum() for p, q in boards), cost=60.0 * len(boards)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, SRC): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q315.pkl"); base = df[df.arm == "k3_c35"].set_index("date")
    print("slates", df.date.nunique())
    for nm, g in df.groupby("arm"):
        g = g.set_index("date"); dd = (g[["gap", "top5", "h1"]] - base.loc[g.index, ["gap", "top5", "h1"]])
        yrs = " | ".join(f"{y}: ROI {h.prize.sum()/max(h.cost.sum(),1)-1:+.1%}" for y, h in g.reset_index().groupby("yr"))
        print(f"{nm:8} vs live: gap {dd.gap.mean():+.2f} top5 {dd.top5.mean():+.2f} h1 {dd.h1.mean():+.3f} | t3x4+8 {yrs}")

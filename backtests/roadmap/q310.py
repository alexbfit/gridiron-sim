"""Q310: concentration and Milly-style metrics on the bigger sample: main labs (T3-75, 32 Sundays) + labx (Early / Afternoon, q307_build).
Per slate with a seed-s pool: live20 vs t3x4+8 vs top4x5 in that slate's $3 20-max rooms (q145 merge-and-pay), plus gap / top5 / top-1% hits at n 20
vs the slate's biggest board. argv: seeds (default 7). Reports by sample (main / early / afternoon) and year."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7").split(",")]
I = np.arange(20); PL = {"live20": I, "t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]], "top4x5": np.tile(I[:4], 5)}
PD = {"main": "/home/user/t375p/pools", "x": "/home/user/labx/gen/lab"}
SRC = [(f, "main") for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))] + [(f, "x") for f in sorted(glob.glob("/home/user/labx/lab_*.pkl"))]
def job(arg):
    f, src = arg; pool = lambda cid, s: f"{PD[src]}/genlab_{cid}_{s}_400_avg.pkl"; lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    kind = "main" if src == "main" else ("early" if "Early" in lab.get("kind", "") else ("sunmon" if "Sun-Mon" in lab.get("kind", "") else "afternoon"))
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [(c,) + tuple(board(c)) for c in rooms.contest_id]; boards = [b for b in boards if len(b[1]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in SEEDS:
        g = pool(cid, s)
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        k50 = selc(L, k3, 50)
        if len(k50) < 20: continue
        kk = k50[0:40:2] if len(k50) >= 40 else k50[:20]
        a = A[kk]; srt = np.sort(a)[::-1]; ar = A[k50[:20]]
        rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm="metrics", gap=lab["first"] - srt[0], top5=srt[:5].mean(), h1=int((a >= lab["top1"]).sum()), nrooms=len(boards)))
        for nm, ix in PL.items():
            for c_, pts, pay in boards: rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=nm, cid=c_, prize=prize(a[ix], pts, pay).sum(), cost=60.0))
        for nm, ix in (("r_top20", I), ("r_t3x4+8", PL["t3x4+8"])):
            for c_, pts, pay in boards: rows.append(dict(kind=kind, yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=nm, cid=c_, prize=prize(ar[ix], pts, pay).sum(), cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, SRC): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q310.pkl"); m = df[df.arm == "metrics"]; r = df[df.arm != "metrics"]
    print("slates with pools:", m.groupby(["kind", "yr"]).date.nunique().to_dict(), " $3 20-max rooms:", r[r.arm == "live20"].groupby("kind").size().to_dict())
    print(m.groupby("kind")[["gap", "top5", "h1"]].mean().round(2))
    for (k, nm), g in r.groupby(["kind", "arm"]):
        print(f"{k:9} {nm:7} " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} (rooms {len(h)})" for y, h in g.groupby("yr")))
    for nm, g in r.groupby("arm"):
        print(f"ALL       {nm:7} " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} (rooms {len(h)})" for y, h in g.groupby("yr")) + f" | total {g.prize.sum()/g.cost.sum()-1:+.1%}")

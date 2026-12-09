"""Q368 + Q369 (researcher). Main labs + labx (seed 7). Q369: 150-max rooms (any fee): 150 distinct (kept 150, k3 + 35%) vs top5 x10 + next 100
vs top10 x5 + next 100. Q368: the merged t3x4+8 vs #1-20 in $3 20-max rooms split by field size and top-prize share (1st / pool), 2024 | 2025-26."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
PD = {"main": "/home/user/t375p/pools", "x": "/home/user/labx/gen/lab"}
SRC = [(f, "main") for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))] + [(f, "x") for f in sorted(glob.glob("/home/user/labx/lab_*.pkl"))]
I = np.arange(150); P150 = {"distinct150": I, "top5x10+100": np.r_[np.tile(I[:5], 10), I[5:105]], "top10x5+100": np.r_[np.tile(I[:10], 5), I[10:110]]}
def job(arg):
    f, src = arg; lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]; g = f"{PD[src]}/genlab_{cid}_7_400_avg.pkl"
    if not len(me) or not os.path.exists(g): return rows
    rooms = d[d.slate_id == me.slate_id.iloc[0]]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
    T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k50 = selc(L, k3, 50); k150 = selc(L, k3, 150)
    for _, r in rooms.iterrows():
        fee = float(r.entry_fee); 
        if fee <= 0: continue
        if r.max_per_user == 20 and fee == 3 and len(k50) >= 20:
            pts, pay = board(r.contest_id)
            if len(pts) < 100: continue
            a = A[k50[:20]]; share = pay[0] / max(pay.sum(), 1)
            for nm, ix in (("top20", np.arange(20)), ("t3x4+8", np.r_[np.tile([0, 1, 2], 4), np.arange(3, 11)])):
                rows.append(dict(q="368", yr=str(lab["date"])[:4], arm=nm, NF=len(pts), share=share, prize=prize(a[ix], pts, pay).sum(), cost=fee * 20))
        if r.max_per_user >= 150 and len(k150) >= 110:
            pts, pay = board(r.contest_id)
            if len(pts) < 500: continue
            a = A[k150]
            for nm, ix in P150.items():
                ix = ix[ix < len(a)]
                rows.append(dict(q="369", yr=str(lab["date"])[:4], arm=nm, NF=len(pts), fee=fee, prize=prize(a[ix], pts, pay).sum(), cost=fee * len(ix)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, SRC): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q369.pkl"); df["yy"] = np.where(df.yr == "2024", "2024", "2025-26")
    roi = lambda h: f"{h.prize.sum()/h.cost.sum()-1:+.1%} ({len(h)})"
    a = df[df.q == "369"]
    print("Q369 150-max rooms by fee band:")
    a["fb"] = pd.cut(a.fee, [0, 1.5, 5.5, 25, 1e9], labels=["<=$1", "$2-5", "$6-25", "$25+"])
    for (fb, nm), h in a.groupby(["fb", "arm"], observed=True): print(f"  {fb:5} {nm:12} " + " | ".join(f"{y}: {roi(k)}" for y, k in h.groupby("yy")))
    for nm, h in a.groupby("arm"): print(f"  ALL   {nm:12} " + " | ".join(f"{y}: {roi(k)}" for y, k in h.groupby("yy")))
    b = df[df.q == "368"]; b["size"] = pd.cut(b.NF, [0, 2500, 6000, 20000, 1e9], labels=["<2.5K", "2.5-6K", "6-20K", "20K+"]); b["sh"] = pd.qcut(b.share, 3, labels=["flat", "mid", "top-heavy"])
    print("Q368 $3 20-max: t3x4+8 vs top20")
    for col in ("size", "sh"):
        for (c, nm), h in b.groupby([col, "arm"], observed=True): print(f"  {col}={c:9} {nm:7} " + " | ".join(f"{y}: {roi(k)}" for y, k in h.groupby("yy")))

"""Q398: Early Only $0.5 150-max rooms (the only other Early room type in the archive): 150 k3 (+35% cap) lineups from the 400 pool, distinct, vs the slate's $3 20-max t3x4+8 result. argv seeds."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in sys.argv[1].split(",")]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []
    if "Early" not in lab.get("kind", ""): return rows
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 150) & (d.entry_fee == 0.5)]
    bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    if not bds: return rows
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in SEEDS:
        g = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        k150 = selc(L, k3, 150)
        for n in (150, 50, 20):
            if len(k150) < n: continue
            for pts, pay in bds: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, n=n, NF=len(pts), prize=prize(A[k150[:n]], pts, pay).sum(), cost=0.5 * n))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/labx/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q398.pkl")
    for (n, s), g in df.groupby(["n", "seed"]):
        print(f"n{n:3d} seed {s}: " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.0%} (rooms {len(h)}, ex-top3 {(h.prize.sum()-np.sort(h.prize.values)[-3:].sum())/h.cost.sum()-1:+.0%})" for y, h in g.groupby("yr")))

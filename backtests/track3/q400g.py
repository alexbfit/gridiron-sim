"""T3-145 grading (Q400 part 2): 2026 Early, $3 20-max real boards, our blend (labe) vs SaberSim means (labx), same slates and seeds.
k3 + 35% kept 50 on each source's own draws; arms: r_top20 (rank 1-20) and r_t3x4+8 (rank #1-#3 x4 + #4-#11, the live plan). Merge-and-pay as q145/q310."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from q279 import selc, board, prize, d
I = np.arange(20); PL = {"r_top20": I, "r_t3x4+8": np.r_[np.tile(I[:3], 4), I[3:11]]}
SRC = {"ss": ("/home/user/labx", "/home/user/labx/gen/lab"), "blend": ("/home/user/labe", "/home/user/labe/gen/lab")}
rows = []
for f in sorted(glob.glob("/home/user/labe/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [(c,) + tuple(board(c)) for c in rooms.contest_id]; boards = [b for b in boards if len(b[1]) >= 100]
    for src, (LD, PD) in SRC.items():
        lab = pickle.load(open(f"{LD}/lab_{cid}.pkl", "rb")); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
        X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
        for s in (7, 11):
            g = f"{PD}/genlab_{cid}_{s}_400_avg.pkl"
            if not os.path.exists(g): continue
            L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in pos_ for i in c)]; Lj = np.array([[pos_[i] for i in c] for c in L])
            A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
            k50 = selc(L, k3, 50); ar = A[k50[:20]]
            rows.append(dict(src=src, date=lab["date"], seed=s, arm="metrics", top5=np.sort(A[k50])[::-1][:5].mean(), h1=int((A[k50] >= lab["top1"]).sum()), best=A[k50].max() - lab["first"], nrooms=len(boards)))
            for nm_, ix in PL.items():
                for c_, pts, pay in boards: rows.append(dict(src=src, date=lab["date"], seed=s, arm=nm_, cid=c_, prize=prize(ar[ix], pts, pay).sum(), cost=60.0))
D = pd.DataFrame(rows); D.to_pickle("/home/user/gridiron-sim/backtests/cache/weekly/q400g.pkl") if os.path.isdir("/home/user/gridiron-sim/backtests/cache/weekly") else None
m = D[D.arm == "metrics"]; print(m.groupby(["src", "seed"])[["top5", "h1", "best", "nrooms"]].mean().round(2).to_string())
r = D[D.arm != "metrics"]; rng = np.random.default_rng(400)
for (src, arm), g in r.groupby(["src", "arm"]):
    S = g.groupby(["date", "seed"]).agg(p=("prize", "sum"), c=("cost", "sum")); bs = [(lambda b: b.p.sum() / b.c.sum() - 1)(S.iloc[rng.integers(len(S), size=len(S))]) for _ in range(2000)]
    top3 = np.sort(g.prize.values)[::-1][:3].sum()
    print(f"{src:5} {arm:9} rooms {len(g):3d} slate-seeds {len(S):2d} ROI {g.prize.sum()/g.cost.sum()-1:+.0%} ex-top3 {(g.prize.sum()-top3)/g.cost.sum()-1:+.0%} P(slate>0) {((S.p/S.c-1)>0).mean():.2f} boot P(ROI>0) {np.mean(np.array(bs)>0):.2f}")

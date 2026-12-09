"""Q288 (roadmap): does the k3 order add anything inside the top 10? t3x4+8 with the k3 top 3 vs a RANDOM 3 of the live20's top 10 (x4) + the
next 8 distinct in k3 order (excluding the chosen), 200 reps per slate-seed, and a random 3 of ranks 4-10. $3 20-max rooms, seeds 7/11/13/17/19."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    rng = np.random.default_rng(int(cid) % 2**31)
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        a = A[selc(L, k3, 50)[0:40:2]]
        def plan(top):
            rest = [i for i in range(20) if i not in top][:8]; return a[np.r_[np.tile(top, 4), rest]]
        arms = {"k3top3": [plan([0, 1, 2])], "rand3of10": [plan(sorted(rng.choice(10, 3, replace=False))) for _ in range(200)],
                "rand3of4-10": [plan(sorted(rng.choice(np.arange(3, 10), 3, replace=False))) for _ in range(200)], "live20": [a]}
        for arm, plans in arms.items():
            pz = np.mean([[prize(x, pts, pay).sum() for pts, pay in boards] for x in plans], 0)
            for (pts, pay), z in zip(boards, pz): rows.append(dict(date=str(lab["date"]), seed=s, arm=arm, prize=z, cost=60.0))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df["yr"] = df.date.str[:4]; df.to_pickle("/home/user/q182/q288.pkl")
    for arm, g in df.groupby("arm"):
        print(f"{arm:12} " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%}" for y, h in g.groupby("yr")) + "   per-seed 2024/2025: " +
              " ".join(f"{s}:{g[(g.seed==s)&(g.yr=='2024')].prize.sum()/g[(g.seed==s)&(g.yr=='2024')].cost.sum()-1:+.0%}/{g[(g.seed==s)&(g.yr=='2025')].prize.sum()/g[(g.seed==s)&(g.yr=='2025')].cost.sum()-1:+.0%}" for s in (7, 11, 13, 17, 19)))

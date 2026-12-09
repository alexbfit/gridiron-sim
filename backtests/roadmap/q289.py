"""Q289 (researcher): the tail of 8 in t3x4+8. Top 3 = k3 top 3 of the live 20 (x4). Tails: next8 (live20 ranks 4-11, current);
qb2 (walk the kept-50 k3 order, max 2 lineups per QB across all 11 distinct); newqb (best k3 lineup in the full pool for each of up to 8 QBs
not in the top 3, ordered by that lineup's k3; fill with next8 if short). $3 20-max rooms, seeds 7/11/13/17/19, 2024 | 2025.
Per-Sunday profit sd and P(t3x4+8 variant season profit < live20) by slate bootstrap of 18 Sundays."""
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
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        kept = selc(L, k3, 50); live = kept[0:40:2]; top = live[:3]
        qb = lambda j: next(i for i in L[j] if P[i]["pos"] == "QB")
        tails = {"next8": live[3:11]}
        cnt = {}; [cnt.__setitem__(qb(j), cnt.get(qb(j), 0) + 1) for j in top]; t = []
        for j in kept:
            if j in top or len(t) >= 8: continue
            if cnt.get(qb(j), 0) < 2: t.append(j); cnt[qb(j)] = cnt.get(qb(j), 0) + 1
        tails["qb2"] = t + [j for j in live[3:] if j not in t and j not in top][:8 - len(t)]
        used = {qb(j) for j in top}; best = {}
        for j in np.argsort(-k3):
            q = qb(j)
            if q not in used and q not in best: best[q] = j
        t = list(best.values())[:8]; tails["newqb"] = t + [j for j in live[3:] if j not in t][:8 - len(t)]
        plans = {k: A[np.r_[np.tile(top, 4), v]] for k, v in tails.items()}; plans["live20"] = A[live]
        for arm, a in plans.items():
            pz = sum(prize(a, pts, pay).sum() for pts, pay in boards)
            rows.append(dict(date=str(lab["date"]), seed=s, arm=arm, prize=pz, cost=60.0 * len(boards)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df["yr"] = df.date.str[:4]; df["pl"] = df.prize - df.cost; df.to_pickle("/home/user/q182/q289.pkl")
    rng = np.random.default_rng(3)
    for y, g in df.groupby("yr"):
        W = g.pivot_table(index=["date", "seed"], columns="arm", values="pl"); C = g.pivot_table(index=["date", "seed"], columns="arm", values="cost")
        ds = W.index.get_level_values(0).unique().values
        for arm in ("next8", "qb2", "newqb", "live20"):
            bs = []
            for _ in range(2000):
                pick = rng.choice(ds, 18); sub = W.loc[pick]; bs.append(sub[arm].sum() - sub["live20"].sum())
            print(f"{y} {arm:7} ROI {W[arm].sum()/C[arm].sum():+.1%}  per-Sunday-set profit sd ${W[arm].std():.0f}  share of sets >0 {np.mean(W[arm] > 0):.2f}  P(18-Sunday total < live20) {np.mean(np.array(bs) < 0):.2f}")

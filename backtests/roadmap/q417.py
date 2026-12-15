"""Q417: anatomy of the profit. Main labs, seeds 7-19, t3x4+8 and distinct top 20 in real $3 20-max rooms: prize by k3 rank of the lineup, share from the biggest slate-seeds, and what the winning lineups look like (rank, own sum, featured game)."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k = list(selc(L, k3, 50))
        if len(k) < 20: continue
        ix = [0, 1, 2] * 4 + list(range(3, 11))
        for bi, b in enumerate(bds):
            pz = prize(A[[k[i] for i in ix]], *b)
            for slot, (rk, p_) in enumerate(zip(ix, pz)):
                j = k[rk]; games = pd.Series([P[i]["game"] for i in L[j]]).value_counts()
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, room=bi, rank=rk, prize=p_, own=sum((P[i]["own"] or 0) for i in L[j]), fg=games.iloc[0], pts=A[j], top1=lab["top1"]))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q417.pkl"); tot = df.prize.sum()
    df["band"] = pd.cut(df["rank"], [-1, 0, 2, 6, 10], labels=["#1", "#2-3", "#4-7", "#8-11"])
    print("prize share by k3 rank band (t3x4+8 slots):", (df.groupby("band", observed=True).prize.sum() / tot).round(3).to_dict(), "| cost share", (df.groupby("band", observed=True).size() / len(df)).round(3).to_dict())
    ss = df.groupby(["date", "seed"]).prize.sum().sort_values(ascending=False); print("share of all prize from the top 5 / top 10 slate-seeds of", len(ss), ":", round(ss.iloc[:5].sum() / tot, 2), round(ss.iloc[:10].sum() / tot, 2))
    big = df[df.prize >= 500]; print("cashes >= $500:", len(big), "by rank", big["rank"].value_counts().sort_index().to_dict(), "| featured-game size", big.fg.value_counts().sort_index().to_dict(), "| own sum median big vs all", round(big.own.median(), 1), round(df.own.median(), 1))
    print("per-rank ROI per slot:", (df.groupby("rank").prize.mean() / 3 - 1).round(2).to_dict())

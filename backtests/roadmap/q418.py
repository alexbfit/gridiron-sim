"""Q418: same 20 in every $3 20-max room vs different slices per room, main T3-75 labs (slates with 2+ rooms), seeds 7-19, SS draws, rank order of the k3 kept 50.
same = t3x4+8 (#1-3 x4 + #4-11) in every room; slice = room r gets t3x4+8 from ranks 11r..11r+10; shared = #1-3 x4 in every room + room-specific fillers #4+8r..#11+8r. Rooms ordered big to small."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [7, 11, 13, 17, 19]
def plan(k, a0, f0): return [k[a0], k[a0 + 1], k[a0 + 2]] * 4 + k[f0:f0 + 8]
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)].sort_values("entries", ascending=False)
    bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100][:4]
    if len(bds) < 2: return rows
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in SEEDS:
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0); k = list(selc(L, k3, 50))
        if len(k) < 11 * len(bds): continue
        for arm in ("same", "slice", "shared"):
            pz = []
            for r, b in enumerate(bds):
                ix = plan(k, 0, 3) if arm == "same" else (plan(k, 11 * r, 11 * r + 3) if arm == "slice" else plan(k, 0, 3 + 8 * r))
                pz.append(prize(A[ix], *b).sum())
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=arm, nroom=len(bds), prize=sum(pz), cost=60.0 * len(bds), hit3=int(max(pz) >= 180)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q418.pkl"); print("slate-seeds", len(df) // 3, "rooms/slate", round(df.nroom.mean(), 1))
    for y, g in df.groupby("yr"):
        out = []
        for a, h in g.groupby("arm"):
            S = h.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum")); b = S.p.idxmax(); sd = h.groupby(["date", "seed"]).apply(lambda q: q.prize.sum() / q.cost.sum() - 1)
            out.append(f"{a} ROI {S.p.sum()/S.c.sum()-1:+.0%} (w/o best slate {(S.p.sum()-S.p[b])/(S.c.sum()-S.c[b])-1:+.0%}) P(any room>=3x) {h.hit3.mean():.2f} p10 slate {sd.quantile(.1):+.0%}")
        print(y, " | ".join(out))

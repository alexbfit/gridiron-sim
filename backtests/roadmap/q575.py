"""Q575: a second $3 20-max main room. Same g1.0 20 in both rooms vs a greedy 40 split two ways (alternate picks, or #1-20 / #21-40), plus the k3 distinct
20 twice as reference. Rooms: the two biggest $3 20-max main boards of the slate (>= 100 entries). q554 frame: props, 10k t1-t3, 24 PA slates x 5 seeds.
Per slate-run: total prize / $120, best single payout, best gap to the real 10th in each room, any $1K+ / $10K+ payout."""
import os, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q550 import greedy
SEEDS = [7, 11, 13, 17, 19]
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if len(bds) < 2: return rows
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = sum(X[Lj[:, c]] for c in range(9)).T
            k3 = T.mean(0) + 3 * T.std(0); g40 = greedy(T >= T.max(1).mean(), k3, n=40); k50 = np.array(selc(L, k3, 50))
            arms = {"same20": (g40[:20], g40[:20]), "split_alt": (g40[0::2], g40[1::2]), "split_seq": (g40[:20], g40[20:]), "k3_same20": (k50[:20], k50[:20])}
            for arm, (ia, ib) in arms.items():
                pr, top, gaps = 0.0, 0.0, []
                for ix, (pts, pay) in zip((ia, ib), bds[:2]):
                    a = A[ix]; pz = prize(a, pts, pay); pr += pz.sum(); top = max(top, pz.max()); gaps.append(a.max() - pts[9])
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, draw=dn, arm=arm, n1=len(bds[0][0]), n2=len(bds[1][0]), m=pr / 120, top=top,
                                 g10_a=gaps[0], g10_b=gaps[1], hit1k=float(top >= 1000), hit10k=float(top >= 10000)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(3) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q182/q575.pkl"); df = df[df.yr.isin(["2024", "2025"])]
    pd.set_option("display.width", 200)
    print(df.groupby(["yr", "arm"])[["n1", "n2", "m", "top", "g10_a", "g10_b", "hit1k", "hit10k"]].mean().round(4))
    b = df[df.arm == "same20"].set_index(["date", "seed", "draw"])
    for a in ("split_alt", "split_seq", "k3_same20"):
        x = df[df.arm == a].set_index(["date", "seed", "draw"]); dd = (x[["m", "g10_a", "g10_b", "hit1k"]] - b[["m", "g10_a", "g10_b", "hit1k"]]); dd["yr"] = x.yr
        for yr in ("2024", "2025"):
            s_ = dd[dd.yr == yr].groupby(level=0)[["m", "g10_a", "g10_b", "hit1k"]].mean()
            print(a, "- same20", yr, s_.mean().round(4).to_dict(), "t", (s_.mean() / (s_.std() / np.sqrt(len(s_)))).round(1).to_dict(), "slates", len(s_))

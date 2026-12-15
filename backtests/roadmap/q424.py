"""Q424: higher-power live review metric. Main labs (T3-75), seeds via argv, means arm XK env (props default). For every $3 20-max room, our t3x4+8 20
(ranks 0-10 of k3+35% kept 50) gets: mean field percentile of the 20 entries, top-1% count, ROI multiple. Null = a field-like player: 11 random
board lineups from the same room in the same t3x4+8 copy pattern (200 null draws per room). Power of mean-percentile and top-1% rules vs ROI."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
SEEDS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "7").split(",")]; XK = os.environ.get("XK", "props")
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def pct(ours, pts):  # share of the board strictly below + half ties
    asc = pts[::-1]; lo = np.searchsorted(asc, ours - .005); hi = np.searchsorted(asc, ours + .005); return (lo + .5 * (hi - lo)) / len(pts)
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [(c,) + tuple(board(c)) for c in rooms.contest_id]; boards = [b for b in boards if len(b[1]) >= 100]
    X = np.stack([np.asarray(lab["X"][k][XK], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    rng = np.random.default_rng(int(cid) % 100000)
    for s in SEEDS:
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        k50 = selc(L, k3, 50)
        if len(k50) < 20: continue
        a = A[k50[:20]][T38]
        for c_, pts, pay in boards:
            t1 = pts[max(0, int(np.ceil(.01 * len(pts))) - 1)]
            nb = rng.integers(len(pts), size=(200, 11)); npts = pts[nb][:, T38[:20] if False else np.r_[np.tile([0, 1, 2], 4), np.arange(3, 11)]]
            rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, cid=c_, n=len(pts), mp=pct(a, pts).mean(), t1=int((a >= t1).sum()), m=prize(a, pts, pay).sum() / 60,
                             nmp=pct(npts.ravel(), pts).reshape(200, 20).mean(1), nt1=(npts >= t1).sum(1)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows); df.to_pickle(f"/home/user/q182/q424_{XK}.pkl")
    print(f"XK {XK} rooms {len(df)}"); print(df.groupby("yr")[["mp", "t1", "m"]].mean().round(3), "\nnull mean pct", np.mean(np.stack(df.nmp)).round(3), "null t1", np.mean(np.stack(df.nt1)).round(3))

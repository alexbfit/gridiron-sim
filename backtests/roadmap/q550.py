"""Q550: greedy 20 distinct lineups maximizing P(our best >= t) on the selection draws, vs the k3 distinct 20 (k3 + .35 cap kept 50, top 20).
t = r x E_draws[pool max] per slate (field-free stand-in for the simulated 10th place; r 1.2 ~ the 2024 mean ratio of the real PA 10th
to the pool max, so r 1.2 is fit on 2024 and 2025 is the hold-out; r 1.0/1.1 shown too). Greedy: each step adds the lineup covering the
most still-uncovered selection draws (ties -> k3). 10k PA lab: draws_b t1-t3, props means, avg pools seeds 7/11/13.
Select on one draw set, score sim metrics on the other two (independent re-draws): P(any entry > real 10th), P(any > real 1st).
Actual metrics: best - real 10th, real top-10 / 1st hit, top-1000 / top-0.1% counts, prize, field pct. Re-draw control = k3 picked on
another set."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
from q424 import pct
SEEDS = [int(x) for x in os.environ.get("SEEDS", "7,11,13").split(",")]; RS = tuple(float(x) for x in os.environ.get("RS", "1.0,1.1,1.2").split(",")); SETS = ("t1", "t2", "t3")
def greedy(H, base, n=20):
    cov = np.zeros(H.shape[0], bool); out = []
    for _ in range(n):
        g = (H & ~cov[:, None]).sum(0).astype(float) + 1e-6 * base; g[out] = -1
        j = int(np.argmax(g)); out.append(j); cov |= H[:, j]
    return np.array(out)
def job(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; tenth, first = pts[9], pts[0]; h1k, h01 = pts[999], pts[max(int(.001 * len(pts)) - 1, 0)]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        TT = {}
        for dn in SETS:
            Xd = z[dn].T.astype(np.float32); X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]; TT[dn] = sum(X[Lj[:, c]] for c in range(9)).T
        for sel in SETS:
            T = TT[sel]; m, sd = T.mean(0), T.std(0); k3 = m + 3 * sd; mx = T.max(1).mean()
            arms = {"k3d20": np.array(selc(L, k3, 50)[:20])}
            for r in RS: arms[f"g{r}"] = greedy(T >= r * mx, k3)
            for arm, ix in arms.items():
                a = A[ix]; ev = [TT[e][:, ix].max(1) for e in SETS if e != sel]
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=len(pts), seed=s, draw=sel, arm=arm, ix=ix,
                                 p10=np.mean([(v > tenth).mean() for v in ev]), p1=np.mean([(v > first).mean() for v in ev]),
                                 nqb=len({L[j][0] for j in ix}), g10=a.max() - tenth, top10=float(a.max() >= tenth), win=float(a.max() >= first),
                                 c1k=int((a >= h1k).sum()), c01=int((a >= h01).sum()), prize=prize(a, pts, pay).sum(), mp=pct(a, pts).mean()))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/q182/q550.pkl")); print("rows", len(rows))

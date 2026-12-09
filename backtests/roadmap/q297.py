"""Q297 (researcher): QB exposure inside t3x4+8. Arms: base; dq2 (top 3 must have 2+ distinct QBs: if live ranks 1-3 share one QB, swap rank 3
for the next live20 lineup with another QB); cap50 (greedy over live20 order: top slots x4 then tail x1, skip a lineup if it would put any QB
over 10 of 20 entries). Lab 2024-25 (mean arm argv: ss / props), seeds 7-19, $3 20-max rooms; QB share of the biggest QB reported."""
import os, sys, glob, pickle, collections, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import selc, board, prize, d
ARM = sys.argv[1]
def plans(live, qb):
    base = live[:3] * 4 + live[3:11]; out = {"base": base}
    t = live[:3]
    if len({qb(j) for j in t}) == 1:
        alt = next((j for j in live[3:] if qb(j) != qb(t[0])), None)
        if alt is not None: t = [live[0], live[1], alt]
    out["dq2"] = t * 4 + [j for j in live if j not in t][:8]
    c = collections.Counter(); top, tail = [], []
    for j in live:
        k = 4 if len(top) < 3 else 1
        if c[qb(j)] + k > 10: continue
        (top if len(top) < 3 else tail).append(j); c[qb(j)] += k
        if len(tail) >= 8: break
    out["cap50"] = top * 4 + tail
    return out
def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    boards = [board(c) for c in rooms.contest_id]; boards = [b for b in boards if len(b[0]) >= 100]
    X = np.stack([np.asarray(lab["X"][k][ARM], np.float32) for k in keys])
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13, 17, 19):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(act(i) for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        live = list(selc(L, k3, 50)[0:40:2]); qb = lambda j: next(i for i in L[j] if P[i]["pos"] == "QB")
        for nm, pl in plans(live, qb).items():
            mx = max(collections.Counter(qb(j) for j in pl).values()) / len(pl)
            for pts, pay in boards: rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), seed=s, arm=nm, n=len(pl), mxqb=mx, prize=prize(A[pl], pts, pay).sum(), cost=3.0 * len(pl)))
    return rows
if __name__ == "__main__":
    rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
    df = pd.DataFrame(rows)
    for nm, g in df.groupby("arm"):
        print(f"{ARM:5} {nm:6} top-QB share {g.mxqb.mean():.2f}  " + " | ".join(f"{y}: ROI {h.prize.sum()/h.cost.sum()-1:+.1%} sd/Sunday-set ${h.groupby(['date','seed']).prize.sum().std():.0f}" for y, h in g.groupby("yr")))

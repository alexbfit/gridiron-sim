"""Q394: overlap of the top-3 QBs (t3x4+8's x4 lineups) between main and Early Only on the same Sunday, seeds 7/11, and the rank-order fallback: Early top 3 skipping lineups whose QB is in main's top 3 (ROI vs plain)."""
import os, glob, pickle, numpy as np, pandas as pd
from q279 import selc, board, prize, d
def top(lab, pool, n=11):
    P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    L = [tuple(c) for c in pickle.load(open(pool, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
    k50 = selc(L, k3, 50); qb = [next(P[i]["name"] for i in L[j] if P[i]["pos"] == "QB") for j in k50]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    A = np.array([sum(act(i) for i in L[j]) for j in k50]); return qb, A
M = {str(pickle.load(open(f, "rb"))["date"]): f for f in glob.glob("/home/user/t375b/labs/lab_*.pkl")}
rows = []
for f in glob.glob("/home/user/labx/lab_*.pkl"):
    lab = pickle.load(open(f, "rb"))
    if "Early" not in lab.get("kind", "") or str(lab["date"]) not in M: continue
    ml = pickle.load(open(M[str(lab["date"])], "rb")); cid = str(lab["cid"])
    me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]; bds = [b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100]
    for s in (7, 11):
        pe = f"/home/user/labx/gen/lab/genlab_{cid}_{s}_400_avg.pkl"; pm = f"/home/user/t375p/pools/genlab_{ml['cid']}_{s}_400_avg.pkl"
        if not (os.path.exists(pe) and os.path.exists(pm)): continue
        qm, _ = top(ml, pm); qe, Ae = top(lab, pe)
        if len(Ae) < 20: continue
        ov = len(set(qe[:3]) & set(qm[:3]))
        keep = [j for j in range(len(qe)) if qe[j] not in set(qm[:3])]; alt = keep[:3] + [j for j in range(len(qe)) if j not in keep[:3]][:8]
        base = list(range(3)) * 4 + list(range(3, 11)); altp = alt[:3] * 4 + alt[3:11]
        for b in bds: rows.append(dict(date=str(lab["date"]), yr=str(lab["date"])[:4], seed=s, ov=ov, base=prize(Ae[base], *b).sum(), alt=prize(Ae[altp], *b).sum(), cost=60.0))
df = pd.DataFrame(rows); u = df.drop_duplicates(["date", "seed"])
print("Sunday-seeds", len(u), "mean # of Early top-3 QBs also in main top 3:", round(u.ov.mean(), 2), "share with any overlap", round((u.ov > 0).mean(), 2))
for y, g in df.groupby("yr"): print(y, f"Early t3x4+8 ROI plain {g.base.sum()/g.cost.sum()-1:+.0%} vs skip-main-QBs {g.alt.sum()/g.cost.sum()-1:+.0%} (rooms {len(g)})")

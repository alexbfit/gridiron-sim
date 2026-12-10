"""Q498 pool ceiling: per slate x seed, best actual score in the whole avg pool (and its rank of pool projection) vs the biggest room's real 1st / 10th score."""
import glob, pickle, os, numpy as np, pandas as pd
from q279 import board, d
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; me = d[d.contest_id == cid]
    if not len(me): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: continue
    pts = bds[0][0]; act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in (7, 11, 13):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg{os.environ.get('PT', '')}.pkl"
        if not os.path.exists(g): continue
        L = pickle.load(open(g, "rb"))["cands"]; A = np.array([sum(act(i) for i in c) for c in L])
        rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"]), n=len(pts), seed=s, pool=len(L), best=A.max(), n_ge10=(A >= pts[9]).sum(), n_ge1=(A >= pts[0]).sum(), first=pts[0], tenth=pts[9]))
r = pd.DataFrame(rows); r = r[r.yr.isin(["2024", "2025"])]; r.to_pickle(os.environ.get("OUT", "/home/user/q182/q498p.pkl"))
for big, g in r.groupby(r.n >= 100000):
    print("PA 100K+" if big else "smaller", f"slate-seeds {len(g)}, pool size {g.pool.mean():.0f}, pool best - 10th {(g.best - g.tenth).mean():+.1f}, share with >=1 pool lineup >= 10th {(g.n_ge10 > 0).mean():.2f}, >= 1st {(g.n_ge1 > 0).mean():.2f}, mean count >= 10th {g.n_ge10.mean():.1f}")

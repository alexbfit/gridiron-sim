"""Q526 under g1.0: does the pool's best actual lineup carry through to the entered 20? gapH = pool best - hindsight optimum H; H is fixed
per slate, so within a slate gapH moves 1:1 with the pool best. Data: q555_props.pkl (props, 5 seeds x 3 sets; arms g1.0 / k3d20 /
t3x4+8). Per slate, demean pool best and entered best over seeds; slope / r of entered best on pool best per year and arm; share of runs
where the entered 20 holds the pool's best lineup; mean shortfall entered best vs pool best."""
import os, pickle, glob, numpy as np, pandas as pd
from q279 import board, d
df = pd.read_pickle("/home/user/q182/q555_props.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
PB, TEN = {}, {}
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]
    if cid not in set(df.cid): continue
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    TEN[cid] = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))[0][0][9]
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    for s in sorted(set(df.seed)):
        g = f"/home/user/t375p/pools/genlab_{cid}_{s}_400_avg.pkl"
        if os.path.exists(g): PB[(cid, s)] = max(sum(act(i) for i in c) for c in pickle.load(open(g, "rb"))["cands"])
df["pool_g10"] = [PB[(c, s)] - TEN[c] for c, s in zip(df.cid, df.seed)]
for (arm, yr), g in df.groupby(["arm", "yr"]):
    h = g.groupby(["cid", "seed"])[["pool_g10", "g10"]].mean().reset_index()
    x = h.pool_g10 - h.groupby("cid").pool_g10.transform("mean"); y = h.g10 - h.groupby("cid").g10.transform("mean")
    b = np.polyfit(x, y, 1)[0]; r = np.corrcoef(x, y)[0, 1]
    print(f"{arm:7s} {yr}: slate-seeds {len(h)}, within-slate slope {b:+.2f} (r {r:+.2f}); holds pool best {np.mean(np.abs(g.g10 - g.pool_g10) < .01):.0%}; "
          f"entered best {(g.pool_g10 - g.g10).mean():.1f} pts below pool best; pool best - 10th {g.pool_g10.mean():+.1f}")

"""Q515: field ties (dupes + equal scores) of our #1-#3 on the real PA boards, k3 vs p999 vs cvar995 (q515.pkl, 5 seeds x 3 draws, 2024-25, 100K+).
Ties = field entries within .005 of the lineup's actual total (what we'd split with). Split share at a 1st / top-10 finish = 1 / (1 + ties)."""
import numpy as np, pandas as pd
from q279 import board, d
df = pd.read_pickle("/home/user/q182/q515.pkl"); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
BC = {}
def pts_of(r):
    k = (r.cid, r.n)
    if k not in BC:
        me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
        BC[k] = [b for b in (board(c)[0] for c in rooms.contest_id) if len(b) == r.n][0]
    return BC[k]
def ties(r):
    p = np.sort(pts_of(r)); return [int(np.searchsorted(p, x + .005) - np.searchsorted(p, x - .005)) for x in r.a[:3]]
df["t"] = df.apply(ties, axis=1)
for arm, g in df.groupby("arm"):
    T = np.array(g.t.tolist())
    print(f"{arm:8s} #1-#3 field ties: mean {T.mean():.2f} median {np.median(T):.0f} P(>=1) {(T >= 1).mean():.2f} P(>=5) {(T >= 5).mean():.2f} | #1 mean {T[:,0].mean():.2f} | split share 1/(1+t) mean {(1 / (1 + T)).mean():.3f} | by yr " + " ".join(f"{y} {np.array(h.t.tolist()).mean():.2f}" for y, h in g.groupby("yr")))

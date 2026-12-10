"""Q505 analysis: exposure cap x ranking on the top end. PA (q505.pkl) and Milly (q505m.pkl) 11 distinct: lift at top 1% / .5% / .1%, PA best gap to 10th, ROI."""
import numpy as np, pandas as pd
from q279 import board, d
dist = lambda a: np.r_[a[:3], a[12:]]; BC = {}
def pts_of(r, milly):
    k = (r.cid, r.n)
    if k not in BC:
        if milly: BC[k] = board(r.cid)[0]
        else:
            me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
            BC[k] = [b for b in (board(c)[0] for c in rooms.contest_id) if len(b) == r.n][0]
    return BC[k]
for name, f, milly in (("PA", "/home/user/q182/q505.pkl", False), ("Milly", "/home/user/q182/q505m.pkl", True)):
    df = pd.read_pickle(f); df = df[df.yr.isin(["2024", "2025"]) & (df.n >= 100000)]
    for arm, g in df.groupby("arm"):
        s = []
        for q in (.01, .005, .001):
            h = sum((dist(r.a) >= pts_of(r, milly)[int(q * r.n) - 1]).sum() for _, r in g.iterrows()); s.append(f"{h / (11 * len(g)) / q:.2f}x ({h})")
        y = {yy: sum((dist(r.a) >= pts_of(r, milly)[int(.001 * r.n) - 1]).sum() for _, r in gg.iterrows()) / (11 * len(gg)) / .001 for yy, gg in g.groupby("yr")}
        print(f"{name:5s} {arm:11s} lift 1% / .5% / .1%: {' / '.join(s)} | .1% by yr {y.get('2024', 0):.2f} {y.get('2025', 0):.2f} | gap10 {(g.a.apply(max) - g.tenth).mean():+.1f} roi {g.prize.sum() / 60 / len(g) - 1:+.0%}")

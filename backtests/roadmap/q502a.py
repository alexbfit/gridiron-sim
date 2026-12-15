"""Q502 classic: big-hit odds per dollar. Payout ladders of the Milly ($20) and the biggest $3 20-max PA per lab slate; our per-entry lift at the top 5/1/0.5/0.1% (k3 and p999, 5 seeds x 3 draws) in each room;
P(prize >= $1K / $10K / $100K) per $ = field rate x lift (lift taken at the deepest powered quantile)."""
import glob, pickle, numpy as np, pandas as pd
from q279 import board, d
lad = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); me = d[d.contest_id == cid]
    if not len(me) or str(lab["date"])[:4] not in ("2024", "2025"): continue
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    B = sorted([(c, board(c)) for c in rooms.contest_id], key=lambda b: -len(b[1][0]))
    for kind, c, (pts, pay), fee in [("milly", cid, board(cid), float(me.entry_fee.iloc[0]))] + ([("pa", B[0][0], B[0][1], 3.0)] if B and len(B[0][1][0]) >= 100000 else []):
        lad.append(dict(kind=kind, date=str(lab["date"])[:10], fee=fee, n=len(pts), first=pay[0], k1=(pay >= 1000).sum(), k10=(pay >= 10000).sum(), k100=(pay >= 100000).sum()))
L = pd.DataFrame(lad); L = L[~((L.kind == "milly") & (L.fee != 20))]
for k, g in L.groupby("kind"):
    fee = g.fee.iloc[0]; print(f"{k}: slates {len(g)}, entries {g.n.mean():.0f}, 1st ${g['first'].mean():,.0f}, places >= $1K {g.k1.mean():.1f}, >= $10K {g.k10.mean():.1f}, >= $100K {g.k100.mean():.1f}; field per $: P(>=1K) {g.k1.mean()/g.n.mean()/fee:.2e}, P(>=10K) {g.k10.mean()/g.n.mean()/fee:.2e}, P(>=100K) {g.k100.mean()/g.n.mean()/fee:.2e}")
dist = lambda a: np.r_[a[:3], a[12:]]
M = pd.read_pickle("/home/user/q182/q502.pkl"); M = M[M.yr.isin(["2024", "2025"]) & (M.n > 100000)]
P = pd.read_pickle("/home/user/q182/q508.pkl"); P = P[P.yr.isin(["2024", "2025"]) & (P.n >= 100000)]
import gzip, json
def qlift(df, which):
    out = {}
    for q in (.05, .01, .005, .001):
        hits, tot = 0, 0
        for _, r in df.iterrows():
            pts = board_cache(r)
            thr = pts[int(q * len(pts)) - 1]; e = r.a[:1] if which == "one" else dist(r.a)
            hits += (e >= thr).sum(); tot += len(e)
        out[q] = (hits / tot / q, hits)
    return out
BC = {}
def board_cache(r):
    key = (r.cid, r.n)
    if key not in BC:
        if r.n == len(board(r.cid)[0]): BC[key] = board(r.cid)[0]
        else:
            me = d[d.contest_id == r.cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
            BC[key] = [b for b in (board(c)[0] for c in rooms.contest_id) if len(b) == r.n][0]
    return BC[key]
for name, df, which in (("milly #1 only", M, "one"), ("milly 11 distinct", M, "all"), ("PA 11 distinct", P, "all")):
    for arm in ("k3", "p999"):
        o = qlift(df[df.arm == arm], which); print(f"{name:18s} {arm:5s} lift (hits) at top 5% / 1% / .5% / .1%: " + " / ".join(f"{v[0]:.2f}x ({v[1]})" for v in o.values()))

"""Q377 analysis of q310.pkl (seed 7): per kind x year, rank-order arms: ROI, ex-top-3-cashes, top-3 share, median slate, P(slate > 0), slate-bootstrap P(ROI > 0)."""
import pandas as pd, numpy as np
df = pd.read_pickle("/home/user/q182/q310.pkl"); r = df[df.arm.isin(["r_top20", "r_t3x4+8"])]; rng = np.random.default_rng(377)
for (k, arm), g in r.groupby(["kind", "arm"]):
    for y, h in g.groupby("yr"):
        roi = h.prize.sum() / h.cost.sum() - 1; top3 = np.sort(h.prize.values)[::-1][:3].sum(); S = h.groupby("date").agg(p=("prize", "sum"), c=("cost", "sum")); sl = S.p / S.c - 1
        bs = [(lambda b: b.p.sum() / b.c.sum() - 1)(S.iloc[rng.integers(len(S), size=len(S))]) for _ in range(2000)]
        print(f"{k:9} {arm:9} {y} rooms {len(h):3d} slates {len(S):2d} ROI {roi:+.0%} ex-top3 {(h.prize.sum()-top3)/h.cost.sum()-1:+.0%} top3 share {top3/max(h.prize.sum(),1):.0%} median slate {sl.median():+.0%} P(slate>0) {(sl>0).mean():.2f} boot P(ROI>0) {np.mean(np.array(bs)>0):.2f}")

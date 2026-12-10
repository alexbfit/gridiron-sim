import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
c = pd.read_pickle("/root/boomlab/c.pkl")
rng = np.random.default_rng(1)
c["d_up_any"] = c[["d_wk","d_prop"]].max(axis=1)
for f in ["d_wk","d_late","d_prop","d_it","d_gt","d_recy","d_up_any"]:
    for lab, sub in [("all", c), ("$4-7K", c[c.mid])]:
        sub = sub.copy()
        sub["hi"] = sub.groupby("week")[f].rank(pct=True) >= 0.8     # top 20% movers each week
        b = pd.qcut(sub.sim_l, 5, labels=False, duplicates="drop")
        sub["ex"] = sub.boom - sub.groupby(b).boom.transform("mean")
        g = sub.groupby(["week","hi"]).ex.agg(["sum","count"]).unstack()
        S1, N1, S0, N0 = g[("sum",True)].values, g[("count",True)].values, g[("sum",False)].values, g[("count",False)].values
        est = S1.sum()/N1.sum() - S0.sum()/N0.sum()
        bo = []
        for _ in range(4000):
            i = rng.integers(0, len(S1), len(S1)); bo.append(S1[i].sum()/N1[i].sum() - S0[i].sum()/N0[i].sum())
        lo95, hi95 = np.percentile(bo, [2.5, 97.5]); wpos = int(((S1/N1) > (S0/N0)).sum())
        hold = sub[sub.week>=10]; eh = hold[hold.hi].ex.mean() - hold[~hold.hi].ex.mean()
        print(f"{f:8s} {lab:6s} top20% boom {sub[sub.hi].boom.mean():.3f} vs {sub[~sub.hi].boom.mean():.3f} | proj-adj {est:+.3f} CI [{lo95:+.3f},{hi95:+.3f}] wks+ {wpos}/10 | wk10-13 {eh:+.3f}")

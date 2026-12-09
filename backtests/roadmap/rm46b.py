"""RM46b: re-aggregate rm46.pkl with $100+ contests split out, equal weight per contest, and a trimmed ROI (top 2 wins dropped)."""
import pandas as pd, numpy as np, os
d = pd.read_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rm46.pkl"))
d["size"] = np.where(d.fee >= 100, "high$ (5-17K)", pd.cut(d.N, [0, 10000, 60000, 250000, 1e7], labels=["<10K", "10-60K", "60-250K", "250K+"]).astype(str))
d["roi_c"] = d.win / d.cost - 1
def agg(g):
    t = g.sort_values("win")
    return pd.Series(dict(rows=len(g), weeks=g.W.nunique(), roi_pooled=g.win.sum() / g.cost.sum() - 1, roi_eq=g.roi_c.mean(),
                          roi_trim2=t.win.iloc[:-2].sum() / t.cost.iloc[:-2].sum() - 1, med=g.roi_c.median(), cash=g.cash.mean(),
                          top1=g.top1.mean(), best_pct=g.best_pct.median(), rake=g.rake.mean()))
pd.set_option("display.width", 220)
print(d.groupby(["plan", "size"]).apply(agg).round(3).to_string())
print("\nweek-level E20 equal-weight ROI by size (tune 3-6 / hold 8,10-12)")
e = d[d.plan == "E20"]; e["half"] = np.where(e.W <= 6, "tune", np.where(e.W.isin([8, 10, 11, 12]), "hold", "other"))
print(e.groupby(["half", "size"]).apply(agg)[["rows", "roi_eq", "roi_trim2", "cash", "top1"]].round(3).to_string())

"""Q193: contest selection on real 2024-25 boards. Reuses q183.pkl 'live' rows (k3 + 35% genlab pools, seeds 7/11/13, 31 Sunday mains,
388 real classic GPPs). Per contest type / field size / entry fee: ROI (pooled and trimmed of the top 2 wins), cash, top-1%, 2024 vs 2025.
Pairs with RM46 (2026 weeks 3-13)."""
import os, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = pd.DataFrame(pickle.load(open(f"{B}/roadmap/q183.pkl", "rb"))); d = d[d.arm == "live"]
d["type"] = d.name.str.extract(r"(Millionaire|Play-Action|mini-MAX)")[0].fillna("other"); d.loc[d.fee >= 100, "type"] = "high$ Milly"
d["size"] = pd.cut(d.N, [0, 10000, 60000, 250000, 1e7], labels=["<10K", "10-60K", "60-250K", "250K+"])
def agg(g):
    t = g.sort_values("win")
    return pd.Series(dict(rows=len(g), roi=g.win.sum() / g.cost.sum() - 1, roi_trim2=t.win.iloc[:-2].sum() / max(t.cost.iloc[:-2].sum(), 1e-9) - 1,
                          cash=g.cash.mean(), top1=g.top1.mean()))
pd.set_option("display.width", 200)
for n in (20, 150):
    e = d[d.n == n]
    print(f"\n== n {n}: by type x year"); print(e.groupby(["type", "yr"]).apply(agg).round(3).to_string())
    print(f"== n {n}: by size x year (low-dollar only)"); print(e[e.type != "high$ Milly"].groupby(["size", "yr"], observed=True).apply(agg).round(3).to_string())

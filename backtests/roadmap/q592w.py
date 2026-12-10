"""Q592w: which means fill the lab 'props' key per position (has_props share), and within-slate Spearman(props mean, actual) and (SS mean, actual) by position and year."""
import pickle, glob, numpy as np, pandas as pd
from scipy.stats import spearmanr
rows = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); yr = str(lab["date"])[:4]
    for k, p in lab["P"].items():
        a = p.get("act_fix") if p.get("act_fix") is not None else p["act"]
        rows.append(dict(yr=yr, cid=lab["cid"], pos=p["pos"], hp=bool(p.get("has_props")), pm=float(np.mean(lab["X"][k]["props"])), ss=float(np.mean(lab["X"][k]["ss"])), act=a or 0., own=p.get("own") or 0))
d = pd.DataFrame(rows); d = d[d.pm >= 3]
print("has_props share (pm>=3):"); print(d.groupby(["yr", "pos"]).hp.mean().unstack().round(2))
print("has_props share, own-weighted:"); print(d.groupby(["yr", "pos"]).apply(lambda g: (g.hp * g.own).sum() / max(g.own.sum(), 1e-9)).unstack().round(2))
def rho(g, c): return spearmanr(g[c], g.act).correlation if len(g) > 4 else np.nan
for sub, nm in ((d, "all"), (d[d.hp], "has_props only"), (d[~d.hp], "fallback only")):
    r = sub.groupby(["yr", "pos", "cid"]).apply(lambda g: pd.Series(dict(props=rho(g, "pm"), ss=rho(g, "ss"), n=len(g)))).groupby(["yr", "pos"]).mean().round(3)
    print("\nwithin-slate Spearman,", nm); print(r.unstack("yr"))
d.to_pickle("/home/user/q182/q592w.pkl")

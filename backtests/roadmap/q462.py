"""Q462: is Sun-Mon's edge a softer field? Shark share (q386_rooms: entries from users in the top decile of SaberSim sim_roi in the other season), regular share, max-entry share, field size per $3 20-max room,
by room type (main / Sun-Mon / Early), vs our per-slate mean field pct (q449.pkl props t3x4+8, 3 draws x 3 seeds; early from q462_early.pkl if present). Pooled slate-level regression of pct on shark share with a room-type dummy."""
import os, glob, pickle, numpy as np, pandas as pd
from q279 import d
rm = pd.read_pickle("/home/user/q182/q386_rooms.pkl"); rm["cid"] = rm.cid.astype("int64").astype(str)
S = {}
for f in glob.glob("/home/user/t375b/labs/lab_*.pkl"):
    l = pickle.load(open(f, "rb")); me = d[d.contest_id == str(l["cid"])]
    if len(me): S[me.slate_id.iloc[0]] = ("main", str(l["date"]))
for f in glob.glob("/home/user/labx/lab_*.pkl"):
    l = pickle.load(open(f, "rb"))
    if l.get("q400"): S[l["slate_id"]] = ("sunmon" if "Sun-Mon" in l["kind"] else "early", str(l["date"]))
r = d[d.slate_id.isin(S) & (d.max_per_user == 20) & (d.entry_fee == 3)].merge(rm.drop(columns="yr"), left_on="contest_id", right_on="cid", how="inner")
r["kind"] = r.slate_id.map(lambda s: S[s][0]); r["date"] = r.slate_id.map(lambda s: S[s][1]); r = r[r.date.str[:4].isin(["2024", "2025"])]
print(r.groupby("kind")[["NF", "shark", "shark20", "regular", "maxent"]].agg(["mean"]).round(3).to_string(), "\nrooms:", r.groupby("kind").size().to_dict())
q = pd.concat([pd.read_pickle(p) for p in ("/home/user/q182/q449.pkl", "/home/user/q182/q462_early.pkl") if os.path.exists(p)])
q = q[(q.plan == "t3x4+8") & (q.means == "props") & q.yr.isin(["2024", "2025"])]
P_ = q.groupby(["kind", "date"]).mp.mean().rename("pct").reset_index(); F = r.groupby(["kind", "date"])[["shark", "regular", "maxent", "NF"]].mean().reset_index(); X = P_.merge(F, on=["kind", "date"])
print(X.groupby("kind")[["pct", "shark"]].mean().round(3).to_string())
import numpy.linalg as la
for spec in (["shark"], ["shark", "sm"], ["sm"]):
    X["sm"] = (X.kind == "sunmon").astype(float); A = np.column_stack([np.ones(len(X))] + [X[c].values for c in spec]); b, *_ = la.lstsq(A, X.pct.values, rcond=None)
    res = X.pct.values - A @ b; se = np.sqrt(np.diag(res.var() * la.inv(A.T @ A))); print(spec, "coef", np.round(b[1:], 3), "se", np.round(se[1:], 3), "R2", round(1 - res.var() / X.pct.var(), 3))
print("within-type corr(pct, shark):", X.groupby("kind").apply(lambda g: round(g[["pct", "shark"]].corr().iloc[0, 1], 2)).to_dict())

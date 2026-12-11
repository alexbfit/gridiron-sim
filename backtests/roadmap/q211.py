"""Q211 (roadmap): why does our 150's QB mix track ownership more than projection? genlab (T3-55) has no ownership input:
score = (.6 proj + .4 p85)(1 + .15 z sd/proj) under the cap, with proj = mean of the lab draws. Per slate, per QB: 150 share (k3 + 35%,
seeds 7/11/13), draw mean, p85, sd, salary, value (mean per $1K), stack mass (sum of top-2 teammate WR/TE means), real pre-lock own.
Spearman per slate and a pooled regression on within-slate rank z-scores."""
import os, sys, glob, pickle, collections, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
from scipy.stats import spearmanr
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); Xa = {k: np.asarray(lab["X"][k]["avg"], np.float32) for k in keys if "avg" in lab["X"][k]}
    e = collections.Counter(); e4 = collections.Counter(); ns = 0
    for g in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 150); ns += 1
        for j in kept: e[next(i for i in L[j] if P[i]["pos"] == "QB")] += 1 / 150
        for c in L: e4[next(i for i in c if P[i]["pos"] == "QB")] += 1 / 400
    if not ns: continue
    for k in keys:
        if P[k]["pos"] != "QB" or k not in Xa or not P[k]["salary"]: continue
        m = float(Xa[k].mean())
        if m < 8: continue
        mates = sorted([float(Xa[j].mean()) for j in keys if j in Xa and P[j]["team"] == P[k]["team"] and P[j]["pos"] in ("WR", "TE")], reverse=True)[:2]
        R.append(dict(date=lab["date"], yr=lab["date"][:4], name=P[k]["name"], share=e[k] / ns, share400=e4[k] / ns, mean=m, p85=float(np.percentile(Xa[k], 85)), sd=float(Xa[k].std()),
                      sal=P[k]["salary"], value=m / P[k]["salary"] * 1000, stack=sum(mates), own=P[k]["own"] if P[k]["own"] == P[k]["own"] else np.nan, act=P[k].get("act_fix", P[k]["act"])))
d = pd.DataFrame(R); d.to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q211.pkl"))
cols = ["mean", "p85", "sd", "sal", "value", "stack", "own"]
print("median per-slate Spearman with the 150 share:", {c: round(float(np.nanmedian([spearmanr(g.share, g[c], nan_policy="omit")[0] for _, g in d.groupby("date")])), 2) for c in cols})
print("median per-slate Spearman of own with:", {c: round(float(np.nanmedian([spearmanr(g.own, g[c], nan_policy="omit")[0] for _, g in d.groupby("date")])), 2) for c in cols if c != "own"})
z = d.copy()
for c in cols + ["share"]: z[c] = z.groupby("date")[c].rank(pct=True)
z = z.dropna()
import numpy.linalg as la
for feats in (["mean", "value"], ["mean", "value", "stack"], ["p85", "value", "stack", "sd"], ["mean", "value", "stack", "own"]):
    A = np.column_stack([np.ones(len(z))] + [z[c] for c in feats]); b, *_ = la.lstsq(A, z.share, rcond=None); r2 = 1 - ((z.share - A @ b) ** 2).sum() / ((z.share - z.share.mean()) ** 2).sum()
    print(f"rank regression share ~ {feats}: coefs {np.round(b[1:], 2).tolist()}  R2 {r2:.2f}")
print("\nby-year Spearman share vs mean / value / own:", {y: [round(float(np.nanmedian([spearmanr(g.share, g[c], nan_policy='omit')[0] for _, g in gy.groupby('date')])), 2) for c in ('mean', 'value', 'own')] for y, gy in d.groupby('yr')})
# outcome: is the share-weighted QB pick better or worse than projection-weighted, in real points?
w = d.groupby("date").apply(lambda g: pd.Series(dict(ours=np.average(g.act, weights=g.share + 1e-9), proj_top3=g.nlargest(3, "mean").act.mean(), own_w=np.average(g.act, weights=g.own.fillna(0) + 1e-9), best=g.act.max())))
print("\nreal QB points: our 150 share-weighted vs top-3 by projection vs own-weighted (mean over slates):", w.mean().round(2).to_dict())

"""Round 91 (queue Q67 / Q78): week 13, rank the same live candidates (seeds 7/11/13) on each of the 10 timestamped sim runs and
on the stored matrix the replay uses. k3 = mean + 3 sd of lineup score; top 20 / top 50 by k3 with a 35% player exposure cap
(builder-like) and the mean actual points. The played 9:30 AM build (created 14:47Z) ranked on the 12:01Z run."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); R = np.load(os.path.join(paths.REPO, "backtests/packed/weekly/runs_13.npz")); ids = [str(x) for x in R["ids"]]; row = {i: k for k, i in enumerate(ids)}
stamps = sorted(k[2:] for k in R.files if k.startswith("X_"))
b7 = pickle.load(open(f"{C}/pool_13_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
cands = []
for s in (7, 11, 13):
    f = f"{C}/pool_13_{s}.pkl"
    if os.path.exists(f): cands += [tuple(sorted(str(i) for i in c)) for c in pickle.load(open(f, "rb"))["cands"]]
cands = sorted(set(c for c in cands if len(c) == 9)); act = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
print("candidates", len(cands), "best actual", act.max().round(1), "mean", act.mean().round(1))
mats = {"stored": {str(i): np.asarray(M[i], np.float32) for i in M}}
for s in stamps:
    X = R["X_" + s].astype(np.float32); mats[s] = {i: X[row[i]] for i in ids if not np.isnan(X[row[i]]).any()}
def sel(score, n, cap=.35):
    o = np.argsort(-score); cnt = collections.Counter(); out = []
    for j in o:
        if np.isnan(score[j]): continue
        if any(cnt[i] >= cap * n for i in cands[j]): continue
        out.append(j); cnt.update(cands[j])
        if len(out) == n: break
    return np.array(out)
ref = mats["stored"]; common = [i for i in ref if i in mats[stamps[-1]]]
print("stored vs last run, mean |diff| per player-draw:", float(np.mean([np.abs(ref[i] - mats[stamps[-1]][i]).mean() for i in common[:50]])).__round__(3))
for k, m in mats.items():
    sc = np.full(len(cands), np.nan)
    for j, c in enumerate(cands):
        if all(i in m for i in c): t = sum(m[i] for i in c); sc[j] = t.mean() + 3 * t.std()
    s20, s50 = sel(sc, 20), sel(sc, 50); top = np.argsort(-np.nan_to_num(sc, nan=-1e9))[:20]
    print(f"{k:16} valid {int((~np.isnan(sc)).sum())} | top20 cap {act[s20].mean():.1f} | top50 cap {act[s50].mean():.1f} | top20 straight {act[top].mean():.1f} | best of 50 {act[s50].max():.1f}", flush=True)

"""Round 92 (Q78 steps 1-2): week 13 played 50 (slate_lineups, built 14:47Z on the 12:01Z sim run) vs the replay candidates.
Overlap with the cached candidates; exposure of the played top 20; played vs replay lineups scored on the same 12:01Z run (k3, p90)."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "played13.py")).read())
C = paths.cache("weekly"); R = np.load(os.path.join(paths.REPO, "backtests/packed/weekly/runs_13.npz")); ids = [str(x) for x in R["ids"]]; row = {i: k for k, i in enumerate(ids)}
b7 = pickle.load(open(f"{C}/pool_13_7.pkl", "rb")); Pl = b7["players"]; Pl = {str(k): v for k, v in Pl.items()}
X = R["X_20261206T1201Z"].astype(np.float32)
cands = set()
for s in (7, 11, 13):
    f = f"{C}/pool_13_{s}.pkl"
    if os.path.exists(f): cands |= {tuple(sorted(str(i) for i in c)) for c in pickle.load(open(f, "rb"))["cands"]}
played = [tuple(sorted(c)) for c in P]; act = lambda c: sum(Pl[i]["act"] or 0 for i in c) if all(i in Pl for i in c) else np.nan
print("played in cached candidates:", sum(c in cands for c in played), "of 50; top 20:", sum(c in cands for c in played[:20]))
cnt = collections.Counter(i for c in played[:20] for i in c); print("top-20 exposures:", [(Pl.get(i, {}).get("name", i), n) for i, n in cnt.most_common(6)])
def st(c):
    if not all(i in row and not np.isnan(X[row[i]]).any() for i in c): return None
    t = sum(X[row[i]] for i in c); return t.mean() + 3 * t.std(), np.percentile(t, 90), t.mean()
ps = [st(c) for c in played]; cs = [(c, st(c)) for c in cands]; cs = [(c, s) for c, s in cs if s]
print("played act top20 %.1f all50 %.1f" % (np.nanmean([act(c) for c in played[:20]]), np.nanmean([act(c) for c in played])))
print("played on 12:01Z run: k3 median %.1f p90 median %.1f (valid %d)" % (np.median([s[0] for s in ps if s]), np.median([s[1] for s in ps if s]), sum(1 for s in ps if s)))
k = np.array([s[0] for _, s in cs]); p9 = np.array([s[1] for _, s in cs]); a = np.array([act(c) for c, _ in cs])
o = np.argsort(-p9)[:20]; ok = np.argsort(-k)[:20]
print("replay cands on 12:01Z: k3 median top20-by-k3 %.1f; p90 top20 median %.1f | act of top20 by p90 straight %.1f, by k3 straight %.1f" % (np.median(k[ok]), np.median(p9[o]), a[o].mean(), a[ok].mean()))
cnt2 = collections.Counter(i for j in o for i in cs[j][0]); print("replay top-20 by p90 exposures:", [(Pl.get(i, {}).get("name", i), n) for i, n in cnt2.most_common(6)])
print("cached setup flags:", b7.get("flags"), "| setup:", str(b7.get("setup"))[:300])

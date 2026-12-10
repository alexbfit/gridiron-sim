"""Q589: weekly projection-error board by position (info only). Input: the last pre-lock row per player x method from
slate_projections (+ _history) for DK main slates (lock = Sunday 1 PM ET), joined to player_game_stats dk_points (missing = 0, i.e. a
pre-lock surprise inactive), means >= 3, no DST (no stats rows), exported to hist_prelock.csv (argv 1). The live blend comes from the
weekly cache (t3lib.week: the matrix means the builder ranked on). Per week x position x method: n, Spearman, MAE, bias (proj - act),
top-5 boom hit (share of the 5 highest-projected at the position who finish top 5 at it). Also a trailing 4-week view (R4)."""
import os, sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import week  # noqa
D = pd.read_csv(sys.argv[1], dtype={"spid": str}); out = sys.argv[2]
B = []
for W in sorted(D.week.unique()):
    try: b, P, M = week(int(W))
    except Exception as e: print("no blend", W, e); continue
    a = D[D.week == W].drop_duplicates("spid").set_index("spid")
    for i, x in M.items():
        if str(i) in a.index and np.mean(x) >= 3: r = a.loc[str(i)]; B.append(dict(week=W, spid=str(i), pos=r.pos, salary=r.salary, method="blend", mean=float(np.mean(x)), act=r.act, matched=r.matched))
D = pd.concat([D, pd.DataFrame(B)], ignore_index=True)
# same population for every method: the players the builder ranked (blend >= 3); props covers a subset of those, so it also gets a
# "props-set" view where every method is scored on the propped players only
keep = set(zip(D[D.method == "blend"].week, D[D.method == "blend"].spid)); D = D[[k in keep for k in zip(D.week, D.spid)]]
pk = set(zip(D[D.method == "props"].week, D[D.method == "props"].spid))
D = pd.concat([D.assign(pop="builder"), D[[k in pk for k in zip(D.week, D.spid)]].assign(pop="propped")], ignore_index=True)
def met(g):
    g = g.dropna(subset=["mean"]); n = len(g)
    if n < 5: return None
    t5 = g.nlargest(5, "mean").index; a5 = g.nlargest(5, "act").index
    return dict(n=n, spearman=round(spearmanr(g["mean"], g.act)[0], 3), mae=round((g["mean"] - g.act).abs().mean(), 2), bias=round((g["mean"] - g.act).mean(), 2), top5_hit=round(len(set(t5) & set(a5)) / 5, 2), dnp=round(1 - g.matched.mean(), 3))
rows = []
for W in sorted(D.week.unique()):
    for (pop, pos, m), g in D[D.week == W].groupby(["pop", "pos", "method"]):
        r = met(g)
        if r: rows.append(dict(view="week", week=W, pop=pop, pos=pos, method=m, **r))
    R4 = D[(D.week > W - 4) & (D.week <= W)]
    for (pop, pos, m), g in R4.groupby(["pop", "pos", "method"]):
        ws = [met(h) for _, h in g.groupby("week")]; ws = [w for w in ws if w]
        if ws: rows.append(dict(view="r4", week=W, pop=pop, pos=pos, method=m, n=sum(w["n"] for w in ws), **{k: round(float(np.mean([w[k] for w in ws])), 3) for k in ("spearman", "mae", "bias", "top5_hit", "dnp")}))
O = pd.DataFrame(rows); O.to_csv(out, index=False)
s = O[O.view == "week"].groupby(["pop", "pos", "method"])[["spearman", "mae", "bias", "top5_hit"]].mean().round(3); print(s.to_string())

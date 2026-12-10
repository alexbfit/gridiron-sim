"""PM4: teammate out. A team's top-2 receivers by trailing-3-game target share; if one has no stats row this week (didn't play),
do the 7 AM props under-project the remaining propped WR/TE? Residual dk - live by flag, 2024 vs 2025 (+2026)."""
import numpy as np, pandas as pd
M = pd.read_pickle("/home/user/stk/pm1.pkl"); ST = pd.read_pickle("/home/user/stk/st.pkl")
R = ST[ST.position.isin(["WR", "TE"])][["season", "week", "team", "key", "targets"]].copy()
out = set()
for (s, t), g in R.groupby(["season", "team"]):
    wks = sorted(g.week.unique()); played = g.groupby("week").key.apply(set).to_dict(); tg = g.pivot_table(index="week", columns="key", values="targets", aggfunc="sum").fillna(0)
    for w in wks:
        prev = [x for x in wks if x < w][-3:]
        if len(prev) < 2: continue
        sh = tg.loc[prev].sum().nlargest(2)
        for k, v in sh.items():
            if k not in played.get(w, set()) and v >= 12: out.add((s, w, t))
M["mate_out"] = [(s, w, t) in out for s, w, t in zip(M.season, M.week, M.team)]
R2 = M[M.position.isin(["WR", "TE"]) & M.live.notna()].copy(); R2["res"] = R2.dk - R2.live
print(R2.groupby(["season", "mate_out"]).res.agg(["mean", "count", "sem"]).round(2).to_string())
top = R2[R2.live >= R2.groupby(["season", "week", "team"]).live.transform("max")]
print("team's top remaining receiver:"); print(top.groupby(["season", "mate_out"]).res.agg(["mean", "count", "sem"]).round(2).to_string())
# stack-ranking test: bump remaining propped WR/TE by b when a top-2 target teammate is out (b fit on 2024 = mean residual gap)
import subprocess
from scipy.stats import spearmanr
b = float(R2[(R2.season == 2024) & R2.mate_out].res.mean() - R2[(R2.season == 2024) & ~R2.mate_out].res.mean()); print("b(2024) =", round(b, 2))
S = M[(M.weekday == "Sunday") & M.gametime.isin(["13:00", "16:05", "16:25"]) & M.live.notna()].copy(); S["slate"] = S.season.astype(str) + "-" + S.week.astype(str)
S["bump"] = S.live + np.where(S.position.isin(["WR", "TE"]) & S.mate_out, b, 0)
best2 = ST[ST.position.isin(["WR", "TE"])].assign(slate=lambda d: d.season.astype(str) + "-" + d.week.astype(str)).groupby(["slate", "team"]).dk.apply(lambda s: s.nlargest(2).sum())
rows = []
for a in ("live", "bump"):
    for s, g in S.groupby("slate"):
        st = []
        for t, h in g.groupby("team"):
            q = h[h.position == "QB"]; rc = h[h.position.isin(["WR", "TE"])].nlargest(2, a)
            if len(q) and len(rc) == 2: st.append((q[a].max() + rc[a].sum(), q.dk.max() + best2.get((s, t), 0)))
        if len(st) >= 8:
            st = np.array(st); o = np.argsort(-st[:, 0]); rk = int(np.where(st[o, 1] == st[:, 1].max())[0][0]) + 1
            rows.append(dict(arm=a, slate=s, season=int(s[:4]), rank=rk, top3=rk <= 3, ssp=spearmanr(st[:, 0], st[:, 1])[0]))
X = pd.DataFrame(rows); print(X.groupby(["arm", "season"])[["ssp", "rank", "top3"]].mean().round(3).to_string())
for s in (2025, 2026):
    p = X[X.season == s].pivot(index="slate", columns="arm", values="ssp"); d = p.bump - p.live; print(s, f"bump-live stack sp {d.mean():+.4f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f})")

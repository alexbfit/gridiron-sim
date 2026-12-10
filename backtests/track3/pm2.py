"""PM2: arms for propped QB/WR/TE means, judged on (a) within-slate Spearman vs DK actual by position and (b) ranking the real best QB
stack (QB + 2 best WR/TE actuals) when stacks are ranked by QB + 2 top-mean WR/TE. Slates = Sunday 1 PM / 4 PM games. Fit 2024, hold 2025
(+2026 wk 1-3, small). Arms: live formula; ridge residual per position on line features (fit 2024); 'close' = scale each team's receiver
yard lines so they sum to the QB's pass-yds line (volume closure); TD-curve (tdp^2 term)."""
import numpy as np, pandas as pd
from scipy.stats import spearmanr
M = pd.read_pickle("/home/user/stk/pm1.pkl"); ST = pd.read_pickle("/home/user/stk/st.pkl")
M = M[(M.weekday == "Sunday") & M.gametime.isin(["13:00", "16:05", "16:25"]) & M.live.notna()].copy()
M["slate"] = M.season.astype(str) + "-" + M.week.astype(str)
# volume closure: team receiver yard lines vs QB pass-yds line
rec = M[M.position.isin(["WR", "TE", "RB"])].groupby(["slate", "team"]).reception_yds.sum(min_count=1); qb = M[M.position == "QB"].groupby(["slate", "team"]).pass_yds.max()
M["close"] = [ (qb.get((s, t), np.nan) / rec.get((s, t), np.nan)) for s, t in zip(M.slate, M.team)]
M["imp"] = M.imp.astype(float); M["tot"] = M.tot.astype(float)
F = {"QB": ["live", "pass_yds", "pass_tds", "rush_yds", "tdp", "imp", "tot", "pass_interceptions"],
     "WR": ["live", "reception_yds", "receptions", "tdp", "imp", "tot", "close"], "TE": ["live", "reception_yds", "receptions", "tdp", "imp", "tot", "close"]}
M["ridge"] = M.live
for pos, fs in F.items():
    g = M[M.position == pos]; X = g[fs].astype(float); mu = X[g.season == 2024].mean(); X = X.fillna(mu); sd = X[g.season == 2024].std() + 1e-9; Z = (X - mu) / sd
    tr = g.season == 2024; y = g.dk - g.live; A = np.c_[np.ones(len(Z)), Z.values]; lam = 20.0
    w = np.linalg.solve(A[tr.values].T @ A[tr.values] + lam * np.eye(A.shape[1]), A[tr.values].T @ y[tr].values); M.loc[g.index, "ridge"] = g.live + A @ w
    print(pos, dict(zip(["b"] + fs, np.round(w, 2))))
cl = M.close.clip(.7, 1.5).fillna(1.0); M["closeA"] = np.where(M.position.isin(["WR", "TE"]), M.live + .1 * M.reception_yds.fillna(0) * (cl - 1), M.live)
M["closeH"] = np.where(M.position.isin(["WR", "TE"]), M.live + .05 * M.reception_yds.fillna(0) * (cl - 1), M.live)
ARMS = ["live", "ridge", "closeA", "closeH"]
best2 = ST[ST.position.isin(["WR", "TE"])].assign(slate=lambda d: d.season.astype(str) + "-" + d.week.astype(str)).groupby(["slate", "team"]).dk.apply(lambda s: s.nlargest(2).sum())
out = []
for a in ARMS:
    for s, g in M.groupby("slate"):
        r = dict(arm=a, slate=s, season=int(s[:4]))
        for pos in ("QB", "WR", "TE"):
            h = g[g.position == pos]
            if len(h) > 8: r[f"sp_{pos}"] = spearmanr(h[a], h.dk)[0]
        st = []
        for t, h in g.groupby("team"):
            q = h[h.position == "QB"]; rc = h[h.position.isin(["WR", "TE"])].nlargest(2, a)
            if len(q) and len(rc) == 2: st.append((q[a].max() + rc[a].sum(), q.dk.max() + best2.get((s, t), 0)))
        if len(st) >= 8:
            st = np.array(st); o = np.argsort(-st[:, 0]); rk = int(np.where(st[o, 1] == st[:, 1].max())[0][0]) + 1
            r.update(rank=rk, top1=rk == 1, top3=rk <= 3, n=len(st), ssp=spearmanr(st[:, 0], st[:, 1])[0])
        out.append(r)
R = pd.DataFrame(out); R.to_pickle("/home/user/stk/pm2.pkl")
print(R.groupby(["arm", "season"])[["sp_QB", "sp_WR", "sp_TE", "ssp", "rank", "top1", "top3", "n"]].mean().round(3).to_string())
for a in ARMS[1:]:
    for s in (2025, 2026):
        x = R[(R.season == s)].pivot(index="slate", columns="arm", values="ssp").dropna(); d = x[a] - x["live"]
        print(a, s, f"stack sp {d.mean():+.3f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, n {len(d)})")

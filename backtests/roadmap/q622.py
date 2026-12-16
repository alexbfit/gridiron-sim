"""Q622: does bad weather lower ownership more than points? SS players files (Main slates 2024-26, real Milly own), nflverse game wind/temp
(observed at kickoff; no pre-lock forecasts archived before 2026). Own model fit on 2024 non-weather players: log(own+.5) ~ pos x (log sal, proj, proj/sal, pos-rank).
Per bucket (wind 15+, wind 10-14, temp <= 32, dome, rest): own residual (log), SS-projected-own residual, points log ratio log((act+2)/(proj+2)), boom rate (act >= 3x sal/1000)."""
import glob, os, pickle, numpy as np, pandas as pd
PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"; W = pickle.load(open("/home/user/q623/sched_wx.pkl", "rb")); W = pd.DataFrame(W)
W = W[W.game_type == "REG"]; fix = {"LA": "LAR"}
rows = []
for f in sorted(glob.glob(f"{PL}/*Main*.csv.gz")):
    date = os.path.basename(f)[:10]; S = pd.read_csv(f)
    if S.actual_own_milly.notna().sum() < 50: continue
    S = S[S.pos.isin(["QB", "RB", "WR", "TE"]) & (S.salary > 0) & (S.proj > 2)].copy(); S["date"] = date; rows.append(S)
D = pd.concat(rows, ignore_index=True); D["season"] = [int(x[:4]) if int(x[5:7]) >= 8 else int(x[:4]) - 1 for x in D.date]
g = W.assign(gameday=W.gameday.astype(str)); key = {}
for r in g.itertuples():
    for t in (r.home_team, r.away_team): key[(str(r.gameday), fix.get(t, t))] = (r.roof, r.temp, r.wind)
def tm(t): return {"LAR": "LA", "JAX": "JAX"}.get(t, t)
wx = [key.get((d, t)) or key.get((d, tm(t))) for d, t in zip(D.date, D.team)]
D["roof"] = [w[0] if w else None for w in wx]; D["temp"] = [w[1] if w else np.nan for w in wx]; D["wind"] = [w[2] if w else np.nan for w in wx]
D = D[D.roof.notna()].copy()
D["b"] = np.select([D.roof.isin(["dome", "closed"]), D.wind >= 15, D.wind >= 10, D.temp <= 32], ["dome", "wind15", "wind10", "cold"], "normal")
D["prk"] = D.groupby(["date", "pos"]).proj.rank(ascending=False); D["ls"] = np.log(D.salary); D["val"] = D.proj / D.salary * 1000
D["y"] = np.log(D.actual_own_milly.clip(lower=0) + .5); D["yp"] = np.log(D.proj_own_mme.clip(lower=0) + .5); D["pr"] = np.log((D.actual.fillna(0) + 2) / (D.proj + 2))
D["boom"] = D.actual.fillna(0) >= 3 * D.salary / 1000
def X(df):
    cols = []
    for p in ("QB", "RB", "WR", "TE"):
        m = (df.pos == p).astype(float).values
        cols += [m, m * df.ls.values, m * df.proj.values, m * df.val.values, m * np.log(df.prk.values)]
    return np.stack(cols, 1)
fit = D[(D.season == 2024) & (D.b.isin(["normal", "dome"]))]
for yv in ("y", "yp"):
    beta = np.linalg.lstsq(X(fit), fit[yv].values, rcond=None)[0]; D["r_" + yv] = D[yv] - X(D) @ beta
D["hold"] = np.where(D.season == 2024, "fit24", "hold25-26")
T = D.groupby(["hold", "b"]).agg(n=("y", "size"), own_res=("r_y", "mean"), ssown_res=("r_yp", "mean"), pts_lr=("pr", "mean"), boom=("boom", "mean")).round(3)
print(T.to_string())
print("\nby position, hold-out, wind15 vs normal:")
H = D[D.season >= 2025]
print(H[H.b.isin(["wind15", "normal", "cold"])].groupby(["pos", "b"]).agg(n=("y", "size"), own_res=("r_y", "mean"), pts_lr=("pr", "mean"), boom=("boom", "mean")).round(3).to_string())
D.to_pickle("/home/user/q622/q622.pkl")

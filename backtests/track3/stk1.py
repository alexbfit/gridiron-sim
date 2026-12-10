"""STK1 (Alex 12/10 "pick the right QB combo"): per slate, each team's stack = QB + his 2 highest-mean WR/TE. Real value = QB actual +
the 2 best WR/TE actuals on that team (the stack you'd have wanted). Features per stack from our matrix (mean, p95, p99, sd of
QB+2 sum, QB mean), ownership (QB own, stack own sum), salary, team implied total / game total / spread (nflverse lines). 2024 (t375 labs,
props-means matrices) = fit, 2025 + 2026 (f100 PR-41 matrices, s7) = hold-out. Metrics: our #1 stack = week's best (top1), best in our
top 3 (top3), rank of the best stack, regret (best real - real of our #1)."""
import os, sys, glob, pickle, numpy as np, pandas as pd
G = pd.read_csv("/home/user/q616/games.csv"); G = G[G.season >= 2024]
AL = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
def lines(season, home, away, date):
    g = G[(G.season == season) & (G.gameday == date) & (((G.home_team == home) & (G.away_team == away)) | ((G.home_team == away) & (G.away_team == home)))]
    return g.iloc[0] if len(g) else None
def slate_rows(P, X, date, tag):
    season = int(date[:4]) if date[5:7] > "02" else int(date[:4]) - 1; rows = []
    teams = {P[i]["team"] for i in P if P[i]["pos"] == "QB"}
    for t in teams:
        qbs = [i for i in P if P[i]["team"] == t and P[i]["pos"] == "QB" and i in X]
        if not qbs: continue
        q = max(qbs, key=lambda i: float(np.mean(X[i])))
        rc = sorted([i for i in P if P[i]["team"] == t and P[i]["pos"] in ("WR", "TE") and i in X], key=lambda i: -float(np.mean(X[i])))
        if len(rc) < 2 or float(np.mean(X[q])) < 8: continue
        S = X[q] + X[rc[0]] + X[rc[1]]; acts = sorted([P[i]["act"] or 0 for i in P if P[i]["team"] == t and P[i]["pos"] in ("WR", "TE")], reverse=True)
        o = P[q]["opp"]; ta, oa = AL.get(t, t), AL.get(o, o); g = lines(season, ta, oa, date) if True else None
        if g is None: g = lines(season, oa, ta, date)
        if g is None:
            gg = G[(G.season == season) & (((G.home_team == ta) & (G.away_team == oa)) | ((G.home_team == oa) & (G.away_team == ta)))]
            gg = gg.iloc[(pd.to_datetime(gg.gameday) - pd.Timestamp(date)).abs().argsort()[:1]] if len(gg) else gg; g = gg.iloc[0] if len(gg) else None
        if g is None: tot = sp = imp = np.nan
        else:
            tot = float(g.total_line); sp = float(g.spread_line) * (1 if g.home_team == ta else -1); imp = tot / 2 + sp / 2   # spread_line > 0 = home favoured
        own = lambda i: float(P[i].get("own") or 0) if P[i].get("own") == P[i].get("own") else 0.0
        rows.append(dict(tag=tag, date=date, team=t, qb=P[q]["name"], mean=float(S.mean()), p95=float(np.percentile(S, 95)), p99=float(np.percentile(S, 99)),
                         sd=float(S.std()), qbm=float(np.mean(X[q])), qown=own(q), sown=own(q) + own(rc[0]) + own(rc[1]), sal=float(P[q]["salary"] + P[rc[0]]["salary"] + P[rc[1]]["salary"]),
                         imp=imp, tot=tot, spr=sp, real=(P[q]["act"] or 0) + sum(acts[:2])))
    return rows
R = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    l = pickle.load(open(f, "rb")); d = str(l["date"])[:10]; R += slate_rows(l["P"], {i: np.asarray(l["X"][i]["props"], float) for i in l["X"]}, d, d[:4])
for W in range(3, 14):
    l = pickle.load(open(f"/home/user/lab26_s7/lab_{W}.pkl", "rb")); d = str((pd.Timestamp("2026-09-13") + pd.Timedelta(days=7 * (W - 1))).date())
    R += slate_rows(l["P"], {i: np.asarray(l["X"][i]["f100"], float) for i in l["X"]}, d, "2026")
D = pd.DataFrame(R); D.to_pickle("/home/user/stk/stk1.pkl"); print(D.groupby("tag").agg(slates=("date", "nunique"), stacks=("team", "size"), miss_lines=("imp", lambda x: x.isna().sum())).to_string())

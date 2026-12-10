"""BM1 (Alex 12/10 "find a way to get those players"): predict the boom fill-ins pre-lock. Player set: $4-7K WR/RB/TE on 2024-25
Milly labs (t375, props matrices) and 2026 wk 3-13 (PR-41 f100 s7). Boom = actual >= 2x our mean and >= 15. Baseline = the sim's own
P(draw >= 2x mean, >= 15). Features: mean, sd/mean, p95/mean, salary, value, own, own per proj pt (crowd vs us), has props,
team implied / game total / spread, teammate out (top-2 trailing target share didn't play; nflverse), position. Logistic fit on 2024,
AUC on 2025 and 2026."""
import sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from common import norm_name  # noqa
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
G = pd.read_csv("/home/user/q616/games.csv"); G = G[G.season >= 2024]; AL = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
gl = {}
for g in G.itertuples():
    for t, s in ((g.home_team, 1), (g.away_team, -1)): gl[(g.season, g.week, t)] = (g.total_line, g.total_line / 2 + s * g.spread_line / 2, s * g.spread_line)
wk_of = {(g.season, str(g.gameday)): g.week for g in G.itertuples()}
ST = pd.read_pickle("/home/user/stk/st.pkl"); R = ST[ST.position.isin(["WR", "TE", "RB"])]
out = set()
for (s, t), g in R[R.position.isin(["WR", "TE"])].groupby(["season", "team"]):
    played = g.groupby("week").key.apply(set).to_dict(); tg = g.pivot_table(index="week", columns="key", values="targets", aggfunc="sum").fillna(0); wks = sorted(played)
    for w in range(1, 19):
        prev = [x for x in wks if x < w][-3:]
        if len(prev) < 2: continue
        for k, v in tg.loc[prev].sum().nlargest(2).items():
            if v >= 12 and k not in played.get(w, set()) and w in played: out.add((s, w, t))
def rows(P, X, date, tag):
    season = int(date[:4]) if date[5:7] > "02" else int(date[:4]) - 1; w = wk_of.get((season, date)); res = []
    for i, p in P.items():
        if p["pos"] not in ("WR", "RB", "TE") or not (4000 <= float(p["salary"] or 0) <= 7000) or i not in X or p.get("act") is None: continue
        x = np.asarray(X[i], float); m = x.mean()
        if m < 4: continue
        t = AL.get(p["team"], p["team"]); tot, imp, spr = gl.get((season, w, t), (np.nan,) * 3); own = float(p.get("own") or 0) if p.get("own") == p.get("own") else 0.0
        hp = p.get("has_props") if "has_props" in p else (p.get("props") not in (None, "", 0) and p.get("props") == p.get("props"))
        res.append(dict(tag=tag, date=date, pos=p["pos"], mean=m, cv=x.std() / m, p95r=np.percentile(x, 95) / m, sal=float(p["salary"]) / 1000, val=m / float(p["salary"]) * 1000,
                        own=own, ownpp=own / m, hp=float(bool(hp)), tot=tot, imp=imp, spr=spr, mate=float((season, w, t) in out), psim=float(((x >= 2 * m) & (x >= 15)).mean()),
                        act=float(p["act"]), boom=float(p["act"] >= max(2 * m, 15))))
    return res
D = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    l = pickle.load(open(f, "rb")); d = str(l["date"])[:10]; D += rows(l["P"], l["X"] and {i: l["X"][i]["props"] for i in l["X"]}, d, d[:4])
for W in range(3, 14):
    l = pickle.load(open(f"/home/user/lab26_s7/lab_{W}.pkl", "rb")); d = str((pd.Timestamp("2026-09-13") + pd.Timedelta(days=7 * (W - 1))).date()); D += rows(l["P"], {i: l["X"][i]["f100"] for i in l["X"]}, d, "2026")
D = pd.DataFrame(D); D["tot"] = D.tot.fillna(D.tot.mean()); D["imp"] = D.imp.fillna(D.imp.mean()); D["spr"] = D.spr.fillna(0)
for p in ("RB", "TE"): D[p] = (D.pos == p).astype(float)
D.to_pickle("/home/user/stk/bm1.pkl"); print(D.groupby("tag").agg(n=("boom", "size"), boom=("boom", "mean"), mate=("mate", "mean")).round(3).to_string())
FS = {"base_psim": ["psim"], "mean": ["mean"], "all": ["mean", "cv", "p95r", "sal", "val", "own", "ownpp", "hp", "tot", "imp", "spr", "mate", "RB", "TE", "psim"],
      "nopsim": ["mean", "cv", "p95r", "sal", "val", "own", "ownpp", "hp", "tot", "imp", "spr", "mate", "RB", "TE"], "psim+own": ["psim", "own", "ownpp"], "psim+game": ["psim", "tot", "imp", "spr"], "psim+mate": ["psim", "mate"]}
tr = D[D.tag == "2024"]
for k, fs in FS.items():
    mu, sd = tr[fs].mean(), tr[fs].std() + 1e-9; m = LogisticRegression(C=.5, max_iter=2000).fit((tr[fs] - mu) / sd, tr.boom)
    pr = m.predict_proba((D[fs] - mu) / sd)[:, 1]; D[f"s_{k}"] = pr
    print(f"{k:10s}", " ".join(f"{t} AUC {roc_auc_score(D.boom[D.tag == t], pr[D.tag == t]):.3f}" for t in ("2024", "2025", "2026")), "" if len(fs) < 4 else dict(zip(fs, np.round(m.coef_[0], 2))))
for c in ("own", "ownpp", "tot", "imp", "mate", "cv", "val"):
    print(c, " ".join(f"{t} {roc_auc_score(D.boom[D.tag == t], D[c][D.tag == t]):.3f}" for t in ("2024", "2025", "2026")))
D.to_pickle("/home/user/stk/bm1.pkl")

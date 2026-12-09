"""T3-113 (Q325): a QB projection model from public data (nflverse 2021-26 + closing lines), fit on 2021-24, scored on the
SaberSim Milly labs (2024 = in-sample check, 2025-26 = hold-out) against SS means and props means, within-slate Spearman and corr."""
import os, re, glob, pickle, unicodedata, numpy as np, pandas as pd
from scipy import stats
NF = "/home/user/nfv"; LAB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache", "sabersim")
def nk(x):
    x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower(); x = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", x); return re.sub("[^a-z]", "", x)
A = pd.concat([pd.read_csv(f"{NF}/s{y if y < 2026 else 26}.csv.gz", low_memory=False) for y in range(2021, 2027)])
A = A[A.season_type == "REG"].copy(); A["k"] = A.player_display_name.map(nk)
for c in ("attempts", "passing_yards", "passing_tds", "passing_interceptions", "rushing_yards", "rushing_tds", "carries", "rushing_fumbles_lost", "sack_fumbles_lost", "passing_2pt_conversions", "rushing_2pt_conversions"):
    A[c] = A[c].fillna(0) if c in A else 0
A["dk"] = (A.passing_yards * .04 + A.passing_tds * 4 - A.passing_interceptions + 3 * (A.passing_yards >= 300) + A.rushing_yards * .1 + A.rushing_tds * 6
           + 3 * (A.rushing_yards >= 100) - A.rushing_fumbles_lost - A.sack_fumbles_lost + 2 * (A.passing_2pt_conversions + A.rushing_2pt_conversions))
G = pd.read_csv(f"{NF}/games.csv"); G = G[G.season.between(2021, 2026) & (G.game_type == "REG")]
lines = pd.concat([G.assign(team=G.home_team, opp=G.away_team, imp=(G.total_line + G.spread_line) / 2, spr=G.spread_line, home=1)[["season", "week", "gameday", "team", "opp", "imp", "spr", "total_line", "roof", "wind", "home"]],
                   G.assign(team=G.away_team, opp=G.home_team, imp=(G.total_line - G.spread_line) / 2, spr=-G.spread_line, home=0)[["season", "week", "gameday", "team", "opp", "imp", "spr", "total_line", "roof", "wind", "home"]]])
lines["dome"] = lines.roof.isin(["dome", "closed"]).astype(int); lines["wind"] = lines.wind.fillna(0) * (1 - lines.dome)
# team pass attempts per game and opponent QB points allowed (prior games only)
T = A.groupby(["season", "week", "team"]).agg(att=("attempts", "sum"), car=("carries", "sum")).reset_index().sort_values(["season", "week"])
T["pr"] = T.att / (T.att + T.car)
T["pr_prior"] = T.groupby(["season", "team"]).pr.transform(lambda s: s.shift().expanding().mean())
qbg = A[A.position == "QB"].sort_values("attempts").groupby(["season", "week", "team"]).tail(1)   # the game's main QB
qbg = qbg.merge(lines[["season", "week", "team", "opp"]], on=["season", "week", "team"], how="left")
allow = qbg.groupby(["season", "week", "opp"]).dk.sum().rename("allow").reset_index().rename(columns={"opp": "team"}).sort_values(["season", "week"])
allow["allow_prior"] = allow.groupby(["season", "team"]).allow.transform(lambda s: s.shift().expanding().mean())
lg = allow.groupby("season").allow.mean()
# QB history (all seasons, prior starts), exponentially weighted
Q = A[(A.position == "QB") & (A.attempts >= 10)].sort_values(["season", "week"]).copy()
Q["t"] = Q.season * 100 + Q.week
def ew(s, h=6): return s.shift().ewm(halflife=h, min_periods=1).mean()
for c, n in (("dk", "qdk"), ("rushing_yards", "qry"), ("attempts", "qatt"), ("passing_yards", "qpy"), ("passing_tds", "qptd")):
    Q[n] = Q.groupby("k")[c].transform(ew)
Q["nprior"] = Q.groupby("k").cumcount()
D = Q.merge(lines, on=["season", "week", "team"], how="left").merge(T[["season", "week", "team", "pr_prior"]], on=["season", "week", "team"], how="left")
D = D.merge(allow[["season", "week", "team", "allow_prior"]].rename(columns={"team": "opp"}), on=["season", "week", "opp"], how="left")
D["allow_prior"] = D.allow_prior.fillna(D.season.map(lg)); D["pr_prior"] = D.pr_prior.fillna(.58)
D = D[D.imp.notna() & (D.nprior >= 1)].copy()
F = ["imp", "spr", "qdk", "qry", "qatt", "qpy", "pr_prior", "allow_prior", "dome", "wind", "home"]
D[F] = D[F].fillna(D[F].median())
tr = D[D.season <= 2024]
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
lin = RidgeCV(alphas=[1, 10, 100]).fit(tr[F], tr.dk); gb = HistGradientBoostingRegressor(max_iter=300, learning_rate=.05, max_depth=3, min_samples_leaf=40).fit(tr[F], tr.dk)
print("ridge coefs", dict(zip(F, np.round(lin.coef_, 3))))
D["m_lin"] = lin.predict(D[F]); D["m_gb"] = gb.predict(D[F]); D["m"] = (D.m_lin + D.m_gb) / 2
for y in (2025, 2026):
    h = D[D.season == y]; print(y, "all QB games corr: lin %.3f gb %.3f avg %.3f | naive qdk %.3f, imp %.3f" % tuple(np.corrcoef(h[c], h.dk)[0, 1] for c in ("m_lin", "m_gb", "m", "qdk", "imp")))
# labs: QBs per slate, compare model vs SS mean vs props mean within slate
D["date"] = pd.to_datetime(D.gameday)
res = []
for f in sorted(glob.glob(f"{LAB}/lab_*.pkl")):
    d = pickle.load(open(f, "rb")); dt = pd.Timestamp(d["date"]); yr = dt.year if dt.month >= 8 else dt.year - 1
    rows = []
    for i, p in d["P"].items():
        if p["pos"] != "QB" or p.get("act_fix") is None: continue
        x = d["X"].get(i, {})
        if "ss" not in x: continue
        m = D[(D.k == nk(p["name"])) & (D.season == yr) & ((D.date - dt).abs() <= pd.Timedelta(days=3))]
        if len(m) != 1: continue
        rows.append((float(np.mean(x["ss"])), float(np.mean(x["props"])) if "props" in x else np.nan, p.get("proj"), float(m.m.iloc[0]), float(m.m_lin.iloc[0]), p["act_fix"], p["salary"]))
    if len(rows) < 8: continue
    R = np.array(rows, float); res.append((yr, d["date"], len(R)) + tuple(stats.spearmanr(R[:, j], R[:, 5])[0] for j in (0, 1, 2, 3, 4)) + tuple(np.corrcoef(R[:, j], R[:, 5])[0, 1] for j in (0, 3)) + (stats.spearmanr((R[:, 0] + R[:, 3]) / 2, R[:, 5])[0], stats.spearmanr(.75 * R[:, 0] + .25 * R[:, 3], R[:, 5])[0]))
Rz = pd.DataFrame(res, columns=["yr", "date", "n", "sp_ss", "sp_props", "sp_proj", "sp_model", "sp_lin", "r_ss", "r_model", "sp_avg", "sp_75ss"])
print(Rz.groupby("yr")[["n", "sp_ss", "sp_props", "sp_proj", "sp_model", "sp_lin", "r_ss", "r_model", "sp_avg", "sp_75ss"]].mean().round(3)); print(Rz.groupby("yr").size())
for y in (2025, 2026):
    h = Rz[Rz.yr == y]; dd = h.sp_avg - h.sp_ss; print(y, "avg-vs-ss Spearman diff %+.3f t %.1f; model-vs-ss %+.3f" % (dd.mean(), dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd))), (h.sp_model - h.sp_ss).mean()))
Rz.to_pickle("/home/user/nfv/q325.pkl")

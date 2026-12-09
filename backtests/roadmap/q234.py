"""Q234: broad projection upgrade. Per-position LightGBM on props lines + nflverse usage + game lines. No props before 2024, so fit 2024
(early stop on 2024 wk 15-18), hold 2025. Compare within-game Spearman (players with props, both teams) vs the props formula and SS proj (T3-75 lab)."""
import re, glob, pickle, datetime, warnings, numpy as np, pandas as pd, lightgbm as lgb
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower()))
TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LAR"}
fix = lambda t: TF.get(t, t)
def dk(d):
    f = lambda c: d[c].fillna(0) if c in d else 0
    return (.04 * f("passing_yards") + 4 * f("passing_tds") - f("passing_interceptions") + .1 * f("rushing_yards") + 6 * f("rushing_tds") + f("receptions")
            + .1 * f("receiving_yards") + 6 * f("receiving_tds") - f("sack_fumbles_lost") - f("rushing_fumbles_lost") - f("receiving_fumbles_lost")
            + 2 * (f("passing_2pt_conversions") + f("rushing_2pt_conversions") + f("receiving_2pt_conversions")) + 6 * f("special_teams_tds")
            + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100))
G = pd.read_csv("/home/user/ext/games.csv"); G = G[G.game_type == "REG"]
rows = []
for y in (2024, 2025):
    d = pd.read_csv(f"/home/user/ext/spw{y}.csv.gz", low_memory=False); d = d[(d.season_type == "REG") & d.position.isin(["QB", "RB", "WR", "TE"])].copy()
    d["team"] = d.team.map(fix); d["opponent_team"] = d.opponent_team.map(fix); d["dk"] = dk(d); d["key"] = d.player_display_name.map(nm)
    tc = d.groupby(["team", "week"]).carries.sum().rename("tcar"); d = d.join(tc, on=["team", "week"]); d["car_share"] = d.carries.fillna(0) / d.tcar.replace(0, np.nan)
    allowed = d.groupby(["opponent_team", "position", "week"]).dk.sum().rename("allow").reset_index()
    d = d.sort_values("week")
    for c, src in (("u_dk", "dk"), ("u_tgt", "targets"), ("u_ts", "target_share"), ("u_ays", "air_yards_share"), ("u_wopr", "wopr"), ("u_car", "carries"),
                   ("u_cs", "car_share"), ("u_att", "attempts"), ("u_ry", "rushing_yards")):
        d[c] = d.groupby("player_id")[src].transform(lambda s: s.shift().expanding().mean())
        d[c + "3"] = d.groupby("player_id")[src].transform(lambda s: s.shift().rolling(3, min_periods=1).mean())
    d["u_games"] = d.groupby("player_id").cumcount()
    al = allowed.sort_values("week"); al["opp_allow"] = al.groupby(["opponent_team", "position"]).allow.transform(lambda s: s.shift().expanding().mean())
    d = d.merge(al[["opponent_team", "position", "week", "opp_allow"]], on=["opponent_team", "position", "week"], how="left")
    g = G[G.season == y].copy(); g["home_team"] = g.home_team.map(fix); g["away_team"] = g.away_team.map(fix)
    gh = g.assign(team=g.home_team, home=1, spread=g.spread_line); ga = g.assign(team=g.away_team, home=0, spread=-g.spread_line)
    gl = pd.concat([gh, ga])[["week", "team", "home", "spread", "total_line", "roof", "wind", "temp", "game_id"]].rename(columns={"game_id": "gid"})
    gl["implied"] = gl.total_line / 2 + gl.spread / 2; gl["dome"] = gl.roof.isin(["dome", "closed"]).astype(int)
    d = d.merge(gl.drop(columns="roof"), on=["week", "team"], how="left"); d["season"] = y
    # props
    pf = sorted(glob.glob(f"/home/user/gridiron-sim/data/props_hist/props_{y}_7am_*.csv.gz")); p = pd.concat([pd.read_csv(f) for f in pf])
    p["key"] = p.player.map(nm); ov = p[p.label == "Over"].groupby(["week", "key", "market"]).point.median().unstack()
    am = lambda x: np.where(x < 0, -x / (-x + 100), 100 / (x + 100))
    td = p[(p.market == "player_anytime_td") & (p.label == "Yes")].assign(pr=lambda q: am(q.price.astype(float))).groupby(["week", "key"]).pr.median().rename("p_atd")
    pr = ov.join(td, how="outer"); pr.columns = [c.replace("player_", "p_") for c in pr.columns]; pr = pr.reset_index()
    d = d.merge(pr, on=["week", "key"], how="inner")
    rows.append(d)
D = pd.concat(rows, ignore_index=True)
for c in ("p_pass_yds", "p_pass_tds", "p_rush_yds", "p_reception_yds", "p_receptions", "p_atd"):
    if c not in D: D[c] = np.nan
D["p_form"] = (.04 * D.p_pass_yds.fillna(0) + 4 * D.p_pass_tds.fillna(0) + .1 * D.p_rush_yds.fillna(0) + .1 * D.p_reception_yds.fillna(0) + D.p_receptions.fillna(0)
               + 6 * D.p_atd.fillna(0) + np.where(D.position == "QB", 0, 0))
PROPS = [c for c in D.columns if c.startswith("p_") and "alternate" not in c]
USE = [c for c in D.columns if c.startswith("u_")] + ["opp_allow"]
GAME = ["home", "spread", "total_line", "implied", "dome", "wind", "temp"]
ARMS = {"props_gbm": PROPS, "full_gbm": PROPS + USE + GAME, "use_game_gbm": USE + GAME}
print("rows", D.groupby("season").size().to_dict(), "props cols", PROPS)
for a, F in ARMS.items():
    D[a] = np.nan
    for pos in ("QB", "RB", "WR", "TE"):
        tr = D[(D.season == 2024) & (D.position == pos) & (D.week <= 14)]; va = D[(D.season == 2024) & (D.position == pos) & (D.week > 14)]
        m = lgb.LGBMRegressor(n_estimators=2000, learning_rate=.02, num_leaves=15, min_child_samples=30, subsample=.8, subsample_freq=1, colsample_bytree=.8, verbose=-1)
        m.fit(tr[F], tr.dk, eval_set=[(va[F], va.dk)], callbacks=[lgb.early_stopping(100, verbose=False)])
        it = m.best_iteration_
        m2 = lgb.LGBMRegressor(n_estimators=max(it, 50), learning_rate=.02, num_leaves=15, min_child_samples=30, subsample=.8, subsample_freq=1, colsample_bytree=.8, verbose=-1)
        m2.fit(D[(D.season == 2024) & (D.position == pos)][F], D[(D.season == 2024) & (D.position == pos)].dk)
        msk = (D.season == 2025) & (D.position == pos); D.loc[msk, a] = m2.predict(D.loc[msk, F])
        msk = (D.season == 2024) & (D.position == pos) & (D.week > 14); D.loc[msk, a] = m.predict(D.loc[msk, F])
def wg(df, col):
    r = [spearmanr(g[col], g.dk)[0] for _, g in df.groupby("gid") if len(g) >= 6 and g[col].notna().all()]
    return np.mean(r), np.std(r, ddof=1) / np.sqrt(len(r)), len(r)
H = D[D.season == 2025]; T = D[(D.season == 2024) & (D.week > 14)]
for nmn, df in (("2024 wk15-18 (tune)", T), ("2025 hold", H)):
    for col in ["p_form"] + list(ARMS):
        m_, se, n = wg(df, col); print(f"{nmn:20} {col:14} within-game Spearman {m_:.3f} (se {se:.3f}, games {n})  pearson all {np.corrcoef(df[col].fillna(0), df.dk)[0,1]:.3f}")
    dd = np.array([spearmanr(g.full_gbm, g.dk)[0] - spearmanr(g.p_form, g.dk)[0] for _, g in df.groupby("gid") if len(g) >= 6])
    print(f"{nmn:20} paired full_gbm - p_form {dd.mean():+.3f} (se {dd.std(ddof=1)/np.sqrt(len(dd)):.3f})")
pickle.dump(D, open("/home/user/q234/q234_D.pkl", "wb"))

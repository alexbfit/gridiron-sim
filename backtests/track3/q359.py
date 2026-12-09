"""T3-130: can a usage model beat the EW share prior for ACTIVE receivers? nflverse 2022-26 (weekly rosters ACT, snap counts by name+team).
Target: this week's target share. Features (all pre-game): EW4 share prior (the sim-like baseline), last game, mean of last 2, season mean,
last snap %, snap % trend (last - EW4 snap), games with team, position dummies, team's prior pass rate. Ridge fit 2022-24, hold 2025-26."""
import re, unicodedata, numpy as np, pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
NF = "/home/user/nfv"
def nk(x): x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower(); x = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", x); return re.sub("[^a-z]", "", x)
S = pd.concat([pd.read_csv(f"{NF}/s{y if y < 2026 else 26}.csv.gz", low_memory=False) for y in range(2022, 2027)])
S = S[S.season_type == "REG"][["player_id", "season", "week", "team", "targets", "carries", "attempts"]].fillna(0)
R = pd.concat([pd.read_csv(f"{NF}/r{y}.csv", low_memory=False, usecols=["season", "week", "team", "position", "status", "gsis_id", "game_type", "full_name"]) for y in range(2022, 2027)])
R = R[(R.game_type == "REG") & R.position.isin(["WR", "TE", "RB"]) & R.gsis_id.notna() & (R.status == "ACT")].rename(columns={"gsis_id": "player_id"}).drop_duplicates(["player_id", "season", "week"])
team = S.groupby(["season", "week", "team"]).agg(tt=("targets", "sum"), tc=("carries", "sum"), ta=("attempts", "sum")).reset_index()
R = R.merge(team, on=["season", "week", "team"]).merge(S[["player_id", "season", "week", "targets"]], on=["player_id", "season", "week"], how="left").fillna({"targets": 0})
R["sh"] = R.targets / R.tt.clip(lower=1); R["k"] = R.full_name.map(nk)
SN = pd.concat([pd.read_csv(f"{NF}/sn{y}.csv.gz", low_memory=False) for y in range(2022, 2027)]); SN = SN[SN.game_type == "REG"]; SN["k"] = SN.player.map(nk)
R = R.merge(SN[["k", "team", "season", "week", "offense_pct"]].drop_duplicates(["k", "team", "season", "week"]), on=["k", "team", "season", "week"], how="left")
R["offense_pct"] = R.offense_pct.fillna(0); R["t"] = R.season * 100 + R.week; R = R.sort_values("t")
g = R.groupby(["player_id", "team", "season"])
R["ew4"] = g.sh.transform(lambda s: s.shift().ewm(halflife=4, min_periods=1).mean())
R["l1"] = g.sh.shift(); R["l2"] = g.sh.transform(lambda s: s.shift().rolling(2, min_periods=1).mean())
R["smean"] = g.sh.transform(lambda s: s.shift().expanding().mean()); R["n"] = g.cumcount()
R["snap1"] = g.offense_pct.shift(); R["snapew"] = g.offense_pct.transform(lambda s: s.shift().ewm(halflife=4, min_periods=1).mean()); R["snaptr"] = R.snap1 - R.snapew
pr = team.sort_values(["season", "week"]).copy(); pr["pr"] = pr.ta / (pr.ta + pr.tc); pr["pr_prior"] = pr.groupby(["season", "team"]).pr.transform(lambda s: s.shift().expanding().mean())
R = R.merge(pr[["season", "week", "team", "pr_prior"]], on=["season", "week", "team"], how="left")
for p_ in ("WR", "TE", "RB"): R["is" + p_] = (R.position == p_).astype(float)
F = ["ew4", "l1", "l2", "smean", "snap1", "snapew", "snaptr", "n", "pr_prior", "isWR", "isTE", "isRB"]
D = R[R.ew4.notna() & R.snap1.notna()].copy(); D[F] = D[F].fillna(D[F].median()); D["n"] = D.n.clip(upper=12)
tr, ho = D[D.season <= 2024], D[D.season >= 2025]
lin = RidgeCV(alphas=[.1, 1, 10]).fit(tr[F], tr.sh); gb = HistGradientBoostingRegressor(max_iter=300, learning_rate=.05, max_depth=4, min_samples_leaf=60).fit(tr[F], tr.sh)
print("ridge", dict(zip(F, np.round(lin.coef_, 3))))
for nm, d in (("train", tr), ("hold", ho)):
    pl, pg = lin.predict(d[F]), gb.predict(d[F])
    for lab, x in (("ew4 (sim-like)", d.ew4), ("ridge", pl), ("gbm", pg), ("avg", (pl + pg) / 2)):
        print(f"{nm:5} {lab:15} MAE {np.abs(x - d.sh).mean():.4f} corr {np.corrcoef(x, d.sh)[0,1]:.3f}  (n {len(d)})")
    big = d.ew4 >= .15; x = (pl + pg) / 2
    print(f"{nm:5} regulars (ew4 >= .15) n {big.sum()}: MAE ew4 {np.abs(d.ew4[big] - d.sh[big]).mean():.4f} avg {np.abs(x[big] - d.sh[big]).mean():.4f}; corr {np.corrcoef(d.ew4[big], d.sh[big])[0,1]:.3f} -> {np.corrcoef(x[big], d.sh[big])[0,1]:.3f}")

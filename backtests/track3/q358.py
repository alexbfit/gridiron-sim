"""T3-127 (Q358): pre-lock target-share projection, nflverse 2022-26. Universe per team-week = weekly-roster WR/TE/RB with status ACT
(game-active; INA/RES are out). Actual share = targets / team targets (0 if no stat row). Prior = EW (halflife 4) of the player's
earlier shares for that team in weeks he was ACT. Missing = players with prior >= .05 who are not ACT this week.
Compare: raw prior; proportional renormalization of the missing share (what the sim does); same-position preference (alpha fit 2022-24,
held out 2025-26). Metrics: MAE and corr of predicted vs actual share."""
import numpy as np, pandas as pd
NF = "/home/user/nfv"
S = pd.concat([pd.read_csv(f"{NF}/s{y if y < 2026 else 26}.csv.gz", low_memory=False) for y in range(2022, 2027)])
S = S[S.season_type == "REG"][["player_id", "season", "week", "team", "targets", "carries"]].fillna(0)
R = pd.concat([pd.read_csv(f"{NF}/r{y}.csv", low_memory=False, usecols=["season", "week", "team", "position", "status", "gsis_id", "game_type"]) for y in range(2022, 2027)])
R = R[(R.game_type == "REG") & R.position.isin(["WR", "TE", "RB"]) & R.gsis_id.notna()].rename(columns={"gsis_id": "player_id"}).drop_duplicates(["player_id", "season", "week"])
tt = S.groupby(["season", "week", "team"]).agg(tt=("targets", "sum"), tc=("carries", "sum")).reset_index()
R = R.merge(tt, on=["season", "week", "team"], how="inner")      # team played that week
R = R.merge(S[["player_id", "season", "week", "targets", "carries"]], on=["player_id", "season", "week"], how="left").fillna({"targets": 0, "carries": 0})
R["act"] = R.status == "ACT"; R["sh"] = np.where(R.act, R.targets / R.tt.clip(lower=1), np.nan); R["csh"] = np.where(R.act, R.carries / R.tc.clip(lower=1), np.nan)
R["t"] = R.season * 100 + R.week; R = R.sort_values("t")
for c, p in (("sh", "prior"), ("csh", "cprior")):
    R[p] = R.groupby(["player_id", "team", "season"])[c].transform(lambda s: s.shift().ewm(halflife=4, ignore_na=True, min_periods=1).mean())
R[["prior", "cprior"]] = R.groupby(["player_id", "team", "season"])[["prior", "cprior"]].ffill()
D = R[R.prior.notna()].copy()
D["prev_act"] = D.groupby(["player_id", "team", "season"]).act.shift().fillna(False).astype(bool)
miss = D[(~D.act) & (D.prior >= .05) & D.prev_act]   # FRESH absences only: active last week, out this week (long absences are already in teammates' priors)
ms = miss.groupby(["season", "week", "team", "position"]).prior.sum().rename("miss_same").reset_index()
ma = miss.groupby(["season", "week", "team"]).prior.sum().rename("miss_all").reset_index()
X = D[D.act].merge(ms, on=["season", "week", "team", "position"], how="left").merge(ma, on=["season", "week", "team"], how="left").fillna({"miss_same": 0, "miss_all": 0})
X["pos_prior_sum"] = X.groupby(["season", "week", "team", "position"]).prior.transform("sum"); X["prior_sum"] = X.groupby(["season", "week", "team"]).prior.transform("sum")
def pred(d, a, k=1.0):
    same = a * d.miss_same * d.prior / d.pos_prior_sum.clip(lower=1e-6); rest = (d.miss_all - a * d.miss_same) * d.prior / d.prior_sum.clip(lower=1e-6)
    return d.prior + k * (same + rest)
tr, ho = X[X.season <= 2024], X[X.season >= 2025]
grid = [(a, k) for a in np.linspace(0, 1, 11) for k in np.linspace(0, 1.5, 16)]
best = min(grid, key=lambda g: (pred(tr, *g) - tr.sh).abs().mean()); print("fit alpha %.2f, absorb k %.2f" % best)
for nm, d in (("train", tr), ("hold", ho)):
    for sub, m in (("all", np.ones(len(d), bool)), ("team missing a regular", (d.miss_all > 0).values), ("same-pos missing", (d.miss_same > 0).values)):
        x = d[m]
        print(f"{nm:5} {sub:24} n {m.sum():5}  MAE prior {(x.prior - x.sh).abs().mean():.4f}  prop(sim) {(pred(x, 0) - x.sh).abs().mean():.4f}  fit {(pred(x, *best) - x.sh).abs().mean():.4f}  corr prior {np.corrcoef(x.prior, x.sh)[0,1]:.3f} prop {np.corrcoef(pred(x, 0), x.sh)[0,1]:.3f} fit {np.corrcoef(pred(x, *best), x.sh)[0,1]:.3f}")
X.to_pickle(f"{NF}/q358.pkl")

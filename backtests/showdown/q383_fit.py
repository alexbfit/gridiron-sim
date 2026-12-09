"""Q383: empirical Showdown role copula from nflverse 2020-23 (REG). Per game, 20 slots = [fav team: QB, RB1, RB2, WR1, WR2, WR3, TE1, TE2, K, DST] + [dog team: same]
(fav by closing spread_line). A slot's value is the player's DK points relative to his leave-one-out season mean (ratio, +2 smoothing), turned into a pooled
uniform rank per role; missing player -> NaN. Roles by season DK total within (season, team, position). Saves cache/showdown/q383_U.npy (games x 20)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, pandas as pd
from scipy.stats import rankdata
NV = sys.argv[1] if len(sys.argv) > 1 else "/tmp/nfv"; ROLES = ["QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1", "TE2", "K", "DST"]
gm = pd.read_csv(f"{NV}/games.csv"); gm = gm[(gm.season.between(2020, 2023)) & (gm.game_type == "REG")]
rows = []
for y in range(2020, 2024):
    p = pd.read_csv(f"{NV}/p_{y}.csv.gz", low_memory=False); p = p[p.season_type == "REG"]
    f0 = lambda c: p[c].fillna(0) if c in p.columns else 0
    p["dk"] = p.fantasy_points_ppr.fillna(0) + 3 * (f0("passing_yards") >= 300) + 3 * (f0("rushing_yards") >= 100) + 3 * (f0("receiving_yards") >= 100)
    k = p.position == "K"
    p.loc[k, "dk"] = (f0("pat_made") + 3 * (f0("fg_made_0_19") + f0("fg_made_20_29") + f0("fg_made_30_39")) + 4 * f0("fg_made_40_49") + 5 * (f0("fg_made_50_59") + f0("fg_made_60_")))[k]
    p = p[p.position.isin(["QB", "RB", "WR", "TE", "K"])][["season", "week", "game_id", "team", "player_id", "position", "dk"]]
    t = pd.read_csv(f"{NV}/t_{y}.csv.gz", low_memory=False); t = t[t.season_type == "REG"]; g0 = lambda c: t[c].fillna(0)
    sc = gm[gm.season == y].set_index("game_id"); opp_pts = []
    for _, r in t.iterrows():
        gg = sc.loc[r.game_id] if r.game_id in sc.index else None
        opp_pts.append(np.nan if gg is None else (gg.away_score if gg.home_team == r.team else gg.home_score))
    pa = np.array(opp_pts, float); tier = np.select([pa == 0, pa <= 6, pa <= 13, pa <= 20, pa <= 27, pa <= 34], [10, 7, 4, 1, 0, -1], -4)
    t["dk"] = g0("def_sacks") + 2 * g0("def_interceptions") + 2 * g0("fumble_recovery_opp") + 6 * (g0("def_tds") + g0("special_teams_tds")) + 2 * g0("def_safeties") + 2 * (g0("def_punt_blocks") + g0("def_fg_blocks")) + tier
    d = t[["season", "week", "game_id", "team", "dk"]].copy(); d["player_id"] = "DST_" + d.team; d["position"] = "DST"
    rows.append(pd.concat([p, d]))
A = pd.concat(rows, ignore_index=True)
tot = A.groupby(["season", "team", "position", "player_id"]).dk.agg(["sum", "count"]).reset_index()
tot["rk"] = tot.groupby(["season", "team", "position"])["sum"].rank(ascending=False, method="first").astype(int)
A = A.merge(tot, on=["season", "team", "position", "player_id"])
A["loo"] = (A["sum"] - A.dk) / np.maximum(A["count"] - 1, 1); A = A[A["count"] >= 4]
A["ratio"] = (A.dk + 2) / (A.loo + 2)
A["role"] = np.where(A.position.isin(["QB", "K", "DST"]), A.position, A.position + A.rk.astype(str))
A = A[A.role.isin(ROLES) & ~((A.position == "QB") & (A.rk > 1))]
A["u"] = A.groupby("role").ratio.transform(lambda s: (rankdata(s) - 0.5) / len(s))
idx = A.set_index(["game_id", "team", "role"]).u; idx = idx[~idx.index.duplicated()]
U = []
for _, g in gm.iterrows():
    fav, dog = (g.home_team, g.away_team) if g.spread_line >= 0 else (g.away_team, g.home_team)
    U.append([idx.get((g.game_id, tm, r), np.nan) for tm in (fav, dog) for r in ROLES])
U = np.array(U, float); np.save(os.path.join(paths.cache("showdown"), "q383_U.npy"), U)
print(U.shape, "missing share by slot", np.round(np.isnan(U).mean(0), 2))
from scipy.stats import spearmanr
def c(a, b): m = ~np.isnan(U[:, a]) & ~np.isnan(U[:, b]); return spearmanr(U[m, a], U[m, b])[0]
print("QB-WR1 %.2f QB-TE1 %.2f QB-RB1 %.2f QB-oppQB %.2f K-QB %.2f K-DST %.2f DST-oppQB %.2f RB1-oppRB1 %.2f" % (c(0, 3), c(0, 6), c(0, 1), c(0, 10), c(8, 0), c(8, 9), c(9, 10), c(1, 11)))

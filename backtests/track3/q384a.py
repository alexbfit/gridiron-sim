"""T3-141 (Q384) part a: empirical role copula from nflverse 2021-23 (REG). DK pts ~ PPR + 300/100-yd bonuses. Role = rank within
team-week-position by the player's season mean DK (players who played). Normal scores per role; Gaussian-copula corr for each
teammate role pair and opponent role pair. Writes /home/user/nfv/q384_cop.pkl {("same"|"opp", roleA, roleB): rho}."""
import numpy as np, pandas as pd, pickle, itertools
from scipy import stats
D = pd.concat([pd.read_csv(f"/home/user/nfv/s{y}.csv.gz", low_memory=False) for y in (2021, 2022, 2023)])
D = D[(D.season_type == "REG") & D.position.isin(["QB", "RB", "WR", "TE"])].copy()
f = lambda c: D[c].fillna(0)
D["dk"] = f("fantasy_points_ppr") + 3 * (f("passing_yards") >= 300) + 3 * (f("rushing_yards") >= 100) + 3 * (f("receiving_yards") >= 100)
D["smean"] = D.groupby(["season", "player_id"]).dk.transform("mean")
D["rk"] = D.groupby(["season", "week", "team", "position"]).smean.rank(ascending=False, method="first").astype(int)
CAP = {"QB": 1, "RB": 2, "WR": 3, "TE": 1}
D = D[D.rk <= D.position.map(CAP)].copy(); D["role"] = D.position + D.rk.astype(str)
D["z"] = D.groupby("role").dk.transform(lambda x: stats.norm.ppf((x.rank(method="average") - .5) / len(x)))
W = D.pivot_table(index=["season", "week", "team"], columns="role", values="z", aggfunc="first")
opp = D.groupby(["season", "week", "team"]).opponent_team.first()
Wo = W.copy(); Wo.index = pd.MultiIndex.from_tuples([(s, w, opp.get((s, w, t))) for s, w, t in W.index]); Wo.index.names = W.index.names; Wo = Wo[~Wo.index.duplicated()]
roles = sorted(W.columns); out = {}
for a, b in itertools.combinations(roles, 2):
    x = W[[a, b]].dropna(); out[("same", a, b)] = out[("same", b, a)] = float(np.corrcoef(x[a], x[b])[0, 1]) if len(x) > 100 else 0.0
J = W.join(Wo, rsuffix="_o", how="inner")
for a in roles:
    for b in roles:
        x = J[[a, b + "_o"]].dropna(); out[("opp", a, b)] = float(np.corrcoef(x[a], x[b + "_o"])[0, 1]) if len(x) > 100 else 0.0
pickle.dump(out, open("/home/user/nfv/q384_cop.pkl", "wb"))
for k in ("same", "opp"):
    print(k); print(pd.DataFrame({a: {b: out[(k, a, b)] if a != b or k == "opp" else 1.0 for b in roles} for a in roles}).round(2).to_string())

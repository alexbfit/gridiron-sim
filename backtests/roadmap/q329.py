"""Q329: H2/F ownership models + injury tag features (Q, LP/DNP practice, promoted backup). Fit 2024, hold 2025 vs real Milly %drafted. argv: games.csv"""

import os, sys, numpy as np, pandas as pd
from scipy.optimize import minimize
B = "/home/user/gridiron-sim/backtests"; SS = f"{B}/fields/sabersim/nfl"
gm = pd.read_csv(sys.argv[1]); gm = gm[gm.season >= 2024]
FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS", "LV": "LV"}
imp = {}
for r in gm.itertuples():
    if r.total_line == r.total_line:
        imp[(r.gameday, r.home_team)] = r.total_line / 2 + r.spread_line / 2; imp[(r.gameday, r.away_team)] = r.total_line / 2 - r.spread_line / 2
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main")].sort_values("entries").groupby("date").tail(1)
SLOTS = {"QB": 1, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1}
rows = []
for r in mi.itertuples():
    f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    p = pd.read_csv(f); p = p[p.proj.notna() & p.pos.notna() & (p.proj > 0)].copy(); p["pos"] = p.pos.astype(str).str.split("/").str[0]
    p["date"] = r.date; p["season"] = int(r.date[:4]) if int(r.date[5:7]) >= 8 else int(r.date[:4]) - 1
    p["imp"] = [imp.get((r.date, FIX.get(t, t)), np.nan) for t in p.team]
    rows.append(p)
D = pd.concat(rows, ignore_index=True); D["imp"] = D.imp.fillna(D.groupby("date").imp.transform("mean")).fillna(22)
print(f"slates {D.date.nunique()}, implied-total coverage {D.imp.notna().mean():.3f}")
D["value"] = D.proj / (D.salary / 1000); D["rk"] = D.groupby(["date", "team", "pos"]).proj.rank(ascending=False)
ti = D.groupby(["date", "team"]).imp.first().to_dict(); D["opp_imp"] = [ti.get((d, o), np.nan) for d, o in zip(D.date, D.opp)]
D["fav"] = (D.imp > D.opp_imp.fillna(D.imp)).astype(float)
z = lambda s: (s - s.mean()) / (s.std() or 1)
for c in ("value", "proj", "salary", "imp", "rk"): D["z_" + c] = D.groupby(["date", "pos"])[c].transform(z)
FE = {"H": ["z_value", "z_proj"], "F": ["z_value", "z_proj", "z_salary", "z_imp", "fav", "z_rk"]}
def pred(d, w, cols):
    out = pd.Series(0.0, index=d.index)
    for pos, sl in SLOTS.items():
        m = d.pos == pos
        if not m.any(): continue
        s = d.loc[m, cols].values @ w[pos]; e = np.exp(s - s.max())
        g = d.loc[m, "date"]; tot = pd.Series(e, index=d.index[m]).groupby(g).transform("sum")
        out[m] = np.minimum(60, 100 * sl * e / tot.values)
    return out
def fit(d, cols):
    W = {}
    for pos in SLOTS:
        dd = d[d.pos == pos]; X = dd[cols].values; y = dd.actual_own_milly.values; g = dd.date.values
        def nll(w):
            s = X @ w; tot = 0
            for gg in np.unique(g):
                m = g == gg; ls = s[m] - np.log(np.exp(s[m] - s[m].max()).sum()) - s[m].max(); t = y[m] / max(y[m].sum(), 1e-9); tot -= (t * ls).sum()
            return tot
        W[pos] = minimize(nll, np.zeros(len(cols)), method="BFGS").x
    return W

sys.path.insert(0, "/home/user/q182"); import injtags as IT
D = D[D.season <= 2025].copy()
yw = {d: IT.wk(d) for d in D.date.unique()}
D["tag"] = [IT.tag(*yw[d], t, n) for d, t, n in zip(D.date, D.team, D.name)]
D["prom"] = [IT.promoted(*yw[d], t, p, n) if p in ("RB", "WR", "TE") else "other" for d, t, p, n in zip(D.date, D.team, D.pos, D.name)]
D["q"] = (D.tag == "Q").astype(float); D["dd"] = D.tag.isin(["D", "O"]).astype(float)
D["lp"] = D.tag.isin(["LP", "DNP"]).astype(float); D["pr"] = (D.prom == "promoted").astype(float)
print("tag counts", D.tag.value_counts().to_dict(), "promoted", int(D.pr.sum()))
FE["T"] = ["z_value", "z_proj", "q", "lp", "pr"]
FE["T2"] = ["z_value", "z_proj", "q", "lp", "pr", "z_imp", "fav", "z_rk"]
tr = D[D.season == 2024]
M = {"H2": (fit(tr, FE["H"]), FE["H"]), "H2+tags": (fit(tr, FE["T"]), FE["T"]), "F": (fit(tr, FE["F"]), FE["F"]), "F+tags": (fit(tr, FE["T2"]), FE["T2"])}
print("H2+tags coefs", {p: np.round(v, 2).tolist() for p, v in M["H2+tags"][0].items()})
for y in (2024, 2025):
    d = D[D.season == y]; a = d.actual_own_milly
    P = {nm: pred(d, w, c) for nm, (w, c) in M.items()}; P["SS"] = d.proj_own_mme.fillna(0)
    for sub, m in [("all", np.ones(len(d), bool)), ("Q", d.q.values == 1), ("LP/DNP", d.lp.values == 1), ("promoted", d.pr.values == 1), ("own>=5", a.values >= 5)]:
        line = [f"{y} {sub:8s} n{m.sum():5d}"]
        for nm, pr in P.items():
            e = (pr[m] - a[m]); line.append(f"{nm} mae {np.abs(e).mean():.2f} bias {e.mean():+.2f} r {np.corrcoef(pr[m], a[m])[0,1]:.3f}")
        print(" | ".join(line))

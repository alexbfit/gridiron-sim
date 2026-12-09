"""RM44 (Q167): re-fit our ownership model on the archive's real Milly %drafted with pre-lock features only.
Per position (QB/RB/WR/TE/DST), ownership share = softmax over the slate's players of w . x, scaled to 100 x slots, capped at 60.
x: z(value = proj/salary), z(proj), z(salary), z(team implied total, nfldata closing), favourite flag, z(proj rank within team/pos).
'proj' is SaberSim's mean (stand-in for our blend). Models: H = live heuristic (b 1.4 on value, c 0.8 on proj),
H2 = heuristic refit on 2024, F = full features. Fit 2024 (cross-entropy vs actual share), hold out 2025-26; SS pre-lock for reference.
argv: nfldata games.csv"""
import os, sys, numpy as np, pandas as pd
from scipy.optimize import minimize
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SS = f"{B}/fields/sabersim/nfl"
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
tr = D[D.season == 2024]
models = {"H(live b1.4 c.8)": ({p: np.array([1.4, .8]) for p in SLOTS}, FE["H"]), "H2 refit": (fit(tr, FE["H"]), FE["H"]), "F full": (fit(tr, FE["F"]), FE["F"])}
for nm, (w, cols) in models.items():
    if nm == "F full": print("F coefs:", {p: np.round(v, 2).tolist() for p, v in w.items()}, "cols", cols)
for y in (2024, 2025, 2026):
    d = D[D.season == y]; a = d.actual_own_milly; line = [f"{y}:"]
    for nm, (w, cols) in models.items():
        pr = pred(d, w, cols); line.append(f"{nm} mae {np.abs(pr - a).mean():.2f} corr {np.corrcoef(pr, a)[0,1]:.3f}")
    ss = d.proj_own_mme.fillna(0); line.append(f"SS mae {np.abs(ss - a).mean():.2f} corr {np.corrcoef(ss, a)[0,1]:.3f}")
    print(" | ".join(line))
import pickle; pickle.dump({k: v for k, v in models.items()}, open(f"{B}/roadmap/rm44_models.pkl", "wb"))

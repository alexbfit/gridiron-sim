"""RM45: props-implied DK projection (7am Sunday, RM33 method) as the input to the per-position ownership softmax.
2024-25 main-slate Millys (props_hist covers Sunday main slates). Skill positions only (props have no DST); players without
props get the slate's minimum props value at that position. Fit (b value, c proj) per position on 2024, hold out 2025.
Compare: same form on SaberSim's projection; SaberSim pre-lock own; live heuristic on props."""
import os, sys, re, numpy as np, pandas as pd
from scipy.optimize import minimize
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SS = f"{B}/fields/sabersim/nfl"
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def props(y):
    fs = ["props_2024_7am_full.csv.gz"] if y == 2024 else ["props_2025_7am_core.csv.gz"]
    d = pd.concat([pd.read_csv(f"{os.path.dirname(B)}/data/props_hist/{f}") for f in fs]); d = d[d.player.notna()]
    d["date"] = (pd.to_datetime(d.commence_time) - pd.Timedelta(hours=5)).dt.strftime("%Y-%m-%d")
    L = d[d.label == "Over"].groupby(["date", "player", "market"]).point.median().unstack()
    td = d[(d.market == "player_anytime_td") & (d.label == "Yes")].copy(); td["p"] = np.where(td.price > 0, 100 / (td.price + 100), -td.price / (-td.price + 100)) * .92
    L = L.join(td.groupby(["date", "player"]).p.mean(), how="outer").fillna(0); g = lambda c: L[c] if c in L else 0
    L["pp"] = g("player_pass_yds") * .04 + g("player_pass_tds") * 4 + g("player_rush_yds") * .1 + g("player_receptions") + g("player_reception_yds") * .1 + L["p"] * 6
    L = L.reset_index(); L["k"] = L.player.map(nm); return L.groupby(["date", "k"]).pp.max().to_dict()
PP = {**props(2024), **props(2025)}
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main")].sort_values("entries").groupby("date").tail(1)
rows = []
for r in mi.itertuples():
    y = int(r.date[:4]) if int(r.date[5:7]) >= 8 else int(r.date[:4]) - 1
    if y not in (2024, 2025): continue
    f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    p = pd.read_csv(f); p = p[p.proj.notna() & p.pos.notna() & (p.proj > 0)].copy(); p["pos"] = p.pos.astype(str).str.split("/").str[0]; p = p[p.pos.isin(["QB", "RB", "WR", "TE"])]
    p["pp"] = [PP.get((r.date, nm(n)), np.nan) for n in p.name]
    if p.pp.notna().mean() < .2: continue
    p["pp"] = p.pp.fillna(p.groupby("pos").pp.transform("min")).fillna(0); p["date"] = r.date; p["season"] = y; rows.append(p)
D = pd.concat(rows, ignore_index=True); print(f"slates {D.date.nunique()} (2024 {D[D.season==2024].date.nunique()}, 2025 {D[D.season==2025].date.nunique()}); props coverage of owned players (actual >= 2%): {(D[D.actual_own_milly>=2].pp > 0).mean():.3f}")
SLOTS = {"QB": 1, "RB": 2.4, "WR": 3.4, "TE": 1.2}
z = lambda s: (s - s.mean()) / (s.std() or 1)
for src in ("pp", "proj"):
    D[f"zv_{src}"] = D.groupby(["date", "pos"])[src].transform(lambda s: z(s)) * 0 + D.groupby(["date", "pos"]).apply(lambda g: z(g[src] / (g.salary / 1000))).reset_index(level=[0, 1], drop=True)
    D[f"zp_{src}"] = D.groupby(["date", "pos"])[src].transform(z)
def pred(d, w, src):
    out = pd.Series(0.0, index=d.index)
    for pos, sl in SLOTS.items():
        m = d.pos == pos; s = w[pos][0] * d.loc[m, f"zv_{src}"] + w[pos][1] * d.loc[m, f"zp_{src}"]; e = np.exp(s)
        out[m] = np.minimum(60, 100 * sl * e / e.groupby(d.loc[m, "date"]).transform("sum"))
    return out
def fit(d, src):
    W = {}
    for pos in SLOTS:
        dd = d[d.pos == pos]; X = dd[[f"zv_{src}", f"zp_{src}"]].values; y = dd.actual_own_milly.values; g = dd.date.values
        def nll(w):
            s = X @ w; t = 0
            for gg in np.unique(g):
                m = g == gg; ls = s[m] - s[m].max() - np.log(np.exp(s[m] - s[m].max()).sum()); t -= (y[m] / max(y[m].sum(), 1e-9) * ls).sum()
            return t
        W[pos] = minimize(nll, np.zeros(2), method="BFGS").x
    return W
tr = D[D.season == 2024]
M = {"props live-form": ({p: np.array([1.4, .8]) for p in SLOTS}, "pp"), "props refit": (fit(tr, "pp"), "pp"), "SSproj refit": (fit(tr, "proj"), "proj")}
print("props refit coefs", {p: np.round(v, 2).tolist() for p, v in M["props refit"][0].items()})
for y in (2024, 2025):
    d = D[D.season == y]; a = d.actual_own_milly; line = [f"{y}:"]
    for k, (w, src) in M.items(): pr = pred(d, w, src); line.append(f"{k} mae {np.abs(pr - a).mean():.2f} corr {np.corrcoef(pr, a)[0,1]:.3f}")
    ss = d.proj_own_mme.fillna(0); line.append(f"SS own mae {np.abs(ss - a).mean():.2f} corr {np.corrcoef(ss, a)[0,1]:.3f}"); print(" | ".join(line))

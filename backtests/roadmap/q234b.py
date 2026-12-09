"""Q234b: residual GBM on top of the props formula (target dk - p_form; usage + game + props features), blend p_form + k*resid; plus SS proj on overlap (T3-75 lab)."""
import pickle, glob, datetime, re, numpy as np, pandas as pd, lightgbm as lgb, warnings
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
D = pickle.load(open("q234_D.pkl", "rb"))
PROPS = [c for c in D.columns if c.startswith("p_") and "alternate" not in c]; USE = [c for c in D.columns if c.startswith("u_")] + ["opp_allow"]
F = PROPS + USE + ["home", "spread", "total_line", "implied", "dome", "wind", "temp"]; D["res"] = D.dk - D.p_form; D["rhat"] = np.nan
for pos in ("QB", "RB", "WR", "TE"):
    tr = D[(D.season == 2024) & (D.position == pos)]
    m = lgb.LGBMRegressor(n_estimators=300, learning_rate=.01, num_leaves=7, min_child_samples=60, subsample=.8, subsample_freq=1, colsample_bytree=.7, verbose=-1).fit(tr[F], tr.res)
    msk = (D.season == 2025) & (D.position == pos); D.loc[msk, "rhat"] = m.predict(D.loc[msk, F])
H = D[D.season == 2025].copy()
def wg(df, col):
    r = [spearmanr(g[col], g.dk)[0] for _, g in df.groupby("gid") if len(g) >= 6 and g[col].notna().all()]; return np.mean(r), len(r)
for k in (0, .25, .5, 1):
    H["b"] = H.p_form + k * H.rhat; m_, n = wg(H, "b")
    dd = np.array([spearmanr(g.b, g.dk)[0] - spearmanr(g.p_form, g.dk)[0] for _, g in H.groupby("gid") if len(g) >= 6]); print(f"2025 p_form + {k} * resid_gbm: {m_:.3f} paired {dd.mean():+.4f} (se {dd.std(ddof=1)/np.sqrt(len(dd)):.4f})")
# SS proj overlap
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower())); ss = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); dte = datetime.date.fromisoformat(str(lab["date"])[:10]); y = dte.year if dte.month > 3 else dte.year - 1
    w = (dte - {2024: datetime.date(2024, 9, 5), 2025: datetime.date(2025, 9, 4)}[y]).days // 7 + 1
    for i, p in lab["P"].items():
        if p["pos"] in ("QB", "RB", "WR", "TE") and p["proj"]: ss.append((y, w, nm(p["name"]), p["proj"]))
S = pd.DataFrame(ss, columns=["season", "week", "key", "ss"]).drop_duplicates(["season", "week", "key"])
for y in (2024, 2025):
    O = D[D.season == y].merge(S, on=["season", "week", "key"]); O["b"] = O.p_form + .5 * O.rhat.fillna(0)
    print(y, "overlap rows", len(O), "games", O.gid.nunique(), {c: round(wg(O, c)[0], 3) for c in ("p_form", "ss", "b") if O[c].notna().all()},
          "avg(p_form,ss)", round(wg(O.assign(av=(O.p_form + O.ss) / 2), "av")[0], 3))

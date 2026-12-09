"""RM41: ownership calibration on the SaberSim archive (main-slate Millionaires 2024 wk1 - 2026 wk14).
Pre-lock SaberSim proj_own_mme vs actual_own_milly (the Milly's real %drafted). Fit on 2024: per-position power law
own' = c_pos * proj^k_pos renormalised per slate & position slot total (sum over the slate stays 900%); hold out 2025-26.
Metrics: MAE, corr, log-ratio sd, calibration by projected-own bucket. Also our builder's own model (2026 pools, weeks 3-13)
vs SaberSim vs actual on the same players (name match)."""
import os, sys, re, glob, pickle, numpy as np, pandas as pd
from scipy.optimize import minimize
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); import paths  # noqa
SS = f"{B}/fields/sabersim/nfl"
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main")].sort_values("entries").groupby("date").tail(1)
rows = []
for r in mi.itertuples():
    f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    p = pd.read_csv(f); p = p[p.proj.notna() & p.proj_own_mme.notna()].copy(); p["date"] = r.date; p["season"] = int(r.date[:4]) if int(r.date[5:7]) >= 8 else int(r.date[:4]) - 1
    p["entries"] = r.entries; rows.append(p)
D = pd.concat(rows); D["pos"] = D.pos.str.split("/").str[0]
print(f"slates {D.date.nunique()} (2024 {D[D.season==2024].date.nunique()}, 2025 {D[D.season==2025].date.nunique()}, 2026 {D[D.season==2026].date.nunique()}), player rows {len(D)}")
POS = ["QB", "RB", "WR", "TE", "DST"]
def transform(d, k):
    out = d.proj_own_mme.copy()
    for pos in POS:
        m = d.pos == pos
        x = d.loc[m, "proj_own_mme"].clip(lower=.01) ** k[POS.index(pos)]
        tot = d.loc[m].groupby("date").proj_own_mme.transform("sum"); xs = x.groupby(d.loc[m, "date"]).transform("sum")
        out[m] = x / xs * tot
    return out
def score(d, pred):
    a = d.actual_own_milly; return dict(mae=float(np.abs(pred - a).mean()), corr=float(np.corrcoef(pred, a)[0, 1]),
                                         lsd=float(np.log((pred + .5) / (a + .5)).std()), top_mae=float(np.abs(pred - a)[a >= 10].mean()))
tr = D[D.season == 2024]
obj = lambda k: np.abs(transform(tr, k) - tr.actual_own_milly).mean()
k = minimize(obj, np.ones(5), method="Nelder-Mead", options=dict(maxiter=400)).x
print("fit k (QB RB WR TE DST):", np.round(k, 2))
for y in (2024, 2025, 2026):
    d = D[D.season == y]; s0 = score(d, d.proj_own_mme); s1 = score(d, transform(d, k))
    print(f"{y}: raw SS  mae {s0['mae']:.2f} corr {s0['corr']:.3f} logsd {s0['lsd']:.3f} mae(own>=10) {s0['top_mae']:.2f} | calibrated mae {s1['mae']:.2f} corr {s1['corr']:.3f} logsd {s1['lsd']:.3f} mae(own>=10) {s1['top_mae']:.2f}")
ho = D[D.season >= 2025]; pc = transform(ho, k)
print("hold-out calibration by SS projected own:")
for lo, hi in ((0, 1), (1, 3), (3, 6), (6, 10), (10, 20), (20, 100)):
    m = (ho.proj_own_mme >= lo) & (ho.proj_own_mme < hi)
    print(f"  {lo:>2}-{hi:<3} n {m.sum():5d} SS {ho.proj_own_mme[m].mean():5.2f} cal {pc[m].mean():5.2f} actual {ho.actual_own_milly[m].mean():5.2f}")
# our builder's ownership model vs SS, 2026 pools
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
C = paths.cache("weekly"); d26 = D[D.season == 2026].copy(); d26["k"] = d26.name.map(nm)
dates = sorted(d26.date.unique()); cmp = []
for W in range(3, 14):
    f = f"{C}/pool_{W}_7.pkl"
    if not os.path.exists(f): continue
    P = pickle.load(open(f, "rb"))["players"]
    # map week -> date: 2026 week 1 Sunday is the first 2026 main date
    if W - 1 >= len(dates): continue
    dd = d26[d26.date == dates[W - 1]]; mp = {(r.k): r for r in dd.itertuples()}
    for p in P.values():
        key = nm(p["name"]) if p["pos"] != "DST" else None
        r = mp.get(key) if key else next((x for x in dd.itertuples() if x.pos == "DST" and x.team == p["team"]), None)
        if r is not None and p.get("own") is not None: cmp.append((W, p["own"], r.proj_own_mme, r.actual_own_milly, p["pos"]))
X = pd.DataFrame(cmp, columns=["week", "ours", "ss", "act", "pos"])
print(f"\n2026 pools matched {len(X)} player-weeks, weeks {sorted(X.week.unique())} (date check: week 3 -> {dates[2] if len(dates) > 2 else '?'})")
for c in ("ours", "ss"):
    print(f"  {c:4s} mae {np.abs(X[c] - X.act).mean():.2f} corr {np.corrcoef(X[c], X.act)[0,1]:.3f} logsd {np.log((X[c]+.5)/(X.act+.5)).std():.3f}  mean {X[c].mean():.2f} vs act {X.act.mean():.2f}")
pickle.dump(dict(k=k, POS=POS), open(f"{B}/roadmap/rm41_k.pkl", "wb"))

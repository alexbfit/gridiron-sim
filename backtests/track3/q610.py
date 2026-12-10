"""Q610 (researcher, GT): does the field under-own share-volatile roles relative to their presence in real top-0.1% lineups?
32 real Milly fields 2024-25 (T3-75 labs + ssload field cache). Per player-slate: field own = share of field lineups with him; top presence =
share of the top-0.1% lineups (by real points) with him; projection = lab props mean. Share volatility (as-of): sd over his last 8 games
(same season, >= 3 games) of carry share (RB: carries / team carries) or target share (WR/TE), nflverse weekly stats. Buckets: volatility
terciles within position, cut on 2024. Edge ratio per cell = sum(top presence) / sum(field own) at equal projection: computed inside
position x projection-tercile strata and averaged with own weights. Fit 2024, hold out 2025; slate bootstrap 90% CI."""
import os, sys, glob, pickle, re, datetime as dt, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nk = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower()))
W1 = {2024: dt.date(2024, 9, 8), 2025: dt.date(2025, 9, 7)}
PS = {y: pd.read_csv(f"{B}/cache/ps{y}w.csv", low_memory=False) for y in (2024, 2025)}
SH = {}
for y, d in PS.items():
    d = d[d.season_type == "REG"].copy(); d["nk"] = d.player_display_name.map(nk)
    tc = d.groupby(["game_id", "team"]).carries.transform("sum"); d["csh"] = d.carries / tc.replace(0, np.nan); d["tsh"] = d.target_share
    SH[y] = d[["nk", "team", "week", "position", "csh", "tsh"]]
rows = []
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    l = pickle.load(open(f, "rb")); cid = l["cid"]; date = pd.Timestamp(l["date"]).date(); yr = date.year if date.month > 3 else date.year - 1
    wk = (date - W1[yr]).days // 7 + 1; z = pickle.load(open(f"{B}/cache/sabersim/field_{cid}.pkl", "rb")); Pf, pts = z["P"], np.asarray(z["pts"])
    n01 = max(int(.001 * len(pts)), 1); top = np.argsort(-pts)[:n01]
    cnt = np.bincount(Pf.ravel(), minlength=len(z["pl"])); tc = np.bincount(Pf[top].ravel(), minlength=len(z["pl"]))
    S = SH[yr]; S = S[(S.week < wk) & (S.week >= wk - 12)]
    for i, p in l["P"].items():
        if p["pos"] not in ("RB", "WR", "TE") or i >= len(cnt): continue
        if nk(z["pl"][i]["name"]) != nk(p["name"]): continue
        h = S[(S.nk == nk(p["name"]))].sort_values("week").tail(8); col = "csh" if p["pos"] == "RB" else "tsh"; v = h[col].dropna()
        rows.append(dict(yr=yr, cid=cid, date=str(date), pos=p["pos"], name=p["name"], proj=float(np.mean(l["X"][i]["props"])), own=cnt[i] / len(pts), top=tc[i] / n01,
                         vol=float(v.std(ddof=1)) if len(v) >= 3 else np.nan, sh=float(v.mean()) if len(v) >= 3 else np.nan))
D = pd.DataFrame(rows); D = D[D.vol.notna() & (D.proj >= 3)]; D.to_pickle("/home/user/q610.pkl")
cut = {p: np.quantile(D[(D.yr == 2024) & (D.pos == p)].vol, [1 / 3, 2 / 3]) for p in ("RB", "WR", "TE")}
D["vb"] = [int(np.searchsorted(cut[p], v)) for p, v in zip(D.pos, D.vol)]
D["pb"] = D.groupby(["yr", "pos"]).proj.transform(lambda x: pd.qcut(x.rank(method="first"), 3, labels=False))
def ratio(g):   # own-weighted average over projection strata of top / own, by volatility bucket, relative to the stratum's overall ratio
    out = {}
    for vb in range(3):
        num = den = 0.0
        for _, s in g.groupby(["pos", "pb"]):
            base = s.top.sum() / max(s.own.sum(), 1e-9); x = s[s.vb == vb]
            if len(x) and base > 0: num += x.top.sum() / base; den += x.own.sum()
        out[vb] = num / den if den else np.nan
    return out
rng = np.random.default_rng(0)
print("n", len(D), D.groupby(["yr", "pos"]).size().to_dict(), "vol cuts (2024):", {k: np.round(v, 3).tolist() for k, v in cut.items()})
for sub, g in (("2024", D[D.yr == 2024]), ("2025", D[D.yr == 2025]), ("2025 RB", D[(D.yr == 2025) & (D.pos == "RB")]), ("2025 WR", D[(D.yr == 2025) & (D.pos == "WR")]), ("2025 TE", D[(D.yr == 2025) & (D.pos == "TE")]),
               ("2024 RB", D[(D.yr == 2024) & (D.pos == "RB")]), ("2024 WR", D[(D.yr == 2024) & (D.pos == "WR")]), ("2024 TE", D[(D.yr == 2024) & (D.pos == "TE")])):
    r = ratio(g); cids = g.cid.unique(); bs = []
    for _ in range(500):
        smp = pd.concat([g[g.cid == c] for c in rng.choice(cids, len(cids))]); bs.append(ratio(smp))
    print(f"{sub:8s} n {len(g):5d} " + "  ".join(f"vol T{vb + 1}: {r[vb]:.2f} [{np.nanpercentile([b[vb] for b in bs], 5):.2f},{np.nanpercentile([b[vb] for b in bs], 95):.2f}]" for vb in range(3)))

"""RM44b: the RM44 H2 per-position ownership coefficients applied to OUR 2026 builder blend (pool proj, weeks 3-13), vs our live
own and SaberSim pre-lock, against the real Milly %drafted (name-matched as in RM41)."""
import os, sys, re, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); import paths  # noqa
SS = f"{B}/fields/sabersim/nfl"; C = paths.cache("weekly")
H2 = pickle.load(open(f"{B}/roadmap/rm44_models.pkl", "rb"))["H2 refit"][0]; SLOTS = {"QB": 1, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1}
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main") & mi.date.str.startswith("2026")].sort_values("entries").groupby("date").tail(1).sort_values("date")
dates = list(mi.date); out = []
for W in range(3, 14):
    if W - 1 >= len(dates): continue
    r = mi[mi.date == dates[W - 1]].iloc[0]; f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    s = pd.read_csv(f); s["k"] = [nm(x) if p != "DST" else "dst" + t for x, p, t in zip(s.name, s.pos, s.team)]; S = s.set_index("k")
    P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    pl = [dict(id=i, pos=p["pos"], props=(p.get("props") or 0), proj=p["proj"], sal=p["salary"], own=p.get("own"), k=(nm(p["name"]) if p["pos"] != "DST" else "dst" + p["team"])) for i, p in P.items() if p["proj"] and p["proj"] > 0 and p["status"] not in ("OUT", "IR", "D")]
    for pos, sl in SLOTS.items():
        g = [x for x in pl if x["pos"] == pos]
        if not g: continue
        v = np.array([x["proj"] / (x["sal"] / 1000) for x in g]); pr = np.array([x["proj"] for x in g]); z = lambda a: (a - a.mean()) / (a.std() or 1)
        e = np.exp(H2[pos][0] * z(v) + H2[pos][1] * z(pr)); o2 = np.minimum(60, 100 * sl * e / e.sum())
        for x, o in zip(g, o2):
            if x["k"] in S.index:
                row = S.loc[x["k"]]; row = row.iloc[0] if isinstance(row, pd.DataFrame) else row
                out.append((W, pos, x["own"] or 0, o, x["props"], row.proj_own_mme if row.proj_own_mme == row.proj_own_mme else 0, row.actual_own_milly, x["proj"], row.proj if row.proj == row.proj else 0, x["sal"]))
X = pd.DataFrame(out, columns=["week", "pos", "live", "h2", "props", "ss", "act", "ourproj", "ssproj", "sal"])
for (w, pos), g in X.groupby(["week", "pos"]):
    v = g.ssproj / (g.sal / 1000); pr = g.ssproj; z = lambda a: (a - a.mean()) / (a.std() or 1)
    e = np.exp(H2[pos][0] * z(v) + H2[pos][1] * z(pr)); X.loc[g.index, "h2ss"] = np.minimum(60, 100 * SLOTS[pos] * e / e.sum())
RF = {"QB": [0.28, 0.48], "RB": [1.6, 0.49], "WR": [1.34, 0.47], "TE": [1.35, 0.25], "DST": list(H2["DST"])}
for (w, pos), g in X.groupby(["week", "pos"]):
    pp = g.props.where(g.props > 0, g.ourproj)
    v = pp / (g.sal / 1000); z = lambda a: (a - a.mean()) / (a.std() or 1)
    e = np.exp(RF[pos][0] * z(v) + RF[pos][1] * z(pp)); X.loc[g.index, "h2props"] = np.minimum(60, 100 * SLOTS[pos] * e / e.sum())
print(f"props coverage (props > 0) among real own >= 2%: {(X[X.act >= 2].props > 0).mean():.3f}")
print(f"corr(our proj, SS proj) {np.corrcoef(X.ourproj, X.ssproj)[0,1]:.3f}; mean |diff| {np.abs(X.ourproj - X.ssproj).mean():.2f}"); print(f"matched {len(X)} player-weeks, weeks {X.week.nunique()}")
for c in ("live", "h2", "h2props", "h2ss", "ss"):
    print(f"  {c:4s} mae {np.abs(X[c]-X.act).mean():.2f} corr {np.corrcoef(X[c], X.act)[0,1]:.3f}  " + " ".join(f"{p} {np.abs(X[c]-X.act)[X.pos==p].mean():.2f}" for p in SLOTS))

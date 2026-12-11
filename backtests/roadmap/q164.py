"""Q164: fallback mean for skill players WITHOUT props. RM45's 2024-25 Milly slates (SaberSim player files + props_hist 7am).
Candidates for the no-props players: min = slate-position min props (RM45 fill); sal = salary-implied (per-position linear fit of
actual on salary, fit on 2024 no-props players); ss = SaberSim projection (stand-in for a full model projection); sal_pp = per-slate
salary->props fit on that slate's covered players (no outcome fitting). Metrics on 2025 (and 2024): corr, MAE, and upper-tail
coverage = mean within-slate percentile of the fallback among no-props players who scored 15+ (higher = booms rated higher)."""
import os, numpy as np, pandas as pd
src = open("backtests/roadmap/rm45.py").read(); exec(src[:src.index("PP = {")])
PP = {**props(2024), **props(2025)}
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main")].sort_values("entries").groupby("date").tail(1)
rows = []
for r in mi.itertuples():
    y = int(r.date[:4]) if int(r.date[5:7]) >= 8 else int(r.date[:4]) - 1
    if y not in (2024, 2025): continue
    f = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"
    if not os.path.exists(f): continue
    p = pd.read_csv(f); p = p[p.proj.notna() & p.pos.notna() & (p.proj > 0)].copy(); p["pos"] = p.pos.astype(str).str.split("/").str[0]; p = p[p.pos.isin(["RB", "WR", "TE"])]
    p["pp"] = [PP.get((r.date, nm(n)), np.nan) for n in p.name]
    if p.pp.notna().mean() < .2: continue
    p["date"] = r.date; p["season"] = y; rows.append(p)
D = pd.concat(rows, ignore_index=True); D = D[D.actual.notna()]
D["min"] = D.pp.fillna(D.groupby(["date", "pos"]).pp.transform("min"))
for (dt, pos), g in D.groupby(["date", "pos"]):
    c = g[g.pp.notna()]
    if len(c) >= 3: b = np.polyfit(c.salary, c.pp, 1); D.loc[g.index, "sal_pp"] = np.maximum(np.polyval(b, g.salary), 0)
N = D[D.pp.isna()].copy(); tr = N[N.season == 2024]
for pos, g in tr.groupby("pos"):
    b = np.polyfit(g.salary, g.actual, 1); N.loc[N.pos == pos, "sal"] = np.maximum(np.polyval(b, N.loc[N.pos == pos, "salary"]), 0)
N["ss"] = N.proj
print(f"no-props skill players: {len(N)} ({len(N)/len(D):.0%} of skill players); share of 15+ games {(N.actual >= 15).mean():.3f}; owned 2%+ share {(N.actual_own_milly >= 2).mean():.3f}")
for y in (2024, 2025):
    d = N[N.season == y]; line = [f"{y} (n {len(d)}, booms {(d.actual >= 15).sum()}):"]
    for c in ("min", "sal_pp", "sal", "ss"):
        pct = d.groupby(["date", "pos"])[c].rank(pct=True); line.append(f"{c} corr {np.corrcoef(d[c].fillna(0), d.actual)[0,1]:.3f} MAE {np.abs(d[c].fillna(0) - d.actual).mean():.2f} boom-pct {pct[d.actual >= 15].mean():.3f}")
    print(" | ".join(line))

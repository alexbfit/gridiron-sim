"""RM47 (Q173): props-input ownership when props cover only part of the slate. Reuses RM45's data and per-position softmax.
Coefficients come from the full-coverage 2024 fit (what we'd ship). On both seasons, props are masked for a share of the
players that have them (random, or lowest-salary first = how real coverage gaps look), then filled:
  min  = the slate-position minimum props value (RM45's fill; ~ what the 2026 pools did),
  sal  = salary-implied props from a per-slate-position linear fit on the covered players,
  ss   = SaberSim projection rescaled to the props scale (oracle-ish stand-in for 'our own projection' as the fill).
Metric: corr / MAE vs actual Milly ownership (skill positions), vs full-coverage props and SaberSim's own."""
import os, sys, numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rm45.py")).read(); exec(src[:src.index("tr = D[D.season == 2024]")])
W = fit(D[D.season == 2024], "pp")
D["pp_raw"] = [PP.get((d, nm(n)), np.nan) for d, n in zip(D.date, D.name)]
def build(d, mask, how):
    d = d.copy(); pp = d.pp_raw.where(~mask)
    if how == "min": pp = pp.fillna(pp.groupby([d.date, d.pos]).transform("min")).fillna(0)
    elif how == "sal":
        out = pp.copy()
        for (_, _), g in d.groupby(["date", "pos"]):
            c = g.index[pp[g.index].notna()]; m = g.index[pp[g.index].isna()]
            if len(c) >= 3 and len(m):
                b = np.polyfit(d.salary[c], pp[c], 1); out[m] = np.maximum(np.polyval(b, d.salary[m]), pp[c].min() * .5)
            elif len(m): out[m] = pp[c].min() if len(c) else 0
        pp = out.fillna(0)
    elif how == "ss":
        r = (pp / d.proj).groupby([d.date, d.pos]).transform("median"); pp = pp.fillna(d.proj * r.fillna(1)).fillna(0)
    d["pp"] = pp
    d["zv_pp"] = d.groupby(["date", "pos"]).apply(lambda g: z(g.pp / (g.salary / 1000))).reset_index(level=[0, 1], drop=True); d["zp_pp"] = d.groupby(["date", "pos"]).pp.transform(z)
    return pred(d, W, "pp")
rng = np.random.default_rng(7); has = D.pp_raw.notna()
for y in (2024, 2025):
    d = D[D.season == y]; a = d.actual_own_milly; h = has[d.index]
    base = build(d, pd.Series(False, index=d.index), "min"); ss = d.proj_own_mme.fillna(0)
    print(f"{y}: full props corr {np.corrcoef(base, a)[0,1]:.3f} mae {np.abs(base-a).mean():.2f} | SS own corr {np.corrcoef(ss, a)[0,1]:.3f} mae {np.abs(ss-a).mean():.2f}", flush=True)
    for share in (.1, .2, .3):
        for kind in ("random", "lowsal"):
            if kind == "random": mask = h & (rng.random(len(d)) < share)
            else: mask = h & (d.groupby(["date", "pos"]).salary.rank(pct=True) <= share * 1.6)   # low-salary end, ~share of covered
            line = [f"  mask {share:.0%} {kind:6} (masked {mask[h].mean():.0%}, own share {a[mask].sum()/a.sum():.0%})"]
            for how in ("min", "sal", "ss"):
                p = build(d, mask, how); line.append(f"{how} {np.corrcoef(p, a)[0,1]:.3f}/{np.abs(p-a).mean():.2f}")
            print(" | ".join(line), flush=True)

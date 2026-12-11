"""RM47b (Q173 on 2026): RM44b's matched 2026 player-weeks; props-input ownership with (a) our blend as the fill (RM44b h2props),
(b) our blend rescaled to the props scale, (c) b + drop players SaberSim projects 0 (out / inactive), (d) SS projection input with the same drop."""
import os, numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rm44b.py")).read(); exec(src[:src.index('print(f"props coverage')])
z = lambda a: (a - a.mean()) / (a.std() or 1)
def own(g, pp, pos):
    v = pp / (g.sal / 1000); e = np.exp(RF[pos][0] * z(v) + RF[pos][1] * z(pp)); return np.minimum(60, 100 * SLOTS[pos] * e / e.sum())
X["sout"] = X.ssproj <= 0
for (w, pos), g in X.groupby(["week", "pos"]):
    has = g.props > 0; r = (g.props[has] / g.ourproj[has]).median() if has.sum() >= 3 else 1.0
    pp = g.props.where(has, g.ourproj * r); X.loc[g.index, "fill_scaled"] = own(g, pp, pos)
    k = g[~g["sout"]]
    if len(k):
        hk = k.props > 0; X.loc[k.index, "scaled_drop"] = own(k, k.props.where(hk, k.ourproj * r), pos); X.loc[k.index, "ss_drop"] = own(k, k.ssproj, pos)
        X.loc[k.index, "blend_drop"] = own(k, k.ourproj, pos)
X[["scaled_drop", "ss_drop", "blend_drop"]] = X[["scaled_drop", "ss_drop", "blend_drop"]].fillna(0)
print(f"matched {len(X)} player-weeks; SS-out (proj 0) {X["sout"].mean():.1%} holding {X.act[X["sout"]].sum()/X.act.sum():.1%} of real own; props cover {(X[X.act>=2].props>0).mean():.0%} of own>=2%")
for c in ("live", "h2props", "fill_scaled", "scaled_drop", "blend_drop", "ss_drop", "h2ss", "ss"):
    print(f"  {c:12s} mae {np.abs(X[c]-X.act).mean():.2f} corr {np.corrcoef(X[c], X.act)[0,1]:.3f}")

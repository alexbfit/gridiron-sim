"""Q585: can pre-lock features pick the Sundays where q4 beats g1.0? Per slate: mean over seeds/sets of (q4 - g1.0) real gap (lab q563.pkl,
2026 q563e.pkl) + q582 features + g1.0's QB count and the pool's sim spread. Rule = one feature and a threshold (switch to q4 above / below it), fit on 2024
by total gain, scored on 2025 and 2026 vs g1.0 alone."""
import numpy as np, pandas as pd
f = pd.read_pickle("/home/user/q182/q582.pkl")
lab = pd.read_pickle("/home/user/q182/q563.pkl"); lab["slate"] = lab.date.str[:10]
l26 = pd.read_pickle("/home/user/q182/q563e.pkl"); l26["slate"] = "wk" + l26.wk.astype(str)
def per(df, extra):
    p = df.pivot_table(index="slate", columns="arm", values="g10", aggfunc="mean"); out = pd.DataFrame({"d": p["q4"] - p["g1.0"]})
    if extra: out["nqb_g"] = df[df.arm == "g1.0"].groupby("slate").nqb.mean()
    return out
D = pd.concat([per(lab, True), per(l26, False)]).join(f.set_index("slate"), how="inner")
D["spread"] = D.p99 - D.emax; D["ratio"] = D.emax / D.poolmax
feats = ["emax", "poolmax", "maxtot", "meantot", "ngames", "n", "spread", "ratio"] + (["nqb_g"] if D.nqb_g.notna().any() else [])
print(D[["yr", "d"] + feats].round(2).to_string())
tr = D[D.yr == "2024"]; best = None
for c in feats:
    if tr[c].isna().all(): continue
    for th in np.unique(tr[c].dropna()):
        for side in (1, -1):
            sw = side * (tr[c] - th) >= 0; g = tr.d[sw].sum()
            if best is None or g > best[0]: best = (g, c, th, side)
g, c, th, side = best; print(f"fit 2024: switch to q4 when {c} {'>=' if side > 0 else '<='} {th:.2f}; in-sample gain {g / len(tr):+.2f} per slate")
for yr in ("2025", "2026"):
    te = D[D.yr == yr]
    if te[c].isna().all(): print(yr, "feature missing"); continue
    sw = side * (te[c] - th) >= 0; gain = te.d.where(sw, 0)
    print(f"{yr}: switched {sw.sum()}/{len(te)} slates, gain vs g1.0 alone {gain.mean():+.2f} per slate (t {gain.mean() / (gain.std() / np.sqrt(len(gain)) + 1e-9):.1f}); always-q4 {te.d.mean():+.2f}")
for c2 in feats:
    print(c2, "corr with q4-g1.0 by year:", {y: round(float(np.corrcoef(h[c2], h.d)[0, 1]), 2) for y, h in D.groupby("yr") if h[c2].notna().all() and h[c2].std() > 0})

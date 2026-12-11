"""QF1 summary: arm means and paired week-level diffs vs base (weeks = units, seeds averaged), plus the re-draw control
(oldq vs base on seed 7, and seed-to-seed spread of base)."""
import os, sys, pickle, glob, numpy as np, pandas as pd
D = pd.DataFrame([x for f in sorted(glob.glob("/home/user/lab/qf1w/*.pkl")) for x in pickle.load(open(f, "rb"))])
D["sep"] = D["sep"].astype(float); D["auc"] = D["auc"].astype(float)
cols = ["brier0", "merr", "mae", "sep", "auc", "k50_01", "k50_1", "e20_01", "e20_1", "e20_pct", "k50_pct", "d_in50"]
print("weeks", sorted(D.W.unique()))
print(D.groupby("arm")[cols].mean().round(3).to_string())
print("\nper-seed sep / e20_pct / k50_1:")
print(D.groupby(["arm", "seed"])[["sep", "auc", "e20_pct", "k50_1", "e20_1"]].mean().round(3).to_string())
def paired(a, b, sub=None):
    X = D if sub is None else D[D.seed == sub]
    G = X.groupby(["W", "arm"])[cols].mean()
    out = {}
    for c in cols:
        try: d = (G.xs(a, level="arm")[c] - G.xs(b, level="arm")[c]).dropna()
        except KeyError: continue
        if len(d) > 2: out[c] = f"{d.mean():+.4f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, up {int((d > 0).sum())}/{len(d)})"
    return out
for a in ("base_pfix", "qnew", "qnew_pfix", "qrole_pfix"):
    print(f"\n{a} - base:"); [print(f"  {k}: {v}") for k, v in paired(a, "base").items()]
print("\nqnew_pfix - base_pfix:"); [print(f"  {k}: {v}") for k, v in paired("qnew_pfix", "base_pfix").items()]
print("\nRE-DRAW control oldq - base (seed 7 only):"); [print(f"  {k}: {v}") for k, v in paired("oldq", "base", "s7").items()]
print("\nqnew_pfix - base, by seed:")
for s in ("s7", "s11", "s13"): print(" ", s, {k: v for k, v in paired("qnew_pfix", "base", s).items() if k in ("sep", "auc", "e20_pct", "k50_1", "e20_1")})

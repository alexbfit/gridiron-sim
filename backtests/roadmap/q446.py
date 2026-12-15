"""Q446: $ per Sunday per room type by projection means (ss / props / 50-50 mx), t3x4+8, pooled over 3 ranking-draw sets x seeds 7/11/13 (q443 + q443_mx), 2024-25.
Per date: mean $ profit per $60 room over draws/seeds/rooms. Bootstrap dates (10k) for 90% CIs; SS minus props / mx paired by date. Plan: 3 main rooms + 1 Sun-Mon room."""
import numpy as np, pandas as pd
df = pd.concat([pd.read_pickle("/home/user/q182/q443.pkl"), pd.read_pickle("/home/user/q182/q443_mx.pkl")]); df = df[df.yr.isin(["2024", "2025"]) & (df.plan == "t3x4+8")]
df["pr"] = df.prize - df.cost; rng = np.random.default_rng(446)
T = df.groupby(["kind", "means", "date"]).pr.mean().unstack("means")  # $ per room per date
def ci(v, B=10000):
    v = np.asarray(v); b = v[rng.integers(len(v), size=(B, len(v)))].mean(1); return v.mean(), np.quantile(b, .05), np.quantile(b, .95)
out = {}
for k in ("main", "sunmon", "early"):
    t = T.loc[k]; s = f"{k:6} ({len(t)} slates): "
    for mn in ("ss", "mx", "props"): m, lo, hi = ci(t[mn]); out[(k, mn)] = t[mn]; s += f"{mn} ${m:+.1f}/room [{lo:+.1f}, {hi:+.1f}]  "
    for mn in ("mx", "props"): m, lo, hi = ci(t["ss"] - t[mn]); s += f"| ss-{mn} ${m:+.1f} [{lo:+.1f}, {hi:+.1f}] "
    print(s)
# Sunday plan: 3 main + 1 Sun-Mon; bootstrap main dates and Sun-Mon dates independently
for mn in ("ss", "mx", "props"):
    a = out[("main", mn)].values; b = out[("sunmon", mn)].values
    bs = 3 * a[rng.integers(len(a), size=(10000, len(a)))].mean(1) + b[rng.integers(len(b), size=(10000, len(b)))].mean(1)
    print(f"plan 3 main + Sun-Mon, {mn}: ${3*a.mean()+b.mean():+.0f}/Sunday [{np.quantile(bs,.05):+.0f}, {np.quantile(bs,.95):+.0f}]")
for mn in ("mx", "props"):
    a = (out[("main", "ss")] - out[("main", mn)]).values; b = (out[("sunmon", "ss")] - out[("sunmon", mn)]).values
    bs = 3 * a[rng.integers(len(a), size=(10000, len(a)))].mean(1) + b[rng.integers(len(b), size=(10000, len(b)))].mean(1)
    print(f"SS value vs {mn}, 3 main + Sun-Mon: ${3*a.mean()+b.mean():+.0f}/Sunday [{np.quantile(bs,.05):+.0f}, {np.quantile(bs,.95):+.0f}], P(>0) {np.mean(bs>0):.2f}")

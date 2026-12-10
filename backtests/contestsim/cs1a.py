"""CS1 analysis: arms paired vs k3 (same slate, seed, draw set), by year; re-draw control; calibration of predicted odds for the entered 20."""
import sys, numpy as np, pandas as pd
x = pd.read_pickle(sys.argv[1] if len(sys.argv) > 1 else "/home/user/cs/cs1.pkl"); MINN = int(sys.argv[2]) if len(sys.argv) > 2 else 0
x = x[x.n >= MINN]; M = ["gap", "top01", "top1", "prize", "mp"]
print(f"slates {x.cid.nunique()} (2024 {x[x.yr=='2024'].cid.nunique()}, 2025 {x[x.yr=='2025'].cid.nunique()}), N >= {MINN}")
k = x[x.arm == "k3"].set_index(["cid", "seed", "draw"])
def tt(v): v = np.asarray(v, float); return v.mean() / (v.std(ddof=1) / np.sqrt(len(v)) + 1e-12)
print("arm            | " + " | ".join(f"{m:>18}" for m in M) + " |  (pooled d, t; then 2024/2025 d)")
for arm in sorted(set(x.arm) - {"k3"}):
    a = x[x.arm == arm].set_index(["cid", "seed", "draw"]); j = a.index.intersection(k.index); out = []
    for m in M:
        dd = (a.loc[j, m] - k.loc[j, m]); yr = a.loc[j, "yr"]
        out.append(f"{dd.mean():+7.2f} t{tt(dd):+4.1f} {dd[yr=='2024'].mean():+5.1f}/{dd[yr=='2025'].mean():+5.1f}")
    print(f"{arm:14} | " + " | ".join(out))
print("\nlevels (mean per room):"); print(x.groupby(["arm", "yr"])[M].mean().unstack().round(3).to_string())
# re-draw control: k3 picked on t2 / t3 vs t1, same slate and seed
print("\nre-draw control (k3 on another 10k set vs t1):")
kk = x[x.arm == "k3"].set_index(["cid", "seed", "draw"])
for dn in ("t2", "t3"):
    a = kk.xs(dn, level="draw"); b = kk.xs("t1", level="draw"); j = a.index.intersection(b.index)
    print(dn, " ".join(f"{m} {(a.loc[j,m]-b.loc[j,m]).mean():+.2f} t{tt(a.loc[j,m]-b.loc[j,m]):+.1f}" for m in M))
# calibration of the entered 20's predicted odds (k3 picks), summed over rooms
print("\ncalibration (k3 entered 20, sums over slate-seed-draws; predicted vs real):")
c = x[x.arm == "k3"]
for fm in ("fit", "real"):
    for a_ in sorted({float(s.split("_")[-1]) for s in x.columns if s.startswith("pr_p10_")}):
        col = lambda s: f"pr_{s}_{fm}_{a_}"
        if col("p10") not in c: continue
        for yr in ("2024", "2025"):
            cy = c[c.yr == yr]; nr = len(cy)
            print(f"{fm:4} a{a_:.1f} {yr} rooms {nr}: top1% pred {cy[col('p1pct')].sum():7.1f} real {cy.top1.sum():5d} | top0.1% pred {cy[col('p01')].sum():6.2f} real {cy.top01.sum():4d}"
                  f" | top10 pred {cy[col('p10')].sum():5.2f} real {(cy.top10).sum():3d} | 1st pred {cy[col('p1')].sum():5.3f} | E[prize] pred ${cy[col('ev')].mean():6.1f} real ${cy.prize.mean():6.1f}"
                  f" | mean pct pred {cy[col('epct')].mean()/20:.3f} real {cy.mp.mean():.3f}")

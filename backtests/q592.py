"""Q592: does PA g1.0 raise WIN odds (1st, top-10 / top-0.1% counts, $10K+) or only the best-entry floor?
Reads roadmap's rows (option 1, 12/10): /mnt/project-files/research/q592/*.pkl with keys yr, date, cid, seed, draw, arm and metrics
top10c, top100c, c01, any10k, maxprize, win, g10, bp (any subset). Per (year, with/without 2025-11-30):
  mean per slate-seed-draw of each metric per arm; paired diff vs q4 and vs k3d20 averaged within slate, 90% bootstrap CI over slates
  (2,000 resamples); re-draw control = k3d20 picked on one draw set vs another (same slate, seed): mean |diff| of the metric.
argv: [pickle ...] (default: every .pkl in the q592 folder)."""
import glob, sys
import numpy as np, pandas as pd

FILES = sys.argv[1:] or sorted(glob.glob("/mnt/project-files/research/q592/*.pkl"))
MET = ["top10c", "any_top10", "top100c", "c01", "any_top01", "any10k", "maxprize", "prize", "g10", "bp"]
rng = np.random.default_rng(592)


def boot(dd, B=2000):
    v = dd.values
    if len(v) < 3: return np.nan, np.nan
    m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)])
    return np.percentile(m, 5), np.percentile(m, 95)


for f in FILES:
    D = pd.read_pickle(f)
    if "yr" not in D: D["yr"] = D.get("year", "2026")
    if "cid" not in D: D["cid"] = D["wk"].astype(str) if "wk" in D else D["date"]
    if "draw" not in D: D["draw"] = D.get("resim", "x")
    mets = [m for m in MET if m in D]
    arms = sorted(D.arm.unique()); print(f"\n##### {f}: {len(D)} rows, slates {D.cid.nunique()}, arms {arms}, metrics {mets}")
    groups = [(str(y), D[D.yr.astype(str) == str(y)]) for y in sorted(D.yr.astype(str).unique())] + [("all", D)]
    if "date" in D and (D.date.astype(str).str.startswith("2025-11-30")).any():
        groups.append(("all w/o 2025-11-30", D[~D.date.astype(str).str.startswith("2025-11-30")]))
        groups.append(("2025 w/o 2025-11-30", D[(D.yr.astype(str) == "2025") & ~D.date.astype(str).str.startswith("2025-11-30")]))
    for nm, d in groups:
        if not len(d): continue
        print(f"== {nm}: slates {d.cid.nunique()}")
        print(d.groupby("arm")[mets].mean().round(4).to_string())
        idx = ["cid", "seed", "draw"]
        for m in mets:
            p = d.pivot_table(index=idx, columns="arm", values=m)
            line = f"  {m:9}"
            for a, b in (("g1.0", "q4"), ("g1.0", "k3d20"), ("q4", "k3d20"), ("g1.0", "t3x4+8")):
                if a in p and b in p:
                    dd = (p[a] - p[b]).groupby("cid").mean(); lo, hi = boot(dd)
                    line += f" | {a}-{b} {dd.mean():+.4f} [{lo:+.4f},{hi:+.4f}]"
            if "k3d20" in p and p.index.get_level_values("draw").nunique() > 1:
                k = p["k3d20"].unstack("draw"); c = k.columns
                line += f" | re-draw |k3 {c[0]}-{c[1]}| {np.abs(k[c[0]] - k[c[1]]).mean():.4f}"
            print(line)

"""Q513 grader on Q592's primary metric: real PA top-10 / top-100 / top-0.1% entry counts and top-0.1% $ for the q4 and t3x4+8 entered
20s, arm minus live paired on (lab, seed), averaged over 3 draw sets. Bootstrap 95% CI over slates (seeds averaged within slate), by year,
with and without 2025-11-30. Control: live seed 7 vs live seed 11. argv: pkl from q506.py (OUT env)."""
import sys, numpy as np, pandas as pd
R = pd.read_pickle(sys.argv[1]); R = R
import pickle, glob
DT = {int(pickle.load(open(f, "rb"))["cid"]): str(pickle.load(open(f, "rb"))["date"])[:10] for f in glob.glob("/home/user/t375pa/lab_*.pkl")}
R["date"] = R.cid.map(DT); M = [f"{s}{m}" for s in ("q4", "t3") for m in ("c10", "c100", "c01", "pay01", "m01", "m100")]
rng = np.random.default_rng(0)
def boot(v, B=4000):
    v = np.asarray(v); b = v[rng.integers(0, len(v), (B, len(v)))].mean(1); return v.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)
lv = R[R.arm == "live"].set_index(["cid", "seed"])
def show(name, j):
    for sub, g in (("all", j), ("2024", j[j.yr == "2024"]), ("2025", j[j.yr == "2025"]), ("all -11/30", j[j.date != "2025-11-30"])):
        g = g.groupby(level="cid").mean(numeric_only=True); out = []
        for m in M:
            v = (g[m] - g[m + "_l"]).dropna()
            if not len(v): continue
            mu, lo, hi = boot(v); f = "{:+.0f}" if "pay" in m else "{:+.3f}"
            out.append(f"{m} {f.format(mu)} [{f.format(lo)},{f.format(hi)}]")
        print(f"  {name:6s} {sub:10s} n{len(g):3d} " + "  ".join(out))
print("live base per slate:", "  ".join(f"{m} {lv[m].mean():.3f}" for m in M))
for a in [a for a in R.arm.unique() if a != "live"]:
    x = R[R.arm == a].set_index(["cid", "seed"]); j = x.join(lv[M], rsuffix="_l", how="inner"); j["date"] = x.date; show(a, j)
l7 = lv.xs(7, level="seed"); l11 = lv.xs(11, level="seed")[M].add_suffix("_l"); j = l7.join(l11, how="inner"); j.index = pd.MultiIndex.from_arrays([j.index, [0] * len(j)], names=["cid", "seed"]); show("ctrl", j)

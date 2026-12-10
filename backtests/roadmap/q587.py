"""Q587 (season phase buckets instead of slate size; same frame). Q561: g1.0 bar R by slate size. q550 run with RS 0.9-1.1 on 5 seeds (q561.pkl). Buckets by main-slate game count (<=11, 12-13, 14+).
Fit R per bucket on one year (max mean real gap to 10th), hold out on the other, vs flat R 1.0. Re-draw control: the fitted R's held-out
gain vs the spread of gains from a random R per bucket (null distribution of picking R by noise)."""
import glob, pickle, numpy as np, pandas as pd
import sys; sys.path.insert(0, "/home/user/q182")
from injtags import wk as _wk
injwk = lambda s: _wk(s)[1]
G = {}
for f in glob.glob("/home/user/t375b/labs/lab_*.pkl"):
    lab = pickle.load(open(f, "rb")); G[str(lab["cid"])] = len({p["game"] for p in lab["P"].values()})
df = pd.read_pickle("/home/user/q182/q561.pkl"); df = df[df.arm.str.startswith("g")].copy()
import datetime as _d; df["wk"] = df.date.map(lambda s: injwk(s)); df["bk"] = pd.cut(df.wk, [0, 6, 12, 99], labels=["wk1-6", "wk7-12", "wk13+"])
df["bp"] = df.get("bp", np.nan)
print(df.groupby(["yr", "bk"]).cid.nunique().unstack())
tab = df.groupby(["yr", "bk", "arm"]).g10.mean().unstack().round(2); print(tab)
rng = np.random.default_rng(561); arms = sorted(df.arm.unique())
for fit, hold in (("2024", "2025"), ("2025", "2024")):
    best = tab.loc[fit].idxmax(1); h = df[df.yr == hold]
    sel = pd.concat([h[(h.bk == b) & (h.arm == a)] for b, a in best.items()]); flat = h[h.arm == "g1.0"]
    k = ["cid", "seed", "draw"]; dd = sel.set_index(k).g10 - flat.set_index(k).g10; s = dd.groupby(level=0).mean()
    null = []
    for _ in range(2000):
        ra = {b: rng.choice(arms) for b in best.index}; sn = pd.concat([h[(h.bk == b) & (h.arm == a)] for b, a in ra.items()])
        null.append((sn.set_index(k).g10 - flat.set_index(k).g10).mean())
    print(f"fit {fit} -> hold {hold}: R per bucket {best.to_dict()}; held-out gain vs flat 1.0 {dd.mean():+.2f} (slate t {s.mean() / (s.std() / np.sqrt(len(s))):.1f}); "
          f"random-R null mean {np.mean(null):+.2f}, P(null >= fitted) {np.mean(np.array(null) >= dd.mean()):.2f}")

"""Q278: two rooms, different concentration per room. Big = largest 150K+ $3 PA room, small = median <20K $3 20-max room, $120/Sunday. 2024-26."""
import pandas as pd, numpy as np
a = pd.read_pickle("/home/user/q182/q278.pkl"); a["yr"] = a.date.str[:4]; a = a.rename(columns={"NF": "N"})
b = pd.read_pickle("/home/user/q182/q278e.pkl"); b["yr"] = "2026"; b["date"] = "W" + b.W.astype(str)
D = pd.concat([x[["yr", "date", "cid", "seed", "arm", "N", "prize", "cost"]] for x in (a, b)]); D["net"] = D.prize - D.cost
PLANS = {"live both": ("top20", "top20"), "t3x4+8 both": ("t3x4+8", "t3x4+8"), "big t3x4+8 / small r456x4+8": ("t3x4+8", "r456x4+8"),
         "big t3x4+8 / small t3x4+t12": ("t3x4+8", "t3x4+t12"), "big r456x4+8 / small t3x4+8": ("r456x4+8", "t3x4+8")}
rows = []
for (y, d, s), g in D.groupby(["yr", "date", "seed"]):
    B = g[g.N >= 150000].drop_duplicates("cid").sort_values("N"); S = g[g.N < 20000].drop_duplicates("cid").sort_values("N")
    if not len(B) or not len(S): continue
    bc, sc = B.cid.iloc[-1], S.cid.iloc[(len(S) - 1) // 2]; v = lambda c, arm: g[(g.cid == c) & (g.arm == arm)].net.sum()
    r = dict(yr=y); r.update({k: v(bc, x) + v(sc, z) for k, (x, z) in PLANS.items()}); rows.append(r)
T = pd.DataFrame(rows); rng = np.random.default_rng(6)
for k in PLANS:
    x = (T[k] - T["live both"]).values; sims = np.array([x[rng.integers(0, len(x), 18)].sum() for _ in range(20000)])
    print(f"{k:30} net/Sunday " + " ".join(f"{y} {g[k].mean():+6.1f}" for y, g in T.groupby("yr")) + f" | vs live +${x.mean():.1f}/Sunday, P(lose over 18) {np.mean(sims < 0):.2f}, sd/Sunday {T[k].std():.0f}")

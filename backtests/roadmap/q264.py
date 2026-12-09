"""Q264: t3x4+8 vs live 20 in the big $500K PA rooms (150K+) and in the two-room structure (big PA + a small $3 20-max room), 2024-26; field ties with our top 3."""
import pandas as pd, numpy as np
a = pd.read_pickle("/home/user/q182/q264.pkl"); a["yr"] = a.date.str[:4]; a = a.rename(columns={"NF": "N"})
b = pd.read_pickle("/home/user/q182/q264e.pkl"); b["yr"] = "2026"; b["date"] = "W" + b.W.astype(str)
D = pd.concat([a[["yr", "date", "cid", "seed", "arm", "N", "prize", "cost", "ties3"]], b[["yr", "date", "cid", "seed", "arm", "N", "prize", "cost", "ties3"]]]); D["net"] = D.prize - D.cost
roi = lambda g: g.prize.sum() / g.cost.sum() - 1
print("== 150K+ $3 PA rooms (big room)")
big = D[D.N >= 150000]
for y, g in big.groupby("yr"): print(f"{y}: rooms {g.cid.nunique()} live {roi(g[g.arm=='top20']):+.1%} t3x4+8 {roi(g[g.arm=='t3x4+8']):+.1%}; field entries tied with our top-3 scores per room {g[g.arm=='top20'].ties3.mean():.1f} (room size {g.N.mean()/1e3:.0f}K)")
print("\n== small rooms (<20K)")
sm = D[D.N < 20000]
for y, g in sm.groupby("yr"): print(f"{y}: rooms {g.cid.nunique()} live {roi(g[g.arm=='top20']):+.1%} t3x4+8 {roi(g[g.arm=='t3x4+8']):+.1%}; ties3 per room {g[g.arm=='top20'].ties3.mean():.2f}")
print("\n== two-room structure per Sunday x seed: big = largest 150K+ room, small = median <20K room ($120)")
rows = []
for (y, d, s), g in D.groupby(["yr", "date", "seed"]):
    B = g[g.N >= 150000].drop_duplicates("cid").sort_values("N"); S = g[g.N < 20000].drop_duplicates("cid").sort_values("N")
    if not len(B) or not len(S): continue
    bc, sc = B.cid.iloc[-1], S.cid.iloc[(len(S) - 1) // 2]; v = lambda c, arm: g[(g.cid == c) & (g.arm == arm)].net.sum()
    rows.append(dict(yr=y, live=v(bc, "top20") + v(sc, "top20"), small_only=v(bc, "top20") + v(sc, "t3x4+8"), both=v(bc, "t3x4+8") + v(sc, "t3x4+8")))
T = pd.DataFrame(rows)
for y, g in T.groupby("yr"): print(f"{y}: n {len(g)} net/Sunday live {g.live.mean():+.1f} | t3x4+8 small only {g.small_only.mean():+.1f} | both {g.both.mean():+.1f}")
rng = np.random.default_rng(4)
for c in ("small_only", "both"):
    x = (T[c] - T.live).values; s = np.array([x[rng.integers(0, len(x), 18)].sum() for _ in range(20000)])
    print(f"{c}: gain/Sunday ${x.mean():+.1f}; P(lose to live over 18 Sundays) {np.mean(s < 0):.2f}")

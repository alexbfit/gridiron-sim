"""Q219 (roadmap, GT): is Showdown efficient at the optimizer level? Real 2024 Showdown boards (sd2024, all with a slate). Each field
lineup's SaberSim projected points (CPT 1.5x; missing proj = 0). Per board: percentile of projected points; top-1% finish rate and
payout per entry by projection bucket (top 1% / 1-5% / 5-20% / 20-50% / bottom 50%). Compare our near97 150 (q190 ours) top-1% rate."""
import pickle, numpy as np, pandas as pd
Z = pickle.load(open("../cache/sabersim/sd2024.pkl", "rb")); R = []
for z in Z:
    pj = np.array([float(r["proj"]) if r["proj"] else 0.0 for r in z["ss"]]); lu = z["lu"]; N = len(lu)
    P = 1.5 * pj[lu[:, 0]] + pj[lu[:, 1:]].sum(1); rank = np.arange(N)  # lu sorted by points desc
    pts = z["pts"]; above = np.searchsorted(-pts, -pts, side="left")  # ties: rank of first equal
    t1 = above < .01 * N; pct = (-P).argsort().argsort() / N
    pay = z["pay"]; cp = np.concatenate([[0], np.cumsum(pay)]); tie = np.searchsorted(-pts, -pts, side="right") - above
    prize = (cp[above + tie] - cp[above]) / tie; fee_proxy = pay.sum() / N  # prize pool per entry (rake-free unit)
    b = pd.cut(pct, [-1e-9, .01, .05, .2, .5, 1.0], labels=["top1%", "1-5%", "5-20%", "20-50%", "bot50%"])
    for k, g in pd.DataFrame(dict(b=b, t1=t1, pr=prize / fee_proxy)).groupby("b", observed=True):
        R.append(dict(cid=z["cid"], NF=N, b=k, n=len(g), t1=g.t1.mean(), ret=g.pr.mean()))
d = pd.DataFrame(R)
out = d.groupby("b", observed=True).apply(lambda g: pd.Series(dict(boards=g.cid.nunique(), top1_rate=np.average(g.t1, weights=g.n), top1_x=np.average(g.t1, weights=g.n) / .01,
                                                                    return_per_pool_unit=np.average(g.ret, weights=g.n)))).round(3)
print(out.to_string())
for big, g in d.groupby(d.NF > 5000):
    print(f"\nboards {'>5K' if big else '<=5K'}:", g.groupby("b", observed=True).apply(lambda x: round(np.average(x.t1, weights=x.n) / .01, 2)).to_dict())
r = pickle.load(open("../cache/sabersim/q190_ours+a.pkl", "rb")); r2 = pickle.load(open("../cache/sabersim/q190_ours+b.pkl", "rb"))
for n in (150, 20):
    v = r[f"{n} b0"] + r2[f"{n} b0"]; print(f"our near97 {n}: top-1% per entry {sum(x['top1'] for x in v) / (n * len(v)):.4f} ({sum(x['top1'] for x in v) / (n * len(v)) / .01:.2f}x)")

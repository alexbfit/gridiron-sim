"""Q230 (roadmap, GT): Showdown captain crowding. Real 2024 Showdown boards (sd2024): captain's SaberSim projection rank in the game;
field share and top-1% finish rate by captain rank (1, 2, 3, 4-6, 7+). Also: is the top-projection crowding (Q219) a captain effect?
Top-1% rate of top-5% projected lineups split by captain rank 1 vs other."""
import pickle, numpy as np, pandas as pd
Z = pickle.load(open("../cache/sabersim/sd2024.pkl", "rb")); R = []
for z in Z:
    pj = np.array([float(r["proj"]) if r["proj"] else 0.0 for r in z["ss"]])
    names = [(r["name"], r["team"]) for r in z["ss"]]; best = {}
    for i, n in enumerate(names): best[n] = max(best.get(n, 0), pj[i])
    order = sorted(best, key=lambda n: -best[n]); rk = {n: r + 1 for r, n in enumerate(order)}
    lu = z["lu"]; N = len(lu); pts = z["pts"]; above = np.searchsorted(-pts, -pts, side="left")
    crk = np.array([rk[names[i]] for i in lu[:, 0]]); LP = 1.5 * pj[lu[:, 0]] + pj[lu[:, 1:]].sum(1); pct = (-LP).argsort().argsort() / N
    R.append(pd.DataFrame(dict(cid=z["cid"], crk=crk, t1=above < .01 * N, top5=pct < .05, act_rank_cpt=0)))
d = pd.concat(R); d["cb"] = pd.cut(d.crk, [0, 1, 2, 3, 6, 100], labels=["1", "2", "3", "4-6", "7+"])
t = d.groupby("cb", observed=True).agg(share=("t1", "size"), t1=("t1", "mean")); t["share"] /= len(d); t["t1x"] = t.t1 / .01
print("by captain projection rank:\n", t.round(3).to_string())
x = d[d.top5]; print("\ntop-5% projected lineups: top-1% rate x by captain rank 1 vs other:", x.groupby(x.crk == 1).t1.mean().div(.01).round(2).to_dict(), " share with rank-1 captain:", round((x.crk == 1).mean(), 3))

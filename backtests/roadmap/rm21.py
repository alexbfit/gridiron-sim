"""RM21 (Q70): sharpen the pre-lock ownership model. Pre-lock own = the replay pool's 'own' (the builder's heuristic);
real own = %Drafted from the standings (Player column). Fit log(real) = log a + b log(pre) (+ per-position b) on weeks 3-6, 8;
check on weeks 10-13: MAE, top-5 chalk recall per week, total ownership sum, and the lineup-level 'sum of log own' rank
correlation with real copies of our live 150 (real copies counted from the standings)."""
import os, sys, pickle, gzip, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/harness")
import paths, hx, lib  # noqa
import numpy as np, pandas as pd
from scipy.stats import spearmanr
C = paths.cache("weekly"); rows = []; pools = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    f = f"{C}/pool_{W}_7.pkl"; b = pickle.load(open(f, "rb")) if os.path.exists(f) else pickle.load(gzip.open(f"{os.path.dirname(C.rstrip('/'))}/../packed/weekly/pool_{W}_7.pkl.gz"))
    P = b["players"]; pools[W] = b; bn = lib.byname(P)
    d = pd.read_csv(hx.STANDINGS[W], usecols=["Player", "%Drafted"], low_memory=False).dropna()
    for nm, o in zip(d.Player, d["%Drafted"]):
        i = bn.get(str(nm).strip())
        if i and P[i]["own"] is not None: rows.append((W, i, P[i]["pos"], float(P[i]["own"]), float(str(o).rstrip("%"))))
D = pd.DataFrame(rows, columns="W id pos pre real".split()).drop_duplicates(["W", "id"])
D = D[D.pre > 0.05]; tune = D[D.W <= 8]; hold = D[D.W >= 10]
lx = lambda s: np.log(np.maximum(s, 0.1))
b, la = np.polyfit(lx(tune.pre), lx(tune.real), 1); print(f"fit: real = {np.exp(la):.2f} * pre^{b:.2f}")
pb = {p: np.polyfit(lx(g.pre), lx(g.real), 1) for p, g in tune.groupby("pos")}; print({p: (round(v[0], 2), round(np.exp(v[1]), 2)) for p, v in pb.items()})
def pred(df, how):
    if how == "old": return df.pre.values
    if how == "global": return np.exp(la) * df.pre.values ** b
    return np.array([np.exp(pb[p][1]) * x ** pb[p][0] for p, x in zip(df.pos, df.pre)])
for how in ("old", "global", "pos"):
    for lab, g in (("tune", tune), ("hold", hold)):
        pr = pred(g, how); mae = np.abs(pr - g.real).mean(); rec = []
        for W, gw in g.groupby("W"):
            pw = pred(gw, how); rec.append(len(set(gw.id.values[np.argsort(-pw)[:5]]) & set(gw.id.values[np.argsort(-gw.real.values)[:5]])) / 5)
        print(f"{how:6} {lab}: MAE {mae:.2f} | top-5 recall {np.mean(rec):.2f} | sum pred {g.assign(p=pr).groupby('W').p.sum().mean():.0f} vs real {g.groupby('W').real.sum().mean():.0f} | spearman {spearmanr(pr, g.real)[0]:.3f}")
# lineup level: does sharpened ownership predict real copies of our live 150 better?
for how in ("old", "global", "pos"):
    rs = []
    for W in (10, 11, 12, 13):
        b7 = pools[W]; P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
        cnt = collections.Counter(tuple(sorted(l)) for l, _, _ in lib.field_lineups(W, P))
        cands = [tuple(c) for c in b7["cands"] if len(c) == 9]
        sub = D[D.W == W].set_index("id"); m = dict(zip(sub.index, pred(sub, how)))
        own = lambda i: m.get(i, P[i]["own"] if how == "old" else np.exp(la) * max(P[i]["own"] or .1, .1) ** b)
        x = [sum(np.log(max(own(i), .1)) for i in c) for c in cands]; y = [cnt.get(tuple(sorted(c)), 0) for c in cands]
        rs.append(spearmanr(x, y)[0])
    print(f"{how:6} lineup log-own vs real copies (400 cands, wks 10-13) spearman {np.round(rs, 3).tolist()} mean {np.mean(rs):.3f}")

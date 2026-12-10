"""Q390 calibration: structural K/DST draw on _sc game draws. Team offense index O_t = z(sum of team's QB/RB/WR/TE draws).
TD_t ~ Poisson(l_td * exp(b * O_t)), FG_t ~ Poisson(l_fg * exp(g * O_t + h * D_opp)), K = TD_t (XP) + 3.4 * FG_t; DST_t = -d * O_opp + noise.
Then K and DST are rank-mapped onto their own _sc marginals. Prints the K-QB, K-DST and DST-oppQB rank corr per (b, g) for targets .06 / .27 / -.43 (nflverse 2020-23, q383_fit)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata, spearmanr
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_sc_2024.pkl"), "rb"))
def struct(v, b, g, h, d, rng):
    pl = v["pl"]; X = v["X"]; D = len(X); pos = np.array([p["pos"] for p in pl]); tm = np.array([p["team"] for p in pl]); T = sorted(set(tm)); Y = X.copy()
    O = {t: X[:, (tm == t) & np.isin(pos, ["QB", "RB", "WR", "TE"])].sum(1) for t in T}; O = {t: (o - o.mean()) / (o.std() + 1e-9) for t, o in O.items()}
    dstn = {t: rng.standard_normal(D) for t in T}
    DS = {t: -d * O[[u for u in T if u != t][0]] + np.sqrt(max(1 - d * d, .05)) * dstn[t] for t in T}
    for t in T:
        op = [u for u in T if u != t][0]; td = rng.poisson(2.4 * np.exp(b * O[t] - b * b / 2)); fg = rng.poisson(1.7 * np.exp(g * O[t] + h * DS[t]))
        kv = td + 3.4 * fg + 0.01 * rng.standard_normal(D)
        for j in np.where((tm == t) & (pos == "K"))[0]: Y[:, j] = np.sort(X[:, j])[np.argsort(np.argsort(kv))]
        for j in np.where((tm == t) & (pos == "DST"))[0]: Y[:, j] = np.sort(X[:, j])[np.argsort(np.argsort(DS[t]))]
    return Y
def links(Y, pl):
    pos = np.array([p["pos"] for p in pl]); tm = np.array([p["team"] for p in pl]); out = []
    for t in sorted(set(tm)):
        q = np.where((tm == t) & (pos == "QB"))[0]; k = np.where((tm == t) & (pos == "K"))[0]; ds = np.where((tm == t) & (pos == "DST"))[0]; oq = np.where((tm != t) & (pos == "QB"))[0]
        if len(q) and len(k) and len(ds) and len(oq):
            q, k, ds, oq = q[np.argmax(Y[:, q].mean(0))], k[0], ds[0], oq[np.argmax(Y[:, oq].mean(0))]
            out.append((spearmanr(Y[:, k], Y[:, q])[0], spearmanr(Y[:, k], Y[:, ds])[0], spearmanr(Y[:, ds], Y[:, oq])[0]))
    return np.array(out)
if __name__ == "__main__":
    ks = sorted(G)[:25]; rng = np.random.default_rng(1)
    print("orig", np.round(np.vstack([links(G[k]["X"], G[k]["pl"]).reshape(-1, 3) for k in ks]).mean(0), 3))
    for b, g, h, d in [(.5, -.1, .2, .6), (.5, -.05, .25, .6), (.5, -.1, .15, .6), (.5, 0, .2, .6), (.4, -.05, .2, .62)]:
        r = np.vstack([links(struct(G[k], b, g, h, d, rng), G[k]["pl"]).reshape(-1, 3) for k in ks]).mean(0)
        print((b, g, h, d), "K-QB %.2f K-DST %.2f DST-oppQB %.2f" % tuple(r))

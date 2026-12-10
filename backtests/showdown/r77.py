"""Round 77: re-correlate the real Showdown labs (12/3, 12/7) to the real 2024-25 role correlations (R76), keeping every
player's own sim distribution (rank-based Gaussian copula swap). Pairs set: QB-WR1 .39, QB-WR2+ .34, QB-TE .27, QB-own RB .06,
WR-WR .02, QB-oppQB .15, QB-opp WR/TE .09, RB-oppRB -.13; all other pairs (incl. K, DST) keep the sim's value.
Then near97 u1 / cap5 / q24 / p99, full + 4 blocks, vs the original matrix."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import stats
import replay, rules as R
from select_lab import pick
from near28 import near_multi
from r70 import q24
def recorr(X, pl):
    S, n = X.shape; U = (stats.rankdata(X, axis=0, method="ordinal") - .5) / S; Z = stats.norm.ppf(U); C0 = np.corrcoef(Z.T); C1 = C0.copy()
    rk = {}
    for j, p in enumerate(pl): rk[j] = sum(1 for k, q in enumerate(pl) if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"])
    for i in range(n):
        for j in range(n):
            if i == j: continue
            a, b = pl[i], pl[j]; ps = {a["pos"], b["pos"]}; v = None
            if a["team"] == b["team"]:
                if ps == {"QB", "WR"}: w = i if a["pos"] == "WR" else j; v = .39 if rk[w] == 0 else .34
                elif ps == {"QB", "TE"}: v = .27
                elif ps == {"QB", "RB"}: v = .06
                elif a["pos"] == b["pos"] == "WR": v = .02
            else:
                if a["pos"] == b["pos"] == "QB": v = .15
                elif "QB" in ps and ps & {"WR", "TE"}: v = .09
                elif a["pos"] == b["pos"] == "RB": v = -.13
            if v is not None: C1[i, j] = v
    C1 = (C1 + C1.T) / 2; w, V = np.linalg.eigh(C1); C1 = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(C1)); C1 /= d[:, None] * d[None, :]
    Zn = Z @ np.linalg.inv(np.linalg.cholesky(C0)).T @ np.linalg.cholesky(C1).T
    Xs = np.sort(X, 0); idx = np.clip((stats.norm.cdf(Zn) * S).astype(int), 0, S - 1)
    return np.take_along_axis(Xs, idx, 0).astype(np.float32), C0, C1
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X0 = replay.load_inputs(tag); X0 = X0[:10000]; mc = z["model_copies"]
    X1, C0, C1 = recorr(X0, pl); print(tag, "max |corr change|", np.abs(C1 - C0).max().round(3), flush=True)
    for mat, X in (("orig", X0), ("real", X1)):
        agg = {}
        for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
            nr, p99 = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); op = np.argsort(-p99)
            for k, p in (("near97", pick(on, z, None, 150, min_uniq=1)), ("cap5", pick(on, z, None, 150, min_uniq=1, mask=mc <= 5)), ("q24", q24(on, z, None)), ("cap5 q24", q24(on, z, mc <= 5)), ("p99", pick(op, z, None, 150, min_uniq=1))):
                agg.setdefault(k, []).append(int(z["rank"][p].min()))
        for k, v in agg.items(): print(tag, mat, k, v, "median", int(np.median(v)), flush=True)

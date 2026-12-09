"""Round 83: R77 plus the real kicker/DST links from R82 (K-own DST +.23, K-own QB +.06, K-own RB1 +.10, K-opp RB1 -.10, DST-opp QB -.46, DST-opp RB1/other -.28, DST-own RB1 +.04). Variant "kd" = only the K/DST links changed; "all" = R77 skill links + K/DST links.
Was Round 77: re-correlate the real Showdown labs (12/3, 12/7) to the real 2024-25 role correlations (R76), keeping every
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
def recorr(X, pl, mode='all'):
    S, n = X.shape; U = (stats.rankdata(X, axis=0, method="ordinal") - .5) / S; Z = stats.norm.ppf(U); C0 = np.corrcoef(Z.T); C1 = C0.copy()
    rk = {}
    for j, p in enumerate(pl): rk[j] = sum(1 for k, q in enumerate(pl) if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"])
    for i in range(n):
        for j in range(n):
            if i == j: continue
            a, b = pl[i], pl[j]; ps = {a["pos"], b["pos"]}; v = None
            if mode == "kdK" and "K" not in ps: continue   # Q402: kicker rows only (R175: the DST rows alone don't help)
            if ps & {"K", "DST"}:
                s_, o_ = (a, b) if a["pos"] in ("K", "DST") else (b, a); same = s_["team"] == o_["team"]; orb = o_["pos"] == "RB" and rk[j if o_ is b else i] == 0
                if s_["pos"] == "K" and o_["pos"] == "DST": v = .23 if same else None
                elif s_["pos"] == "DST" and o_["pos"] == "K": v = .23 if same else None
                elif s_["pos"] == "K": v = (.06 if o_["pos"] == "QB" else .10 if orb else None) if same else (-.10 if orb else None)
                elif s_["pos"] == "DST": v = (.04 if orb else None) if same else (-.46 if o_["pos"] == "QB" else -.28 if o_["pos"] in ("RB", "WR", "TE") and o_["pos"] != "K" else None)
                if v is not None: C1[i, j] = v
                continue
            if mode in ("kd", "kdK"): continue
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
if __name__ == "__main__":
    for tag in ("2026-12-03", "2026-12-07"):
        z = R.load(tag); pl, X0 = replay.load_inputs(tag); X0 = X0[:10000]; mc = z["model_copies"]
        X1, C0, C1 = recorr(X0, pl, "kd"); X2, _, C2 = recorr(X0, pl, "all"); print(tag, "max |corr change| kd", np.abs(C1 - C0).max().round(3), "all", np.abs(C2 - C0).max().round(3), flush=True)
        for mat, X in (("kd", X1), ("all", X2)):
            agg = {}
            for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
                nr, p99 = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); op = np.argsort(-p99)
                for k, p in (("near97", pick(on, z, None, 150, min_uniq=1)), ("cap5", pick(on, z, None, 150, min_uniq=1, mask=mc <= 5)), ("q24", q24(on, z, None)), ("cap5 q24", q24(on, z, mc <= 5)), ("p99", pick(op, z, None, 150, min_uniq=1))):
                    agg.setdefault(k, []).append(int(z["rank"][p].min()))
            for k, v in agg.items(): print(tag, mat, k, v, "median", int(np.median(v)), flush=True)

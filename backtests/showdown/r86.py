"""Round 86 (queue Q60): what are the real K/DST links worth beyond the 2 labs? argv season.
On the calibrated K/DST props set (props_synthk2, real 2024-25 outcomes, draws built with the real K/DST links), rank with
(a) the draws as built (real links) vs (b) the same draws re-linked to the live labs' K/DST links (K-own DST .03, K-own QB .25,
DST-opp QB -.35, DST-opp skill -.15, K-own RB1 0, K-opp RB1 0, DST-own RB1 0). Same marginals, only the ranking copula differs.
Rules: near97 u1 150, near97 cap5 (65K field, R75), 3 entries with distinct captains (cpt3). Grade on the real outcomes."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import stats
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
LAB = dict(kdst=.03, kqb=.25, krb=0., koprb=0., dstoqb=-.35, dstosk=-.15, dstrb=0.)
def relink(X, pl, t):
    S, n = X.shape; U = (stats.rankdata(X, axis=0, method="ordinal") - .5) / S; Z = stats.norm.ppf(U); C0 = np.corrcoef(Z.T); C1 = C0.copy()
    rk = {j: sum(1 for q in pl if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"]) for j, p in enumerate(pl)}
    for i in range(n):
        for j in range(n):
            if i == j: continue
            a, b = pl[i], pl[j]
            if not ({a["pos"], b["pos"]} & {"K", "DST"}): continue
            si, oi = (i, j) if a["pos"] in ("K", "DST") else (j, i); s_, o_ = pl[si], pl[oi]; same = s_["team"] == o_["team"]; orb = o_["pos"] == "RB" and rk[oi] == 0; v = None
            if {s_["pos"], o_["pos"]} == {"K", "DST"}: v = t["kdst"] if same else None
            elif s_["pos"] == "K": v = (t["kqb"] if o_["pos"] == "QB" else t["krb"] if orb else None) if same else (t["koprb"] if orb else None)
            elif s_["pos"] == "DST": v = (t["dstrb"] if orb else None) if same else (t["dstoqb"] if o_["pos"] == "QB" else t["dstosk"] if o_["pos"] in ("RB", "WR", "TE") else None)
            if v is not None: C1[i, j] = v
    C1 = (C1 + C1.T) / 2; w, V = np.linalg.eigh(C1); C1 = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; d = np.sqrt(np.diag(C1)); C1 /= d[:, None] * d[None, :]
    Zn = Z @ np.linalg.inv(np.linalg.cholesky(C0)).T @ np.linalg.cholesky(C1).T
    Xs = np.sort(X, 0); idx = np.clip((stats.norm.cdf(Zn) * S).astype(int), 0, S - 1)
    return np.take_along_axis(Xs, idx, 0).astype(np.float32)
SEASON = int(sys.argv[1]); NF = 65000
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); res = {}
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mc = pf * NF
    for mat, X in (("real", v["X"]), ("lab", relink(v["X"], pl, LAB))):
        nr, _ = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        c, q = set(), []
        for j in on:
            if L[j, 0] in c: continue
            c.add(L[j, 0]); q.append(int(j))
            if len(q) == 3: break
        for k, p in (("near97", pick(on, z, None, 150, min_uniq=1)), ("cap5", pick(on, z, None, 150, min_uniq=1, mask=mc <= 5)), ("cpt3", q)):
            res.setdefault((mat, k), []).append(int(ar[np.asarray(p)].min()))
    print(g, flush=True)
for (mat, k), r in res.items():
    r = np.array(r); print(f"{SEASON} {mat:4} {k:6} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} top100 {int((r <= 100).sum()):3} median {int(np.median(r))}", flush=True)

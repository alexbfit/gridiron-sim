"""Round 167 (Q372): Showdown covariance stop-or-go on the _sc set. Keep marginals, shuffle draw rows: full (none), indep (every column), team (cut opponent link), qbstack (only QB+WR/TE within team kept). near97 no cap / cap5 at 1K/5K/12K. argv: season half."""



import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from r88 import wnear
import stratlib as S
SEASON, HALF = int(sys.argv[1]), int(sys.argv[2]); CAL = len(sys.argv) > 3 and sys.argv[3] == 'cal'; NFS = (1000, 5000, 12000); CAPS = (0.5, 1, 2, 5)
T3 = __import__('json').load(open(os.path.join(paths.cache('showdown/2026-12-03'), 'payouts.json')))
def cum(NF, top=0.25):
    """Power-law payout over the top 23% with 1st = 25% of an $18.27/entry pool (the 12/3 table's 1st share and pool rate)."""
    m = int(0.23 * NF); r = np.arange(1, m + 1, dtype=float); lo, hi = 0.3, 3.0
    for _ in range(60):
        a = (lo + hi) / 2; w = r ** -a; w /= w.sum()
        lo, hi = (a, hi) if w[0] < top else (lo, a)
    PAY = np.zeros(int(NF * 1.2) + 10); PAY[:m] = w * 18.27 * NF
    return np.concatenate([[0], np.cumsum(PAY)])
CUMS = {NF: cum(NF) for NF in NFS}
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2{os.environ.get('SUF', '')}_{SEASON}.pkl"), "rb")); acc = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    X = v["X"].astype(np.float32).copy(); TR = {"RB": (1.15, 1.65), "WR": (1.025, 1.2), "TE": (1.075, 0.95), "QB": (1.0, 0.9)}
    if CAL:
        for j, p in enumerate(pl):
            if p["pos"] in TR: mm, sc = TR[p["pos"]]; m0 = X[:, j].mean(); X[:, j] = np.maximum(m0 * mm + sc * (X[:, j] - m0), 0)
        mu = X.mean(0); z["mean"] = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    pos = np.array([p["pos"] for p in pl]); nk = (pos[L] == "K").sum(1)
    tm = np.array([p["team"] for p in pl]); teams = sorted(set(tm)); R = np.random.default_rng(zlib.crc32(g.encode()) + 7); D = X.shape[0]
    def shuf(mode):
        if mode == "full": return X
        Y = X.copy()
        if mode == "indep":
            for j in range(Y.shape[1]): Y[:, j] = X[R.permutation(D), j]
        elif mode == "team":
            for t in teams[1:]: c = np.where(tm == t)[0]; Y[:, c] = X[R.permutation(D)][:, c]
        elif mode == "qbstack":
            for t in teams:
                c = np.where((tm == t) & np.isin(pos, ["QB", "WR", "TE"]))[0]; Y[:, c] = X[R.permutation(D)][:, c]
                for j in np.where((tm == t) & ~np.isin(pos, ["QB", "WR", "TE"]))[0]: Y[:, j] = X[R.permutation(D), j]
        return Y
    sets0 = {}
    for mode in ("full", "indep", "team", "qbstack"):
        nr, _ = near_multi(shuf(mode), L, fracs=(.97,)); o97 = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        sets0[mode] = o97
    for NF in NFS:
        sets = {}
        for mode, o97 in sets0.items(): sets[mode + " nocap"] = pick(o97, z, None, 150, min_uniq=1); sets[mode + " cap5"] = pick(o97, z, None, 150, min_uniq=1, mask=pf * NF <= 5)
        for s in range(3):
            cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
            for k, p in sets.items():
                Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                C = CUMS[NF]; pr = (C[np.minimum(above + tie + 1, len(C) - 1)] - C[np.minimum(above, len(C) - 1)]) / (tie + 1)
                a = acc.setdefault((k, NF), [0, 0, 0, 0, 0, 0.0, 0]); a[6] += int((above < 0.01 * NF).sum()); a[5] += float(pr.sum()); a[0] += int((above < 3).any()); a[1] += int((above == 0).any()); a[2] += 1
                a[3] += int(((above < 3) & (tie == 0)).any()); a[4] += int(((above == 0) & (tie == 0)).any())
    print(g, flush=True)
for (k, NF), a in sorted(acc.items(), key=lambda t: (t[0][1], t[0][0])):
    print(f"RES {SEASON} h{HALF} field {NF:6} {k:12} top-3 {a[0]} 1st {a[1]} SOLO top-3 {a[3]} solo 1st {a[4]} n {a[2]} prize {a[5]:.1f} top1pct {a[6]}", flush=True)

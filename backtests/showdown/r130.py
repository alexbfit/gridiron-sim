"""Round 130 (Q124): best rule for 1-3 Showdown entries in small fields, on SOLO top 3 (and solo 1st). synthk2, fitted pricing,
fields 200 / 1K (3 seeds, plus a softer field at temperature 8 instead of 4). Arms (3 entries): top3, top3 cap (field copies at
1K <= 1), script3 (R127), script3 cap, w0.5 top3, top1."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from r88 import wnear
SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); acc = {}
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
for g, v in sorted(G.items()):
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1); X = v["X"]
    def pfield(temp):
        lg = (z["mean"] - z["mean"].max()) / temp - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); return pf / pf.sum()
    pf4 = pfield(4.0); mask = pf4 * 1000 <= 1.0
    nr, _ = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    W = wnear(X, L, pf4 * 1000); ow = np.lexsort((-z["mean"], -W[.5]))
    sets = {"top1": [int(on[0])], "top3": pick(on, z, None, 3, min_uniq=1), "top3 cap": pick(on, z, None, 3, min_uniq=1, mask=mask),
            "script3": script3(X, L, z, pl), "script3 cap": script3(X, L, z, pl, mask), "w0.5 top3": pick(ow, z, None, 3, min_uniq=1)}
    for temp in (4.0, 8.0):
        pf = pf4 if temp == 4.0 else pfield(temp)
        for NF in (200, 1000):
            for s in range(3):
                cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
                for k, p in sets.items():
                    Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                    a = acc.setdefault((temp, NF, k), [0, 0, 0, 0]); a[0] += int((above < 3).any()); a[1] += int(((above < 3) & (tie == 0)).any()); a[2] += int(((above == 0) & (tie == 0)).any()); a[3] += 1
    print(g, flush=True)
for (temp, NF, k), a in sorted(acc.items()):
    print(f"{SEASON} temp {temp:.0f} field {NF:5} {k:12} top-3 {a[0] / a[3]:.4f} | SOLO top-3 {a[1] / a[3]:.4f} solo 1st {a[2] / a[3]:.4f} | per entry solo top-3 {a[1] / a[3] / (1 if k == 'top1' else 3):.4f}", flush=True)

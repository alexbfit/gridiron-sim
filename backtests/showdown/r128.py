"""Round 128: robustness of R127's script3 (3 entries, one per game script). props_synthk2big_2025 (40k draws per game), fitted
pricing, independent draw slices a (0-2k), b (2k-4k), c (4k-14k). Arms: top3 (near97 u1), script3 by team-offense margin thirds,
script3 by game-total thirds, script2+1 (best overall + best of each blowout third). P(set has a top 3) in 200 / 1K / 5K fields."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
SL = {"a": (0, 2000), "b": (2000, 4000), "c": (4000, 14000)}; NFS = (200, 1000, 5000)
def best_in(X, m, L, z, taken):
    n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
    return next(int(j) for j in o2 if int(j) not in taken)
def sels(X, z, pl):
    L = z["L"]; nr, _ = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    a, b = off(tm[0]), off(tm[1]); s = {"top3": pick(on, z, None, 3, min_uniq=1)}
    for nm, v in (("margin", a - b), ("total", a + b)):
        q = np.quantile(v, [1 / 3, 2 / 3]); out = []
        for m in (v <= q[0], (v > q[0]) & (v <= q[1]), v > q[1]): out.append(best_in(X, m, L, z, out))
        s["script3 " + nm] = out
    mg = a - b; q = np.quantile(mg, [1 / 3, 2 / 3]); out = [int(on[0])]
    for m in (mg <= q[0], mg > q[1]): out.append(best_in(X, m, L, z, out))
    s["script2+1"] = out
    return s
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2big_2025.pkl"), "rb")); acc = {}; HALF = int(sys.argv[1])
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    fields = {NF: [np.sort(np.repeat(A, np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf))))[::-1] for s in range(3)] for NF in NFS}
    for sl, (lo, hi) in SL.items():
        for k, p in sels(v["X"][lo:hi], z, pl).items():
            a = acc.setdefault((sl, k), {"n": 0})
            a["n"] += 1
            for NF in NFS:
                for fA in fields[NF]:
                    above = np.searchsorted(-fA, -A[np.asarray(p)] - 0.005, side="right"); a[NF] = a.get(NF, 0) + int((above < 3).any()) / 3
    print(g, flush=True)
for (sl, k), a in sorted(acc.items()):
    print(f"2025big half{HALF} slice {sl} {k:16} games {a['n']} | P(top-3) 200 {a[200] / a['n']:.4f} 1K {a[1000] / a['n']:.4f} 5K {a[5000] / a['n']:.4f}", flush=True)

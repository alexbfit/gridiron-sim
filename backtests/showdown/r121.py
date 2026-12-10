"""Round 121 (Q105): where Showdown top-3 is cheapest for 1-3 entries. props_synthk2, R98 fitted pricing, near97 top 1 / top 3,
fields sampled from the R75 field model at 200 / 1K / 5K / 20K / 65K entries (5 field seeds each). Per entry: P(finish top 3 of
the field, ties count as top 3), P(1st incl. ties), P(top 1%)."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
SEASON = int(sys.argv[1]); NFS = (200, 1000, 5000, 20000, 65000)
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); acc = {}
for g, v in sorted(G.items()):
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    sets = {"top1": list(on[:1]), "top3": pick(on, z, None, 3, min_uniq=1)}
    for NF in NFS:
        for fs in range(5):
            cnt = np.bincount(np.random.default_rng(1000 * fs + 7).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
            for k, p in sets.items():
                above = np.searchsorted(-fA, -A[p] - 0.005, side="right")   # field entries strictly better
                key = (k, NF); a = acc.setdefault(key, [0, 0, 0, 0]); a[0] += (above < 3).sum(); a[1] += (above == 0).sum(); a[2] += (above < max(1, .01 * NF)).sum(); a[3] += len(p)
    print(g, flush=True)
for (k, NF), a in sorted(acc.items()):
    print(f"{SEASON} {k} field {NF:6} per entry: top-3 {a[0] / a[3]:.4f}  1st {a[1] / a[3]:.4f}  top-1% {a[2] / a[3]:.4f}  (n {a[3]})", flush=True)

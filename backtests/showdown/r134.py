"""Round 134 (Q134): re-tune the Showdown copies cap on SOLO top-3. props_synthk2 (385 real 2024-25 games), R98 fitted pricing,
150 entries, sampled fields (t4, -$1K/pt unused salary) of 1K / 5K / 20K / 65K / 300K, 3 field seeds.
Arms: near97, cap c (exclude lineups whose expected field copies pf*NF > c) for c in 0.5/1/2/3/5/8, scaled cap (max(1, 5 NF/65K)),
w0.5 (R88), w0.5 + scaled cap. argv: season half(0/1)."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from r88 import wnear
SEASON, HALF = int(sys.argv[1]), int(sys.argv[2]); NFS = (1000, 5000, 20000, 65000, 300000); CAPS = (0.5, 1, 2, 3, 5, 8)
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); acc = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    nr, _ = near_multi(v["X"], L, fracs=(.97,)); o97 = np.lexsort((-z["mean"], -nr[.97].astype(float)))
    W = wnear(v["X"], L, pf * 65000); ow = np.lexsort((-z["mean"], -W[.5]))
    base = {"near97": pick(o97, z, None, 150, min_uniq=1), "w0.5": pick(ow, z, None, 150, min_uniq=1)}
    for NF in NFS:
        sets = dict(base); sc = max(1.0, 5 * NF / 65000)
        for c in CAPS: sets[f"cap {c}"] = pick(o97, z, None, 150, min_uniq=1, mask=pf * NF <= c)
        sets["cap scaled"] = pick(o97, z, None, 150, min_uniq=1, mask=pf * NF <= sc)
        sets["w0.5 scaled"] = pick(ow, z, None, 150, min_uniq=1, mask=pf * NF <= sc)
        for s in range(3):
            cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
            for k, p in sets.items():
                Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                a = acc.setdefault((k, NF), [0, 0, 0, 0, 0]); a[0] += int((above < 3).any()); a[1] += int((above == 0).any()); a[2] += 1
                a[3] += int(((above < 3) & (tie == 0)).any()); a[4] += int(((above == 0) & (tie == 0)).any())
    print(g, flush=True)
for (k, NF), a in sorted(acc.items(), key=lambda t: (t[0][1], t[0][0])):
    print(f"RES {SEASON} h{HALF} field {NF:6} {k:12} top-3 {a[0]} 1st {a[1]} SOLO top-3 {a[3]} solo 1st {a[4]} n {a[2]}", flush=True)

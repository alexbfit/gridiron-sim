"""Round 129: R124 with solo top-3 (no field entry on the same score) as well. Round 124 (Q100): the Showdown rules on the goal's scale. P(top 3 of a sampled field, strictly-better count < 3) per entry set,
fields 1K / 5K / 65K (3 field seeds), R98 fitted pricing, props_synthk2. 150: near97, near99, cap (5 x NF/65K copies, floor 1),
w0.5 (R88), rb1res (R90). 3 entries: near97 / near99 / w0.5 top 3, cpt3 (best near97 lineup for each of 3 different captains)."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from r88 import wnear
import r90
SEASON = int(sys.argv[1]); NFS = (1000, 65000)
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); acc = {}
for g, v in sorted(G.items()):
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    nr, _ = near_multi(v["X"], L, fracs=(.97, .99)); o97 = np.lexsort((-z["mean"], -nr[.97].astype(float))); o99 = np.lexsort((-z["mean"], -nr[.99].astype(float)))
    W = wnear(v["X"], L, pf * 65000); ow = np.lexsort((-z["mean"], -W[.5]))
    fs = r90.feat(L, pl); r90.rank_of = np.empty(len(o97), int); r90.rank_of[o97] = np.arange(len(o97))
    cp, seen = [], set()
    for j in o97:
        if L[j, 0] not in seen: seen.add(L[j, 0]); cp.append(int(j))
        if len(cp) == 3: break
    base = {"near97": pick(o97, z, None, 150, min_uniq=1), "w0.5": pick(ow, z, None, 150, min_uniq=1), "rb1res": r90.sel(o97, z, *fs, "rb1res"),
            "near97 top3": pick(o97, z, None, 3, min_uniq=1)}
    for NF in NFS:
        sets = dict(base); sets["cap"] = pick(o97, z, None, 150, min_uniq=1, mask=pf * NF <= max(1.0, 5 * NF / 65000))
        for s in range(3):
            cnt = np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
            for k, p in sets.items():
                Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                a = acc.setdefault((k, NF), [0, 0, 0, 0, 0]); a[0] += int((above < 3).any()); a[1] += int((above == 0).any()); a[2] += 1
                a[3] += int(((above < 3) & (tie == 0)).any()); a[4] += int(((above == 0) & (tie == 0)).any())
    print(g, flush=True)
for (k, NF), a in sorted(acc.items(), key=lambda t: (t[0][1], t[0][0])):
    print(f"{SEASON} field {NF:6} {k:12} top-3 {a[0] / a[2]:.4f} 1st {a[1] / a[2]:.4f} | SOLO top-3 {a[3] / a[2]:.4f} solo 1st {a[4] / a[2]:.4f} (game-fields {a[2]})", flush=True)

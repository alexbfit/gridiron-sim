"""Round 147 (Q147): R132 with the cap level per field size (pf*NF <= 0.1/0.25/0.5/1/2). Round 132: R130's 3-entry arms on independent draws (props_synthk2big_2025, slices a 0-2k, b 2k-4k, c 4k-6k), solo top-3 in
200 / 1K fields (temp 4, 3 seeds). argv half (games even / odd)."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
HALF = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2big_2025.pkl"), "rb")); acc = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mask = pf * 1000 <= 1.0
    fields = {NF: [np.sort(np.repeat(A, np.bincount(np.random.default_rng(100 * s + 3).choice(len(pf), size=NF, p=pf), minlength=len(pf))))[::-1] for s in range(3)] for NF in (200, 1000)}
    for sl, (lo, hi) in {"a": (0, 2000), "b": (2000, 4000), "c": (4000, 6000)}.items():
        X = v["X"][lo:hi]; nr, _ = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for NF, fl in fields.items():
          sets = {"top3": pick(on, z, None, 3, min_uniq=1), "script3": script3(X, L, z, pl)}
          for c in (0.1, 0.25, 0.5, 1.0, 2.0):
              m = pf * NF <= c; sets[f"top3 cap{c}"] = pick(on, z, None, 3, min_uniq=1, mask=m); sets[f"script3 cap{c}"] = script3(X, L, z, pl, m)
          for k, p in sets.items():
            Ap = A[np.asarray(p)]
            if True:
                for fA in fl:
                    above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                    a = acc.setdefault((sl, NF, k), [0, 0, 0]); a[0] += int(((above < 3) & (tie == 0)).any()); a[1] += int(((above == 0) & (tie == 0)).any()); a[2] += 1
    print(g, flush=True)
for (sl, NF, k), a in sorted(acc.items()):
    print(f"2025big half{HALF} slice {sl} field {NF:5} {k:12} SOLO top-3 {a[0] / a[2]:.4f} solo 1st {a[1] / a[2]:.4f} (n {a[2]})", flush=True)

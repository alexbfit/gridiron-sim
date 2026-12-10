"""Round 180s (Q502): draw-free 'realized outcome' odds of a big Showdown hit, synthetic fields. _sc (day) + night sets, one season.
Field sampled from the R121 field model (lg/4 + salary) at 65K / 79K / 142K. Entry sets: near97 top 3, 20, 150 (and cap5).
Per set: P(solo 1st), P(1st incl ties), P(best entry in top 3 solo), P(top 10 incl ties). 3 field seeds."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
from cover import hits, cover_pick
SEASON = int(sys.argv[1]); NFS = (65000, 79000, 142000); acc = {}
for kind in ("sc", "night"):
    G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{kind}_{SEASON}.pkl"), "rb"))
    for g, v in sorted(G.items()):
        pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
        nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); cand, H = hits(v["X"], L, on)
        for NF in NFS:
            sets = {f"{n} near97": pick(on, z, None, n, min_uniq=1) for n in (3, 20, 150)}
            sets.update({f"{n} cap5": pick(on, z, None, n, min_uniq=1, mask=pf * NF <= 5) for n in (3, 20, 150)})
            if NF == NFS[0]: gsets = {f"{n} g1.0": cover_pick(cand, H, L, n) for n in (3, 20, 150)}  # Q576 (field-free, same for every NF)
            sets.update(gsets)
            for fs in range(3):
                cnt = np.bincount(np.random.default_rng(1000 * fs + 7 + zlib.crc32(g.encode()) % 997).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
                top = fA[0]; ntop = int((np.abs(fA - top) < .005).sum()); a0 = acc.setdefault(("field", NF), [0, 0, 0]); a0[0] += ntop > 1; a0[1] += ntop; a0[2] += 1
                for k, p in sets.items():
                    Ap = A[np.asarray(p)]; above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                    a = acc.setdefault((k, NF), [0, 0, 0, 0, 0, 0])
                    a[0] += int(((above == 0) & (tie == 0)).any()); a[1] += int((above == 0).any()); a[2] += int(((above < 3) & (tie == 0)).any()); a[3] += int((above < 10).any()); a[4] += 1
                    a[5] += int(((above < 3) & (tie < 2)).any())
        print(kind, g, flush=True)
for (k, NF), a in sorted(acc.items(), key=lambda t: (t[0][1], t[0][0])):
    if k == "field": print(f"{SEASON} field {NF:6}  real-style 1st tie rate {a[0] / a[2]:.3f}  mean copies of the top score {a[1] / a[2]:.1f}"); continue
    print(f"{SEASON} field {NF:6} {k:12} P(solo 1st) {a[0] / a[4]:.4f}  P(1st incl ties) {a[1] / a[4]:.4f}  P(solo top3) {a[2] / a[4]:.4f}  P(top3, <=1 tie) {a[5] / a[4]:.4f}  P(top10) {a[3] / a[4]:.4f}  (n {a[4]})", flush=True)

"""Round 102 (Q76): Showdown draw count at 150 entries. props_synthk2big_2025 (40k draws/game), independent slices:
2k a/b, 5k a/b, 10k a/b. near97 u1 and near97 cap5, prize vs a sampled 65K field (R75 setup). argv: half (0: games even, 1: odd)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
SL = {"2k a": (0, 2000), "2k b": (2000, 4000), "5k a": (4000, 9000), "5k b": (9000, 14000), "10k a": (14000, 24000), "10k b": (24000, 34000)}
def near(X, L, chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), chunk): best = np.maximum(best, replay.lscores(X, L[a:a + chunk]).max(1))
    out = np.zeros(len(L))
    for a in range(0, len(L), chunk): out[a:a + chunk] = (replay.lscores(X, L[a:a + chunk]) >= .97 * best[:, None]).sum(0)
    return out
HALF = int(sys.argv[1]); NF = 65000
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json"))); PAY = np.zeros(int(NF * 1.2)); ps = NF / 65666
for a_, b_, v_ in T3: PAY[int(round((a_ - 1) * ps)):int(round(b_ * ps))] = v_
CUM = np.concatenate([[0], np.cumsum(PAY)])
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2big_2025.pkl"), "rb")); res = {}
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % 2 != HALF: continue
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mc = pf * NF
    cnt = np.bincount(np.random.default_rng(75).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
    above = np.searchsorted(-fA, -A - 0.005, side="right"); tie = np.searchsorted(-fA, -A + 0.005, side="right") - above
    prize = (CUM[np.minimum(above + tie + 1, len(CUM) - 1)] - CUM[np.minimum(above, len(CUM) - 1)]) / (tie + 1)
    r = {}
    for k, (a, b) in SL.items():
        nr = near(v["X"][a:b], L); o = np.lexsort((-z["mean"], -nr))
        for nm, p in ((k + " near97", pick(o, z, None, 150, min_uniq=1)), (k + " cap5", pick(o, z, None, 150, min_uniq=1, mask=mc <= 5))):
            r[nm] = (int(ar[p].min()), float(prize[p].sum()))
    res[g] = r; print(g, flush=True)
for k in next(iter(res.values())):
    r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res])
    print(f"2025 half{HALF} {k:13} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} | prize mean ${pz.mean():,.0f} median ${np.median(pz):,.0f}", flush=True)

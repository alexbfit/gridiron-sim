"""Round 75: re-test the open Showdown settings on the 362-game props set (R74), argv season half:
near95/97/99 u1; near97 with model-copies cap 5 (calibrated field T4, salary penalty 1.0, N 65K sampled like R47);
cap5 + salary <= max-1000 (the R39-41 ceiling); prize per $3,000 vs the sampled field (paid places scaled, R58b fix)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
SEASON, HALF = int(sys.argv[1]), int(sys.argv[2]); NF = int(os.environ.get("NF", 65000)); CAP = float(os.environ.get("CAP", 5))
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json"))); PAY = np.zeros(int(NF * 1.2)); ps = NF / 65666
for a_, b_, v_ in T3: PAY[int(round((a_ - 1) * ps)):int(round(b_ * ps))] = v_
CUM = np.concatenate([[0], np.cumsum(PAY)])
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_{os.environ.get('PSET', 'synth')}_{SEASON}.pkl"), "rb")); res = {}
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    if os.environ.get('PRICE') == 'fit': import price_fit; so = price_fit.price(pls, __import__("zlib").crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum(); mc = pf * NF
    cnt = np.bincount(np.random.default_rng(75).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fA = np.sort(np.repeat(A, cnt))[::-1]
    above = np.searchsorted(-fA, -A - 0.005, side="right"); tie = np.searchsorted(-fA, -A + 0.005, side="right") - above
    prize = (CUM[np.minimum(above + tie + 1, len(CUM) - 1)] - CUM[np.minimum(above, len(CUM) - 1)]) / (tie + 1)
    X = v["X"][HALF * 1000:(HALF + 1) * 1000]; nr, _ = near_multi(X, L, fracs=(.95, .97, .99)); o = {f: np.lexsort((-z["mean"], -nr[f].astype(float))) for f in nr}
    top = sal.max(); sel = {"near95": pick(o[.95], z, None, 150, min_uniq=1), "near97": pick(o[.97], z, None, 150, min_uniq=1), "near99": pick(o[.99], z, None, 150, min_uniq=1),
                            "n97 cap5": pick(o[.97], z, None, 150, min_uniq=1, mask=mc <= CAP), "n97 cap5 sal-1K": pick(o[.97], z, None, 150, min_uniq=1, mask=(mc <= CAP) & (sal <= top - 1000))}
    res[g] = {k: (int(ar[p].min()), float(prize[p].sum())) for k, p in sel.items()}; print(g, flush=True)
for k in next(iter(res.values())):
    r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res])
    print(f"PRICE {os.environ.get('PRICE','ladder')} NF {NF} {SEASON} h{HALF} {k:16} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} | prize mean ${pz.mean():,.0f} median ${np.median(pz):,.0f} (fee $3,000)")

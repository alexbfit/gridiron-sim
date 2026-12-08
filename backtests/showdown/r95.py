"""Round 95: combine the R88 draw weighting (a=0.5, no copies cap) with the R90 both-RB1 reserve (30 of 150) on the 385-game
props_synthk2 set (real K/DST links in the draws), 65K sampled field and prize per $3,000 as R75/R88. argv season."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
import r88
from r90 import feat
SEASON = int(sys.argv[1]); NF = 65000
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json"))); PAY = np.zeros(int(NF * 1.2)); ps = NF / 65666
for a_, b_, v_ in T3: PAY[int(round((a_ - 1) * ps)):int(round(b_ * ps))] = v_
CUM = np.concatenate([[0], np.cumsum(PAY)])
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb")); res = {}
def rb(on, z, m):
    r = pick(on, z, None, 30, min_uniq=1, mask=m); return r + [j for j in pick(on, z, None, 150, min_uniq=1) if j not in r][:120]
for g, v in sorted(G.items()):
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
    nr = r88.wnear(v["X"], L, mc); _, rb1x2, _ = feat(L, pl)
    o0 = np.lexsort((-z["mean"], -nr[0])); o5 = np.lexsort((-z["mean"], -nr[.5]))
    sel = {"base": pick(o0, z, None, 150, min_uniq=1), "cap5": pick(o0, z, None, 150, min_uniq=1, mask=mc <= 5), "rb1res": rb(o0, z, rb1x2), "w0.5": pick(o5, z, None, 150, min_uniq=1), "w0.5+rb1res": rb(o5, z, rb1x2)}
    res[g] = {k: (int(ar[p].min()), float(prize[p].sum())) for k, p in sel.items()}; print(g, flush=True)
for k in next(iter(res.values())):
    r = np.array([res[g][k][0] for g in res]); pz = np.array([res[g][k][1] for g in res])
    print(f"{SEASON} {k:12} games {len(r)} optimum {int((r == 1).sum()):3} top10 {int((r <= 10).sum()):3} top100 {int((r <= 100).sum()):3} | prize mean ${pz.mean():,.0f} median ${np.median(pz):,.0f}", flush=True)

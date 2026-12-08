"""Round 89 (queue Q58 + Q48): role audit of picks vs winners on the K/DST props set (real outcomes). argv season.
For each game: shares among near97 u1 150 picks, the real optimum, and the real top-10 of: CPT WR without own QB in FLEX (wrnoqb),
both QBs (qb2), both RB1s (rb1x2), QB + own RB1 (qbrb), K or DST anywhere (kdst). Prints average shares."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb"))
acc = {k: [] for k in ("picks", "opt", "top10")}
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    pos = np.array([p["pos"] for p in pl]); team = np.array([p["team"] for p in pl])
    rk = np.array([sum(1 for q in pl if q["team"] == p["team"] and q["pos"] == p["pos"] and q["proj"] > p["proj"]) for p in pl])
    qb = {t: [j for j in range(len(pl)) if pos[j] == "QB" and team[j] == t] for t in set(team)}
    rb1 = {t: [j for j in range(len(pl)) if pos[j] == "RB" and team[j] == t and rk[j] == 0] for t in set(team)}
    P = pos[L]; T = team[L]; c = L[:, 0]
    ownqb = np.array([any(j in qb[T[i, 0]] for j in L[i, 1:]) for i in range(len(L))])
    f = {"wrnoqb": (P[:, 0] == "WR") & ~ownqb, "qb2": (P == "QB").sum(1) == 2,
         "rb1x2": np.array([sum(any(j in rb1[t] for j in L[i]) for t in rb1) == 2 for i in range(len(L))]),
         "qbrb": np.array([any(any(j in qb[t] for j in L[i]) and any(j in rb1[t] for j in L[i]) for t in qb) for i in range(len(L))]),
         "kdst": ((P == "K") | (P == "DST")).any(1)}
    nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); p = np.asarray(pick(on, z, None, 150, min_uniq=1))
    o = np.argsort(-A, kind="stable")
    for k, idx in (("picks", p), ("opt", o[:1]), ("top10", o[:10])): acc[k].append({n: float(m[idx].mean()) for n, m in f.items()})
    print(g, flush=True)
for k, rows in acc.items():
    print(SEASON, k, {n: round(np.mean([r[n] for r in rows]), 3) for n in rows[0]}, flush=True)

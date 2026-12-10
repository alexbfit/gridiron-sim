"""Round 74 (queue Q28 / Q30): Showdown selection rules on the props-based 2024-25 synthetic set (r74_build.py).
argv: season half. Salary ladder by projection (synth LADDER). Draws half*1000..+1000.
150 entries: near97 u1 (base), q24, near97 u2, p99 u1, mean u1. 3 entries (Q30): top 3 of near97 / p99 / mean / q24 order.
Metric per game: best actual rank among all legal lineups (1 = optimum), and top-10 hits."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
from r70 import q24
SEASON, HALF = int(sys.argv[1]), int(sys.argv[2])
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_{os.environ.get('PSET', 'synth')}_{SEASON}.pkl"), "rb")); res = {}
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    ar = np.empty(len(L), int); ar[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); ar[A >= A.max() - .005] = 1
    X = v["X"][HALF * 1000:(HALF + 1) * 1000]
    nr, p99 = near_multi(X, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); op = np.argsort(-p99); om = np.argsort(-z["mean"])
    sel = {"near97": pick(on, z, None, 150, min_uniq=1), "q24": q24(on, z, None), "near97u2": pick(on, z, None, 150, min_uniq=2),
           "p99": pick(op, z, None, 150, min_uniq=1), "mean": pick(om, z, None, 150, min_uniq=1)}
    r = {k: int(ar[p].min()) for k, p in sel.items()}
    for k in ("near97", "q24", "p99", "mean"): r[f"3:{k}"] = int(ar[sel[k][:3]].min())
    r["1:near97"] = int(ar[sel["near97"][0]]); r["1:mean"] = int(ar[sel["mean"][0]]); r["1:p99"] = int(ar[sel["p99"][0]]); r["nL"] = len(L)
    res[g] = r; print(g, r, flush=True)
json.dump(res, open(os.path.join(paths.cache("showdown"), f"r74_{SEASON}_{HALF}.json"), "w"))
for k in [k for k in next(iter(res.values())) if k != "nL"]:
    x = np.array([res[g][k] for g in res]); pct = np.array([res[g][k] / res[g]["nL"] for g in res])
    print(f"{SEASON} h{HALF} {k:9} games {len(x)} optimum {int((x == 1).sum()):3} top10 {int((x <= 10).sum()):3} top100 {int((x <= 100).sum()):3} median rank {int(np.median(x)):5} median pct {np.median(pct) * 100:.2f}%")

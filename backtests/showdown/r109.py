"""Round 109: captain audit on the K/DST props set (real outcomes). argv season. For near97 u1 150 picks, the real optimum and the
real top-10: captain's projection rank in the game (0 = top), position, and whether he is on the team with the larger projected total."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb"))
acc = {k: collections.Counter() for k in ("picks", "opt", "top10")}; pos_acc = {k: collections.Counter() for k in acc}; fav = {k: [] for k in acc}; n = collections.Counter()
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    rank = np.empty(len(pl), int); rank[np.argsort(-mu, kind="stable")] = np.arange(len(pl))
    tt = collections.Counter(); [tt.update({p["team"]: p["proj"]}) for p in pl]; ft = max(tt, key=tt.get)
    nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); p = np.asarray(pick(on, z, None, 150, min_uniq=1))
    o = np.argsort(-A, kind="stable")
    for k, idx in (("picks", p), ("opt", o[:1]), ("top10", o[:10])):
        c = L[idx, 0]; w = 1 / len(idx)
        for j in c: acc[k][min(rank[j], 8)] += w; pos_acc[k][pl[j]["pos"]] += w; fav[k].append(pl[j]["team"] == ft)
    n["g"] += 1; print(g, flush=True)
for k in acc:
    tot = n["g"]; print(SEASON, k, "cpt proj rank", {r: round(acc[k][r] / tot, 3) for r in sorted(acc[k])}, "| pos", {q: round(c / tot, 3) for q, c in sorted(pos_acc[k].items())}, "| favored team %.3f" % np.mean(fav[k]), flush=True)

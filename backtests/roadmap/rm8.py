"""RM8 (Q24 follow-up): one / two captains per 6-player set on the 107-game synthetic Showdown set (synth28 build: top-20
players per main-slate game, weeks 3-12, both salary maps, draw halves of 1,000). near97 u1 vs near97 u1 + k/set.
Tune weeks 3-6, hold 7-12. Counts: optimum (rank 1 of all legal lineups by actual) and top-10 in the 150."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from synth import LADDER
from near28 import near_multi
from rm7 import pick
from multiprocessing import Pool
RULES = ("near97", "near97 1/set", "near97 2/set")

def games_of(W):
    b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]; games = collections.defaultdict(list)
    for i in M:
        p = P[i]
        if p.get("act") is None or (p.get("status") or "").upper() in ("O", "OUT", "IR") or p["proj"] < 1.0: continue
        games[p["game"]].append(i)
    return P, M, games

def job(arg):
    W, MAP, HALF = arg; P, M, games = games_of(W); res = {}
    for g, ids in sorted(games.items()):
        ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]; pls = [P[i] for i in ids]
        if len({p["team"] for p in pls}) < 2: continue
        order = sorted(range(len(pls)), key=(lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))) if MAP == "proj" else (lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)[HALF * 1000:(HALF + 1) * 1000]
        nr, _ = near_multi(X, L, fracs=(.97,)); o = np.lexsort((-mean, -nr[.97])); r = {}
        for on, ps in zip(RULES, (None, 1, 2)):
            p = np.array(pick(o, L, per_set=ps)); r[on] = (int(arank[p].min()), int((arank[p] <= 10).sum()))
        res[g] = r
    return W, MAP, HALF, res

if __name__ == "__main__":
    jobs = [(W, m, h) for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12) for m in ("proj", "classic") for h in (0, 1)]
    with Pool(3) as pool: out = pool.map(job, jobs)
    json.dump([[W, m, h, {g: {k: list(v) for k, v in r.items()} for g, r in res.items()}] for W, m, h, res in out], open(os.path.dirname(os.path.abspath(__file__)) + "/rm8.json", "w"))
    for m in ("proj", "classic"):
        for on in RULES:
            row = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (7, 8, 9, 10, 11, 12))):
                v = [r[on] for W, mm, h, res in out if mm == m and W in ws for r in res.values()]
                row.append(f"{lab} optimum {sum(x[0] == 1 for x in v):3} best<=10 {sum(x[0] <= 10 for x in v):3} top10 lineups {sum(x[1] for x in v):4}")
            print(f"{m:7} {on:13} " + " | ".join(row))

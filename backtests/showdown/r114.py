"""Round 114 (Q89): anatomy of the optimums near97 u1 150 misses (props_synthk2, argv season). Features of each game's real
optimum (missed games) vs the 150 picks: captain proj rank, captain pos, players outside the top 12 by projection, salary left,
team split, K/DST count, the optimum's own near97 rank."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
from near28 import near_multi
SEASON = int(sys.argv[1]); G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_{SEASON}.pkl"), "rb"))
F = {"miss": collections.defaultdict(list), "hit": collections.defaultdict(list), "picks": collections.defaultdict(list)}
for g, v in sorted(G.items()):
    pls = v["pl"]; order = sorted(range(len(pls)), key=lambda k: -pls[k]["proj"]); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    rank = np.empty(len(pl), int); rank[np.argsort(-mu, kind="stable")] = np.arange(len(pl)); pos = np.array([p["pos"] for p in pl]); team = np.array([p["team"] for p in pl])
    t0 = team[0]
    nr, _ = near_multi(v["X"], L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float))); p = np.asarray(pick(on, z, None, 150, min_uniq=1))
    nrk = np.empty(len(L), int); nrk[on] = np.arange(len(L))
    o = int(np.argmax(A)); hit = bool((A[p] >= A[o] - .005).any())
    def feats(j):
        l = L[j]; k = (team[l] == t0).sum()
        return dict(cptrank=min(rank[l[0]], 8), cptpos=pos[l[0]], deep=int((rank[l] >= 12).sum()), salleft=int(50000 - sal[j]) // 1000, split=f"{max(k, 6 - k)}-{min(k, 6 - k)}", kdst=int(np.isin(pos[l], ["K", "DST"]).sum()), nrank=int(nrk[j]))
    for kk, vv in feats(o).items(): F["hit" if hit else "miss"][kk].append(vv)
    for j in p:
        for kk, vv in feats(j).items(): F["picks"][kk].append(vv)
    print(g, flush=True)
for k in ("cptrank", "cptpos", "deep", "salleft", "split", "kdst"):
    out = []
    for grp in ("picks", "hit", "miss"):
        c = collections.Counter(F[grp][k]); n = sum(c.values()); out.append(grp + " " + str({a: round(b / n, 3) for a, b in sorted(c.items(), key=lambda t: str(t[0]))}))
    print(SEASON, k, " | ".join(out), flush=True)
m = np.array(F["miss"]["nrank"]); print(SEASON, "missed optimum near97 rank: median", int(np.median(m)), "p25", int(np.percentile(m, 25)), "p75", int(np.percentile(m, 75)), "share < 500", round((m < 500).mean(), 3), "< 2000", round((m < 2000).mean(), 3), "n miss", len(m), "hit", len(F["hit"]["nrank"]), flush=True)

"""T3-11 Showdown (from T3-08): near97 u1 over-builds 5-1 onslaughts (~29% vs ~14% of optimums) and DST (51% vs 39%),
under-builds 3-3 (24% vs 36%). Picks from the near97 order with quotas (share of 150): no51 (0%), c51 (5-1 <= 15%), m33
(3-3 >= 35% via a reserved pass), dst40 (DST <= 40%), combo (c51 + m33 + dst40). Metric: games where the 150 hold the
optimum / a top-10 lineup, synthetic tune (wk 3-6) vs hold (7-12), and mean log10 best rank."""
import os, sys, pickle, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(H), "showdown")); sys.path.insert(0, os.path.dirname(H))
import paths  # noqa
import numpy as np
import replay
from synth import LADDER
def qpick(order, L, team, pos, n=150, q51=1.0, m33=0.0, dst=1.0, min_uniq=1):
    sets, picks, c = [], [], collections.Counter()
    ct = team[L[:, 0]]; nct = (team[L] == ct[:, None]).sum(1); big = np.maximum(nct, 6 - nct); hasd = (pos[L] == "DST").any(1)
    def ok(j):
        if c["51"] + (big[j] == 5) > q51 * n or c["d"] + hasd[j] > dst * n: return False
        s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
        return not any(len(s - t) < min_uniq for t in sets)
    def add(j):
        picks.append(j); sets.append(set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}); c["51"] += big[j] == 5; c["d"] += hasd[j]; c["33"] += big[j] == 3
    if m33:
        for j in order:
            if c["33"] >= m33 * n: break
            if big[j] == 3 and ok(j): add(j)
    have = set(picks)
    for j in order:
        if len(picks) >= n: break
        if j not in have and ok(j): add(j)
    return picks
VS = dict(base={}, no51=dict(q51=0), c51=dict(q51=.15), m33=dict(m33=.35), dst40=dict(dst=.40), combo=dict(q51=.15, m33=.35, dst=.40))
res = collections.defaultdict(dict)
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]
    games = collections.defaultdict(list)
    for i in M:
        p = P[i]
        if p.get("act") is None or (p.get("status") or "").upper() in ("O", "OUT", "IR") or p["proj"] < 1.0: continue
        games[p["game"]].append(i)
    for g, ids in sorted(games.items()):
        ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]; pls = [P[i] for i in ids]
        if len({p["team"] for p in pls}) < 2: continue
        order = sorted(range(len(pls)), key=lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1); S = X.shape[0]; best = np.full(S, -1e9, np.float32)
        for a in range(0, len(L), 8000): best = np.maximum(best, replay.lscores(X, L[a:a + 8000]).max(1))
        near = np.concatenate([(replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0) for a in range(0, len(L), 8000)])
        o = np.lexsort((-mean, -near)); team = np.array([p["team"] for p in pls]); pos = np.array([p["pos"] for p in pls])
        for V, kw in VS.items(): res[g][V] = int(arank[qpick(o, L, team, pos, **kw)].min())
    print(W, flush=True)
pickle.dump(dict(res), open(os.path.join(paths.cache("showdown"), "t311.pkl"), "wb"))
for V in VS:
    t = [v[V] for g, v in res.items() if g.split("_")[1] in ("03", "04", "05", "06")]; h = [v[V] for g, v in res.items() if g.split("_")[1] not in ("03", "04", "05", "06")]
    print(f"{V:6} tune optimum {sum(x == 1 for x in t):>2} top10 {sum(x <= 10 for x in t):>2} logr {np.mean(np.log10(t)):.2f} | hold optimum {sum(x == 1 for x in h):>2} top10 {sum(x <= 10 for x in h):>2} logr {np.mean(np.log10(h)):.2f}  (n {len(t)}/{len(h)})")

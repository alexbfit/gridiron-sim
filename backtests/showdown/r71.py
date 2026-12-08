"""Round 71: q24 under p99 order (the ceiling ranking) on the synthetic set. Was Round 67: Q24 follow-up. q24 = max 1 captain per 6-player set (R66 lead), q24b = max 2, q24p = max 1 with p99 order instead of near97. Was Round 66 (queue Q09, Q24, Q27) on the 107 synthetic games (argv: map half) and, with argv real, on the 12/3 and 12/7 labs.
 base : near97 u1 150
 q24  : at most one captain per 6-player set (back-fill in near97 order)
 abs5 / abs8 : "near" = within 5 / 8 points of the draw's best (absolute), then mean
 q09  : in lopsided games (favored team >= 57% of the two teams' projected points, fixed a priori) reserve 45 slots for
        lineups with >= 4 favored-team players; other games = base"""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from synth import LADDER
VS = ("base", "q24", "q24b")
def nears(X, L, chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), chunk): best = np.maximum(best, replay.lscores(X, L[a:a + chunk]).max(1))
    out = {k: np.zeros(len(L), np.int32) for k in ("r97", "a5", "a8")}
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk]); out["r97"][a:a + chunk] = (T >= .97 * best[:, None]).sum(0)
        out["a5"][a:a + chunk] = (T >= best[:, None] - 5).sum(0); out["a8"][a:a + chunk] = (T >= best[:, None] - 8).sum(0)
    return out
def run(z, X, team, pmu, arank):
    L = z["L"]; nr = nears(X, L); o = {k: np.lexsort((-z["mean"], -v.astype(float))) for k, v in nr.items()}; o["r97"] = np.argsort(-np.partition(np.stack([replay.lscores(X, L[a:a + 8000]) for a in [0]][0:0] or [np.zeros(1)], 0), 0)[0]) if False else o["r97"]
    from near28 import near_multi as _nm
    _, p99 = _nm(X, L, fracs=(.97,)); o["r97"] = np.argsort(-p99)
    res = {}; res["base"] = pick(o["r97"], z, None, 150, min_uniq=1); 
    for nm, mx in (("q24", 1), ("q24b", 2)):
        seen, q = collections.Counter(), []
        for j in o["r97"]:
            if len(q) >= 150: break
            s6 = frozenset(int(x) for x in L[j])
            if seen[s6] >= mx: continue
            if mx > 1 and any(len((set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}) - (set(int(x) for x in L[k, 1:]) | {(-1, int(L[k, 0]))})) < 1 for k in q): continue
            seen[s6] += 1; q.append(int(j))
        res[nm] = q
    return {k: int(arank[p].min()) for k, p in res.items()}
    tp = collections.Counter()
    for t, m in zip(team, pmu): tp[t] += m
    fav = max(tp, key=tp.get); share = tp[fav] / sum(tp.values())
    if share >= .57:
        heavy = (team[L] == fav).sum(1) >= 4; a = pick(o["r97"], z, None, 45, min_uniq=1, mask=heavy); res["q09"] = a + pick(o["r97"], z, None, 105, min_uniq=1, mask=~heavy)
    else: res["q09"] = res["base"]
    perm = np.mean([len(set(frozenset(int(x) for x in L[j]) for j in res["base"])) for _ in [0]])
    return {k: int(arank[p].min()) for k, p in res.items()} | {"lop": bool(share >= .57), "uniq6_base": int(perm)}
if sys.argv[1] == "real":
    for tag in ("2026-12-03", "2026-12-07"):
        z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; team = np.array([p["team"] for p in pl]); pmu = np.array([p["proj"] for p in pl])
        out = collections.defaultdict(list)
        for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
            r = run(z, XX, team, pmu, z["rank"])
            for k, v in r.items(): out[k].append(v)
        for k, v in out.items(): print(tag, k, v, "median", np.median(v), flush=True)
    sys.exit()
MAP = sys.argv[1]; HALF = int(sys.argv[2]); res = {}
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
        order = sorted(range(len(pls)), key=(lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))) if MAP == "proj" else (lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)[HALF * 1000:(HALF + 1) * 1000]
        res[g] = run(z, X, np.array([p["team"] for p in pl]), mu, arank); print(g, res[g], flush=True)
json.dump(res, open(os.path.join(paths.cache("showdown"), f"r71_{MAP}_{HALF}.json"), "w"))
gs = sorted(res); hold = [g for g in gs if g.split("_")[1] not in ("03", "04", "05", "06")]; tune = [g for g in gs if g not in hold]
0 and print("lopsided games", sum(res[g]["lop"] for g in gs), "| distinct 6-sets in base 150 (mean)", np.mean([res[g]["uniq6_base"] for g in gs]))
for k in VS:
    for lab, gg in (("tune", tune), ("hold", hold)):
        r = np.array([res[g][k] for g in gg]); print(f"{k:5} {lab}: games {len(gg)} optimum {int((r == 1).sum())} top10 {int((r <= 10).sum())} median best rank {int(np.median(r))}")

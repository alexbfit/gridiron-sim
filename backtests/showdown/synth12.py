"""Round 12: Showdown unspent-salary floors and team-split filters on p99 u1 and near-97 u1.
Synthetic games (tune wks 3-6 / hold 7-12) and the real 12/3, 12/7 labs. 150 entries."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from synth import LADDER
CAP = 50000
def filters(L, sal, team):
    ct = team[L[:, 0]]; nct = (team[L] == ct[:, None]).sum(1); big = np.maximum(nct, 6 - nct); left = CAP - sal
    return {"none": None, "left>=1K": left >= 1000, "left>=2K": left >= 2000, "left>=3K": left >= 3000, "left<1K": left < 1000,
            "5-1": big == 5, "4-2": big == 4, "3-3": big == 3, "CPT team 4+": nct >= 4}
def stats(X, L):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); p99 = np.zeros(len(L), np.float32); near = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); best = np.maximum(best, T.max(1)); p99[a:a + 8000] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]
    for a in range(0, len(L), 8000): near[a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    return p99, near
def run(z, X, team, arank):
    p99, near = stats(X, z["L"]); F = filters(z["L"], z["sal"], team); out = {}
    for on, o in (("p99", np.argsort(-p99)), ("near97", np.lexsort((-z["mean"], -near)))):
        for fn, m in F.items():
            p = pick(o, z, None, 150, min_uniq=1, mask=m); r = arank[p] if p else np.array([10**9])
            out[f"{on} / {fn}"] = int(r.min())
    return out
res = {}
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
        order = sorted(range(len(pls)), key=lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"])); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
        res[g] = run(z, X, np.array([p["team"] for p in pl]), arank); print(g, flush=True)
json.dump(res, open(os.path.join(paths.cache("showdown"), "synth12.json"), "w"))
real = {}
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); real[tag] = run(z, X[:10000], z["team"], z["rank"])
keys = list(next(iter(res.values())))
for k in keys:
    t = [v[k] for g, v in res.items() if g.split("_")[1] in ("03", "04", "05", "06")]; h = [v[k] for g, v in res.items() if g.split("_")[1] not in ("03", "04", "05", "06")]
    print(f"{k:24} tune optimum {sum(x == 1 for x in t):>2} top10 {sum(x <= 10 for x in t):>2} | hold optimum {sum(x == 1 for x in h):>2} top10 {sum(x <= 10 for x in h):>2} | real 12/3 {real['2026-12-03'][k]:>6} 12/7 {real['2026-12-07'][k]:>6}")

"""Round 17b: co-boom lift tie-in (rank(score) + rank(summed pair lift above 1), boom = own p90) on near97 u1 and p99 u1.
Was round 14b: near97 u1 with a per-captain cap (none/25/40), classic- and projection-order salary maps.
Was round 13a: re-check the "spend within $1K" filter with a different synthetic salary map
(ladder assigned by projection order, not classic salary), at min-uniq 1 and 2. 150 entries."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from synth import LADDER
CAP = 50000
MAP = sys.argv[1] if len(sys.argv) > 1 else "proj"
def filters(L, sal, team):
    ct = team[L[:, 0]]; nct = (team[L] == ct[:, None]).sum(1); big = np.maximum(nct, 6 - nct); left = CAP - sal
    return {"none": None, "left<1K": left < 1000, "left<2K": left < 2000}
def stats(X, L):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); p99 = np.zeros(len(L), np.float32); near = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); best = np.maximum(best, T.max(1)); p99[a:a + 8000] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]
    for a in range(0, len(L), 8000): near[a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    return p99, near
def run(z, X, team, arank):
    from scipy.stats import rankdata
    p99, near = stats(X, z["L"]); out = {}; L = z["L"]
    B = (X > np.quantile(X, .9, axis=0)).astype(np.float32); pb = np.maximum(B.mean(0), 1e-3); Lp = np.maximum((B.T @ B) / len(B) / np.outer(pb, pb) - 1, 0)
    lift = sum(Lp[L[:, a], L[:, c]] for a in range(6) for c in range(a + 1, 6))
    nr = rankdata(near) + 1e-6 * rankdata(z["mean"])
    for on, base in (("near97", nr), ("p99", rankdata(p99))):
        for lam in (0, 1):
            o = np.argsort(-(base + lam * rankdata(lift))); p = pick(o, z, None, 150, min_uniq=1); r = arank[p]
            out[f"{on} u1 lift {lam}"] = int(r.min())
        for top in (400, 2000):
            c = np.argsort(-base)[:top]; sc = rankdata(base[c]) + rankdata(lift[c])
            p = pick(c[np.argsort(-sc)], z, None, 150, min_uniq=1); out[f"{on} u1 lift in top {top}"] = int(arank[p].min())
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
        order = sorted(range(len(pls)), key=(lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))) if MAP == "proj" else (lambda k: (-float(pls[k]["salary"]), -pls[k]["proj"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        arank = np.empty(len(L), int); arank[np.argsort(-A, kind="stable")] = np.arange(1, len(L) + 1); arank[A >= A.max() - .005] = 1
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
        res[g] = run(z, X, np.array([p["team"] for p in pl]), arank); print(g, flush=True)
json.dump(res, open(os.path.join(paths.cache("showdown"), f"synth17_{MAP}.json"), "w"))
real = {}
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); real[tag] = run(z, X[:10000], z["team"], z["rank"])
keys = list(next(iter(res.values())))
for k in keys:
    t = [v[k] for g, v in res.items() if g.split("_")[1] in ("03", "04", "05", "06")]; h = [v[k] for g, v in res.items() if g.split("_")[1] not in ("03", "04", "05", "06")]
    if k.startswith("ncpt"): print(k, "avg captains hold", round(np.mean(h), 1), "real", real["2026-12-03"][k], real["2026-12-07"][k]); continue
    print(f"{k:24} tune optimum {sum(x == 1 for x in t):>2} top10 {sum(x <= 10 for x in t):>2} | hold optimum {sum(x == 1 for x in h):>2} top10 {sum(x <= 10 for x in h):>2} | real 12/3 {real['2026-12-03'][k]:>6} 12/7 {real['2026-12-07'][k]:>6}")

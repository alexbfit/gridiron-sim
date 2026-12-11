"""Round 3: Showdown game-script rules on the synthetic games (same setup as synth.py). Tune weeks 3-6, hold 7-12.

  python backtests/showdown/synth3.py      # writes cache/showdown/synth3.json and prints tune / hold tables
"""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick
from synth import LADDER

def lab(players, X, rng):
    order = sorted(range(len(players)), key=lambda k: (-float(players[k]["salary"]), -players[k]["proj"]))
    sal_of = {k: LADDER[min(r, len(LADDER) - 1)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal_of[k], csal=int(1.5 * sal_of[k]), proj=float(p["proj"])) for k, p in enumerate(players)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in players], np.float32)
    team = np.array([p["team"] for p in pl]); t0 = team[0]; A = team == t0
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1), actual=1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1))
    S = X.shape[0]
    ta, tb = X[:, A].sum(1), X[:, ~A].sum(1); aw = ta > tb          # which team's skill players out-scored the other's
    sh = np.exp(rng.normal(0, 0.3, (S, 2))).astype(np.float32)
    Xs = X * np.where(A[None, :], sh[:, :1], sh[:, 1:])            # team-level game-script shock
    q = lambda T: np.partition(T, int(T.shape[0] * .99), axis=0)[int(T.shape[0] * .99)]
    keys = {k: np.zeros(len(L), np.float32) for k in ("p99", "p99A", "p99B", "p99shock", "near97")}
    best = np.full(S, -1e9, np.float32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); best = np.maximum(best, T.max(1))
        keys["p99"][a:a + 8000] = q(T); keys["p99A"][a:a + 8000] = q(T[aw]); keys["p99B"][a:a + 8000] = q(T[~aw])
        keys["p99shock"][a:a + 8000] = q(replay.lscores(Xs, L[a:a + 8000]))
    for a in range(0, len(L), 8000):
        keys["near97"][a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    z.update(keys)
    arank = np.empty(len(L), int); arank[np.argsort(-z["actual"], kind="stable")] = np.arange(1, len(L) + 1)
    arank[z["actual"] >= z["actual"].max() - 0.005] = 1
    rules = {}
    o = lambda k: np.argsort(-z[k])
    rules["live p99 u2"] = pick(o("p99"), z, None, 150, min_uniq=2)
    rules["p99 u1"] = pick(o("p99"), z, None, 150, min_uniq=1)
    rules["p99 u1 cpt-cap 15"] = pick(o("p99"), z, None, 150, min_uniq=1, cpt_cap=15)
    rules["p99 u1 cpt-cap 30"] = pick(o("p99"), z, None, 150, min_uniq=1, cpt_cap=30)
    rules["shocked p99 u1"] = pick(o("p99shock"), z, None, 150, min_uniq=1)
    a75 = pick(o("p99A"), z, None, 75, min_uniq=1); b75 = [j for j in pick(o("p99B"), z, None, 150, min_uniq=1) if j not in a75][:75]
    rules["split by winning team 75/75 u1"] = a75 + b75
    pa = pick(o("p99"), z, None, 150, min_uniq=1); pn = pick(np.lexsort((-z["mean"], -z["near97"])), z, None, 150, min_uniq=1)
    blend = []
    for x, y in zip(pa, pn):
        for j in (x, y):
            if j not in blend and len(blend) < 150: blend.append(j)
    rules["blend p99/near u1"] = blend
    out = {}
    for k, p in rules.items():
        r = arank[p]; out[k] = dict(opt=int((r == 1).any()), top10=int((r <= 10).any()), top001=int((r <= max(1, len(L) // 10000)).any()), best=int(r.min()))
    return out

def main():
    rng = np.random.default_rng(5); res = {}
    for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
        b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]
        games = collections.defaultdict(list)
        for i in M:
            p = P[i]
            if p.get("act") is None or (p.get("status") or "").upper() in ("O", "OUT", "IR") or p["proj"] < 1.0: continue
            games[p["game"]].append(i)
        for g, ids in sorted(games.items()):
            ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]
            if len({P[i]["team"] for i in ids}) < 2: continue
            X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1)
            res[g] = lab([P[i] for i in ids], X, rng); print(g, {k: v["best"] for k, v in res[g].items()}, flush=True)
    json.dump(res, open(os.path.join(paths.cache("showdown"), "synth3.json"), "w"))
    for nm, wk in (("tune", ("03", "04", "05", "06")), ("hold", ("07", "08", "09", "10", "11", "12"))):
        sub = [v for g, v in res.items() if g.split("_")[1] in wk]
        print(f"\n{nm} ({len(sub)} games)")
        for k in sub[0]:
            print(f"  {k:34} optimum {sum(x[k]['opt'] for x in sub):>3}  top0.01% {sum(x[k]['top001'] for x in sub):>3}  top10 {sum(x[k]['top10'] for x in sub):>3}")

if __name__ == "__main__":
    main()

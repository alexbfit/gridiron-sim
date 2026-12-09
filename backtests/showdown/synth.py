"""Hold-out test for Showdown selection rules: every main-slate game of the replayed 2026 weeks as a synthetic Showdown.

No real Showdown field exists for these games, so the target is the field-free proxy that matched both real contests:
the real winner was the best legal lineup (12/3 tied it, 12/7 was it). A rule "wins" a game when its 150 lineups include
the best legal lineup by actual points; we also count top-10 and top-0.01% of legal lineups.

Approximations (say so when quoting): Showdown salaries are the real 12/7 salary ladder handed out in classic-salary order;
no kickers (the main-slate sim has none); the 2,000 stored pregame draws of the seed-7 replay; top 20 players of the game
by projection (the live 12/7 build kept 20 plus two kickers).

  python backtests/showdown/synth.py     # writes cache/showdown/synth_7.json (only seed 7 stores players + draws)
"""
import os, sys, json, pickle, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay
from select_lab import pick

CAP = 50000
RULES = [  # (name, order key, mask key, min_uniq) - fixed before looking at any synthetic result
    ("p99 (live ceiling)", "p99", None, 2), ("mean", "mean", None, 2), ("k3", "k3", None, 2),
    ("sim-optimal count", "opt", None, 2), ("near-optimal 97%", "near97", None, 1), ("near-optimal 97%", "near97", None, 2),
    ("near-optimal 94%", "near94", None, 1), ("near-optimal 97% + 4+ CPT team & its DST", "near97", "stackD", 2),
    ("mean + 4+ CPT team & its DST", "mean", "stackD", 3), ("p99 + 4+ CPT team & its DST", "p99", "stackD", 2),
    ("p99 (live ceiling)", "p99", None, 1), ("mean", "mean", None, 1), ("near-optimal 90%", "near90", None, 1),
]


# the real 12/7 DAL@SEA Showdown salary ladder without the two kickers; players take it in order of classic salary
LADDER = [11600, 10800, 10400, 9400, 9000, 8800, 7600, 5200, 4800, 4400, 4200, 4000, 3600, 3000, 2800, 2400, 2000, 1400, 1000, 200]


def game_lab(players, X, n=150):
    order = sorted(range(len(players)), key=lambda k: (-float(players[k]["salary"]), -players[k]["proj"]))
    sal_of = {k: LADDER[min(r, len(LADDER) - 1)] for r, k in enumerate(order)}
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=sal_of[k], csal=int(1.5 * sal_of[k]), proj=float(p["proj"])) for k, p in enumerate(players)]
    L, sal = replay.enumerate_lineups(pl, 0)
    keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]   # same $8K-unspent window as the real labs
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in players], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1), actual=1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1))
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); arg = np.zeros(S, int)
    sd = np.zeros(len(L), np.float32); p99 = np.zeros(len(L), np.float32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000])
        sd[a:a + 8000] = T.std(0); p99[a:a + 8000] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]
        m = T.max(1); upd = m > best; best[upd] = m[upd]; arg[upd] = a + T.argmax(1)[upd]
    near97 = np.zeros(len(L), np.int32); near94 = np.zeros(len(L), np.int32); near90 = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000])
        near97[a:a + 8000] = (T >= .97 * best[:, None]).sum(0); near94[a:a + 8000] = (T >= .94 * best[:, None]).sum(0)
        near90[a:a + 8000] = (T >= .90 * best[:, None]).sum(0)
    z.update(sd=sd, p99=p99, k3=z["mean"] + 3 * sd, opt=np.bincount(arg, minlength=len(L)).astype(float), near97=near97, near94=near94, near90=near90)
    pos = np.array([p["pos"] for p in pl]); team = np.array([p["team"] for p in pl])
    ct = team[L[:, 0]]; same = team[L] == ct[:, None]
    masks = {"stackD": (same.sum(1) >= 4) & ((pos[L] == "DST") & same).any(1)}
    arank = np.empty(len(L), int); arank[np.argsort(-z["actual"], kind="stable")] = np.arange(1, len(L) + 1)
    # ties with the best actual count as rank 1
    top = z["actual"].max(); arank[z["actual"] >= top - 0.005] = 1
    out = {}
    for name, key, mk, mu_ in RULES:
        o = np.lexsort((-z["mean"], -z[key])) if key in ("opt", "near97", "near94", "near90") else np.argsort(-z[key])
        p = pick(o, z, None, n, min_uniq=mu_, mask=masks.get(mk))
        r = arank[p]
        out[f"{name} / uniq {mu_}"] = dict(best=int(r.min()), opt=int((r == 1).any()), top10=int((r <= 10).any()),
                                           top001=int((r <= max(1, len(L) // 10000)).any()), avg=float(z["actual"][p].mean()))
    return out, len(L)


def main(seed=7):
    res = {}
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
            out, nl = game_lab([P[i] for i in ids], X)
            res[g] = out
            print(g, nl, {k: v["best"] for k, v in out.items()}, flush=True)
    json.dump(res, open(os.path.join(paths.cache("showdown"), f"synth_{seed}.json"), "w"), indent=0)
    summarize(res)


def summarize(res):
    keys = list(next(iter(res.values())))
    print(f"\n{len(res)} games")
    for k in keys:
        v = [r[k] for r in res.values()]
        print(f"  {k:52} best-of-150 hits optimum {sum(x['opt'] for x in v):>3}  top10 {sum(x['top10'] for x in v):>3}  "
              f"top0.01% {sum(x['top001'] for x in v):>3}  median best rank {int(np.median([x['best'] for x in v])):>5}  avg pts {np.mean([x['avg'] for x in v]):.1f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 7)

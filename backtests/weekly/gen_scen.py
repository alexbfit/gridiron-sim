"""Round 6 (gen_scen.py): shootout scenarios. Each lineup is the optimum of one real sim draw taken from the top --q of one
game's simulated total (game picked at random, weighted by its mean total), with the live structure rules. Then several
selection orders on the pool. Based on Round 5: game-shock pool WITH the live structure rules (QB + 2 pass catchers, bring-back, no QB with his RB, no defense
facing our players, one TE), and live + shock pools combined. Weeks 3-13; tune 3-6, hold 8, 10-13.

  python backtests/weekly/gen_scen.py Q SEED [D]    -> cache/weekly/genscen_<Q>_<SEED>.json
"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
SH, SEED = float(sys.argv[1]), int(sys.argv[2]); D = int(sys.argv[3]) if len(sys.argv) > 3 else 1000   # SH = top share of a game's total to draw from
rng = np.random.default_rng(SEED); res = {}

def k3pick(pool, T, n=150):
    k3 = T.mean(0) + 3 * T.std(0); picks, sets = [], []
    for j in np.argsort(-k3):
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
        if len(picks) >= n: break
    return picks

for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    S0 = len(next(iter(M.values()))); dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([dr(i) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
    team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i].get("opp") or "" for i in ids])
    games = np.array([P[i]["game"] for i in ids]); ug = {g: j for j, g in enumerate(sorted(set(games)))}; gi = np.array([ug[g] for g in games])
    rows, lo, hi = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")], [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 1, 1]
    rec = np.isin(pos, ("WR", "TE")); skill = np.isin(pos, ("RB", "WR", "TE"))
    for q in np.nonzero(pos == "QB")[0]:
        v = ((team == team[q]) & rec).astype(float); v[q] = -2; rows.append(v); lo.append(0); hi.append(np.inf)
        v = ((team == opp[q]) & skill).astype(float); v[q] = -1; rows.append(v); lo.append(0); hi.append(np.inf)
        for r in np.nonzero((pos == "RB") & (team == team[q]))[0]:
            v = np.zeros(n); v[q] = v[r] = 1; rows.append(v); lo.append(0); hi.append(1)
    for d in np.nonzero(pos == "DST")[0]:   # defense d faces opp[d]: none of opp[d]'s players with it (big-M form)
        v = ((team == opp[d]) & (pos != "DST")).astype(float); v[d] = 8; rows.append(v); lo.append(0); hi.append(8)
    con = LinearConstraint(np.array(rows), lo, hi)
    pool = set()
    G = np.stack([X[:, gi == j].sum(1) for j in range(len(ug))], 1)          # sims x games: game total
    top = [np.nonzero(G[:, j] >= np.quantile(G[:, j], 1 - SH))[0] for j in range(len(ug))]
    wg = G.mean(0) / G.mean(0).sum()
    for d in range(D):
        j = rng.choice(len(ug), p=wg); v = X[rng.choice(top[j])].copy()
        r = milp(-v, constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1), options={"time_limit": 10})
        if r.x is not None: pool.add(tuple(ids[k] for k in np.nonzero(r.x > .5)[0]))
    pool = [list(p) for p in pool]
    live = [list(c) for c in b["cands"]]; first, top01 = bars[W]["first"], bars[W]["top01"]
    out = {}
    def orders(T):
        best = T.max(1); near = (T >= 0.95 * best[:, None]).sum(0)
        return {"k3": T.mean(0) + 3 * T.std(0), "p99": np.quantile(T, .99, axis=0), "mean": T.mean(0), "near95": near + 1e-3 * T.mean(0)}
    for nm0, pl in (("scenario+rules", pool), ("live 400", live)):
      A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pl]); T = np.stack([sum(dr(i) for i in lu) for lu in pl], 1)
      for on, key in orders(T).items():
        nm = f"{nm0} / {on}"
        picks, sets = [], []
        for j in np.argsort(-key):
            s_ = set(pl[j])
            if any(len(s_ - t) < 3 for t in sets): continue
            picks.append(j); sets.append(s_)
            if len(picks) >= 150: break
        pk = picks
        out[nm] = dict(pool_best=float(A.max()), best150=float(A[pk].max()), best20=float(A[pk[:20]].max()), win150=int((A[pk] >= first - .01).any()),
                       top01=int((A[pk] >= top01).sum()), gap150=float(A[pk].max() - first))
    res[W] = out; print(W, {k: (round(v["gap150"], 1), v["top01"]) for k, v in out.items()}, flush=True)
json.dump(res, open(f"{C}/genscen_{SH}_{SEED}.json", "w"))
for nm, ws in (("tune", [3, 4, 5, 6]), ("hold", [w for w in (8, 10, 11, 12, 13) if w in res])):
    for k in res[ws[0]]:
        print(f"{nm} {k:24} 150 gap {np.mean([res[w][k]['gap150'] for w in ws]):+.1f}  wins {sum(res[w][k]['win150'] for w in ws)}  top0.1% {sum(res[w][k]['top01'] for w in ws)}")

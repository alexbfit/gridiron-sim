"""Round 2: pool generators that try to raise the classic pool's ceiling. One MIP per (perturbed) draw.

  python backtests/weekly/gen_variants.py VARIANT [draws]    # VARIANT e.g. k1.5, k2, shock0.3, noise0.4, k2shock0.3
Writes cache/weekly/gen_<VARIANT>.json: per week, pool best actual, pool >= 1st, and best-of-150 by k3 on the ORIGINAL draws.
"""
import os, sys, json, pickle, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
V = sys.argv[1]; D = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
k = float(re.search(r"k([\d.]+)", V).group(1)) if "k" in V else 1.0
shock = float(re.search(r"shock([\d.]+)", V).group(1)) if "shock" in V else 0.0
noise = float(re.search(r"noise([\d.]+)", V).group(1)) if "noise" in V else 0.0
tshock = float(re.search(r"team([\d.]+)", V).group(1)) if "team" in V else 0.0
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 101
rng = np.random.default_rng(SEED)
res = {}
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); mu = X.mean(0)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
    act = np.array([P[i]["act"] or 0 for i in ids], float)
    games = np.array([P[i]["game"] for i in ids]); teams = np.array([P[i]["team"] for i in ids])
    ug = {g: j for j, g in enumerate(sorted(set(games)))}; gi = np.array([ug[g] for g in games])
    ut = {t: j for j, t in enumerate(sorted(set(teams)))}; ti = np.array([ut[t] for t in teams])
    n = len(ids); rows = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]
    con = LinearConstraint(np.array(rows), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
    pool = set()
    for d in range(D):
        v = mu + k * (X[d % X.shape[0]] - mu)
        if shock: v = v * np.exp(rng.normal(0, shock, len(ug)))[gi] * np.where(pos == "DST", 0, 1) + v * (pos == "DST")
        if tshock: v = v * np.exp(rng.normal(0, tshock, len(ut)))[ti]
        if noise: v = mu * np.exp(rng.normal(-noise ** 2 / 2, noise, n)) if k == 1 and not shock else v * np.exp(rng.normal(-noise ** 2 / 2, noise, n))
        r = milp(-v, constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1), options={"time_limit": 10})
        pool.add(tuple(np.nonzero(r.x > .5)[0].tolist()))
    pool = [list(p) for p in pool]
    A = np.array([act[p].sum() for p in pool]); T = np.stack([X[:, p].sum(1) for p in pool], 1)
    k3 = T.mean(0) + 3 * T.std(0)
    picks, sets = [], []
    for j in np.argsort(-k3):
        if len(picks) >= 150: break
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
    first = bars[W]["first"]
    res[W] = dict(pool=len(pool), pool_best=float(A.max()), pool_win=int((A >= first - .01).sum()), best150=float(A[picks].max()),
                  win150=int((A[picks] >= first - .01).any()), first=first, top01=bars[W]["top01"], top01_150=int((A[picks] >= bars[W]["top01"]).sum()))
    print(V, W, res[W], flush=True)
json.dump(res, open(f"{C}/gen_{V}_{SEED}.json", "w"))
tune = [3, 4, 5, 6]; hold = [8, 10, 11, 12]
for nm, ws in (("tune", tune), ("hold", hold)):
    print(f"{V} {nm}: pool>=1st weeks {sum(res[w]['pool_win'] > 0 for w in ws)}, 150 wins {sum(res[w]['win150'] for w in ws)}, "
          f"pool gap {np.mean([res[w]['pool_best'] - res[w]['first'] for w in ws]):+.1f}, 150 gap {np.mean([res[w]['best150'] - res[w]['first'] for w in ws]):+.1f}, top0.1% in 150 {sum(res[w]['top01_150'] for w in ws)}")

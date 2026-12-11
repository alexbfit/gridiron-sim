"""Week 13 (held out entirely: no rule was tuned on it): live 400 pool, sim-optimal pool, game-shock pool, graded on all
four week-13 fields at 20 and 150 entries (k3 order, min-uniq 3)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
C = paths.cache("weekly")
bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
W = 13; b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
S0 = 2000; dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
X = np.stack([dr(i) for i in ids], 1).astype(float); mu = X.mean(0)
pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
games = np.array([P[i]["game"] for i in ids]); ug = {g: j for j, g in enumerate(sorted(set(games)))}; gi = np.array([ug[g] for g in games])
n = len(ids); con = LinearConstraint(np.array([np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
def gen(shock, seed=101, D=1000):
    rng = np.random.default_rng(seed); pool = set()
    for d in range(D):
        v = X[d % S0].copy()
        if shock: v = np.where(pos == "DST", v, v * np.exp(rng.normal(0, shock, len(ug)))[gi])
        r = milp(-v, constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1)); pool.add(tuple(ids[k] for k in np.nonzero(r.x > .5)[0]))
    return [list(p) for p in pool]
SEEDS = [int(x) for x in os.environ.get("SEEDS", "101").split(",")]
pools = {"live 400": b["cands"], "sim-optimal 1000": gen(0)} | {f"game shock 0.3 seed {s}": gen(0.3, s) for s in SEEDS}
fields = {"Play-Action 196,671": bars[13]} | {f"{k} {v['entries']:,}": v for k, v in ex.items() if v["week"] == 13}
for pn, pool in pools.items():
    A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1)
    k3 = T.mean(0) + 3 * T.std(0); picks, sets = [], []
    for j in np.argsort(-k3):
        s = set(pool[j])
        if any(len(s - t) < 3 for t in sets): continue
        picks.append(j); sets.append(s)
        if len(picks) >= 150: break
    for fn, f in fields.items():
        print(f"{pn:18} {fn:28} 1st {f['first']:.1f} | pool best {A.max():.1f} | best of 20 {A[picks[:20]].max():.1f} | best of 150 {A[picks].max():.1f} | top-0.1% in 150: {(A[picks] >= f['top01']).sum()}")

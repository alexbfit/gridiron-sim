"""Round 15: recombination generators on the player set of the live k3 150 (pre-lock only). Per-sim-draw MILP optimum
over that set, then (1) k3 top 150 min-uniq 3, (2) plus 30% exposure cap, (3) plus new same-game pair coverage."""
import os, sys, json, pickle, collections, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
D = int(os.environ.get("DRAWS", 2000))
def select(pool, T, n=150, uniq=3, cap=None, pairs=None):
    k3 = T.mean(0) + 3 * T.std(0); picks, sets, ex, seen = [], [], collections.Counter(), set()
    for j in np.argsort(-k3):
        s = set(pool[j])
        if any(len(s - t) < uniq for t in sets): continue
        if cap and any(ex[i] >= cap for i in s): continue
        if pairs is not None:
            pr = pairs(pool[j])
            if not (pr - seen): continue
            seen |= pr
        picks.append(j); sets.append(s); ex.update(s)
        if len(picks) >= n: break
    return picks
res = collections.defaultdict(dict)
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; live = [tuple(l) for l in b["cands"]]
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(2000, P[i]["proj"], np.float32)
    act = lambda pool: np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool])
    Tm = lambda pool: np.stack([sum(dr(i) for i in lu) for lu in pool], 1)
    Tl = Tm(live); lp = select(live, Tl); U = sorted(set().union(*[set(live[j]) for j in lp]))
    pos = np.array([P[i]["pos"] for i in U]); sal = np.array([float(P[i]["salary"]) for i in U]); X = np.stack([dr(i) for i in U], 1)
    n = len(U); con = LinearConstraint(np.array([np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
    pool = set()
    for d in range(D):
        r = milp(-X[d % X.shape[0]], constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1)); pool.add(tuple(sorted(U[k] for k in np.nonzero(r.x > .5)[0])))
    pool = list(pool); T = Tm(pool); A = act(pool); Al = act(live)
    gpairs = lambda lu: {(a, c) for a, c in itertools.combinations(sorted(lu), 2) if P[a]["game"] == P[c]["game"]}
    B = bars[W]; first = B["first"]; top01 = B["top01"]
    for name, (pl, AA, picks) in {"live k3 150": (live, Al, lp), "recomb k3": (pool, A, select(pool, T)),
                                  "recomb cap30%": (pool, A, select(pool, T, cap=45)), "recomb pairs": (pool, A, select(pool, T, pairs=gpairs))}.items():
        a = AA[picks]; res[name][W] = dict(n=len(picks), best=float(a.max()), gap=float(a.max() - first), win=int((a >= first - .005).sum()), t01=int((a >= top01).sum()))
    print(f"wk {W}: |U| {n}, recomb pool {len(pool)}, pool best {A.max():.1f} vs 1st {first:.1f} | " + " | ".join(f"{k} {v[W]['best']:.1f} t01 {v[W]['t01']}" for k, v in res.items()), flush=True)
json.dump(res, open(f"{C}/recomb.json", "w"))
for k, v in res.items():
    for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
        print(f"{k:16} {lab}: 1st hits {sum(v[w]['win'] > 0 for w in ws)}/{len(ws)}  avg gap {np.mean([v[w]['gap'] for w in ws]):+.1f}  top-0.1% {sum(v[w]['t01'] for w in ws)}  n {[v[w]['n'] for w in ws]}")

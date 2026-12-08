"""Round 18: does the co-boom re-rank generalize beyond the live 400? Pools: sim-optimal 1000, game-shock 0.3 (seeds 101,
202), live 400. Re-rank rank(k3) + lambda * rank(lift), boom p85/p95, lambda 0/0.5/1/2. 150 at min-uniq 3."""
import os, sys, json, pickle, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
from scipy.optimize import milp, LinearConstraint, Bounds
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
res = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; S0 = 2000
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([dr(i) for i in ids], 1).astype(float); pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids])
    games = np.array([P[i]["game"] for i in ids]); ug = {g: j for j, g in enumerate(sorted(set(games)))}; gi = np.array([ug[g] for g in games])
    n = len(ids); con = LinearConstraint(np.array([np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]), [9, 0, 1, 2, 3, 1, 1], [9, 50000, 1, 3, 4, 2, 1])
    def gen(shock, seed, D=1000):
        rng = np.random.default_rng(seed); pool = set()
        for d in range(D):
            v = X[d % S0].copy()
            if shock: v = np.where(pos == "DST", v, v * np.exp(rng.normal(0, shock, len(ug)))[gi])
            r = milp(-v, constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1)); pool.add(tuple(sorted(ids[k] for k in np.nonzero(r.x > .5)[0])))
        return [list(p) for p in pool]
    pools = {"live 400": b["cands"], "sim-optimal": gen(0, 101), "shock 101": gen(.3, 101), "shock 202": gen(.3, 202)}
    for pn, pool in pools.items():
        A = np.array([sum(P[i]["act"] or 0 for i in lu) for lu in pool]); T = np.stack([sum(dr(i) for i in lu) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
        U = sorted({i for lu in pool for i in lu}); XU = np.stack([dr(i) for i in U], 1); ix = {i: k for k, i in enumerate(U)}
        for q in (.85, .95):
            B = (XU > np.quantile(XU, q, axis=0)).astype(np.float32); pb = np.maximum(B.mean(0), 1e-3); L = (B.T @ B) / len(B) / np.outer(pb, pb)
            lift = np.array([sum(max(L[ix[a], ix[c]] - 1, 0) for a, c in itertools.combinations(lu, 2) if P[a]["game"] == P[c]["game"]) for lu in pool])
            for lam in (0, .5, 1, 2):
                sc = rankdata(k3) + lam * rankdata(lift); picks, sets = [], []
                for j in np.argsort(-sc):
                    s = set(pool[j])
                    if any(len(s - t) < 3 for t in sets): continue
                    picks.append(j); sets.append(s)
                    if len(picks) >= 150: break
                a = A[picks]; res[f"{W}|{pn}|{q}|{lam}"] = [[float(a.max() - f["first"]), int((a >= f["top01"]).sum()), int((a >= f["first"] - .005).sum())] for f in fields[W]]
    print(W, flush=True)
json.dump(res, open(f"{C}/coboom18.json", "w"))
for pn in ("live 400", "sim-optimal", "shock 101", "shock 202"):
    for q in (.85, .95):
        for lam in (0, .5, 1, 2):
            t = [res[f"{W}|{pn}|{q}|{lam}"][0] for W in (3, 4, 5, 6)]; h = [x for W in (8, 10, 11, 12, 13) for x in res[f"{W}|{pn}|{q}|{lam}"]]
            hw = [res[f"{W}|{pn}|{q}|{lam}"][0][0] for W in (8, 10, 11, 12, 13)]
            print(f"{pn:12} p{int(q*100)} lam {lam:3}: tune gap {np.mean([x[0] for x in t]):+6.1f} | hold weekly gaps {' '.join(f'{g:+6.1f}' for g in hw)} mean {np.mean(hw):+6.1f} | hold fields 1st {sum(x[2] > 0 for x in h)}/{len(h)} top-0.1% {sum(x[1] for x in h)}")

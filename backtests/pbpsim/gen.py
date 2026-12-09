"""Offline copy of the live builder's candidate generator (track 3 / roadmap genlab: 0.6*proj + 0.4*sim p85, jitter z .15 * sd/proj,
GPP rules, min-uniq, 35% usage block), run on any matrix. Used to build pools on the play-by-play matrix itself."""
import numpy as np, time
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
def gen(P, M, seed, n_cand, o, z=.15):
    t0 = time.time()
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR", "D") and P[i]["salary"] and (float(np.mean(M[i])) >= 3 or P[i]["pos"] == "DST")]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids])
    opp = np.array([P[i]["opp"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); proj = X.mean(0)
    p85 = np.percentile(X, 85, 0); sd = X.std(0); base = 0.6 * proj + 0.4 * p85
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, o.get("max_te", 2), 1]
    for g in set(game): R.append((game == g).astype(float)); rl.append(0); rh.append(8)
    for q in np.nonzero(pos == "QB")[0]:
        e = (np.arange(n) == q).astype(float)
        R.append(-2.0 * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * e + ((team == opp[q]) & np.isin(pos, ["RB", "WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if o.get("no_qb_rb"): R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    if o.get("no_dst_vs"):
        for d in np.nonzero(pos == "DST")[0]:
            R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 8.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(8)
    A0 = csr_matrix(np.array(R)); rl, rh = np.array(rl, float), np.array(rh, float)
    rng = np.random.default_rng(seed); mu = 9 - int(o.get("min_uniq", 4)); ucap = max(1, round(0.35 * n_cand))
    prior, usage, ub = [], np.zeros(n), np.ones(n); out = []
    for k in range(n_cand):
        sc = base * (1 + z * rng.standard_normal(n) * sd / np.maximum(proj, 1)); act = []
        while True:
            A = vstack([A0] + ([csr_matrix(np.array([prior[j] for j in act]))] if act else [])); lo = np.concatenate([rl, np.full(len(act), -np.inf)]); hi = np.concatenate([rh, np.full(len(act), mu)])
            r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub))
            if r.x is None: break
            xx = (r.x > .5).astype(float); bad = [j for j, pv in enumerate(prior) if pv @ xx > mu and j not in act]
            if not bad: break
            act += bad
        if r.x is None: break
        x = (r.x > .5).astype(float); prior.append(x); usage += x; ub[usage >= ucap] = 0
        out.append(tuple(ids[j] for j in np.nonzero(x)[0]))
    return out, time.time() - t0

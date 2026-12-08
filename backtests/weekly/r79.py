"""Round 79 (Q44 part 2; argv: real | real_nobb | real_qbrb): MILP-per-draw pool on the matrix re-correlated to the real role correlations (r78.recorr), with builder rules / no bring-back requirement / QB + own RB allowed. Compare with R53 base (orig matrix, builder rules).
Was Round 53 (argv: base | wide): R50 found the sim's low tiers too thin (tier 37+ beats its own p99 2.6% of the time,
WR 37+ 3.3%, vs 1%). Widen upper tails (x > median -> median + 1.35*(x - median)) for players ranked 37+ at their
position and WR/TE 13-36, then MILP optimum per draw (400 draws, builder rules) and k3 + 35% selection on that matrix.
base = the same with the original matrix. Weeks 3-6 tune, 8, 10-13 hold."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from r78 import recorr
from scipy.optimize import milp, LinearConstraint, Bounds
V = sys.argv[1]; ND = int(sys.argv[2]) if len(sys.argv) > 2 else 400; OFF = int(sys.argv[3]) if len(sys.argv) > 3 else 0
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
res = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    if V.startswith("real"): X = recorr(X, [P[i] for i in ids])
    if V == "wide":
        for p_ in ("QB", "RB", "WR", "TE", "DST"):
            k = np.nonzero(pos == p_)[0]; k = k[np.argsort(-np.array([P[ids[j]]["proj"] for j in k]))]
            for r, j in enumerate(k):
                if r >= 36 or (p_ in ("WR", "TE") and r >= 12):
                    med = np.median(X[:, j]); up = X[:, j] > med; X[up, j] = med + 1.35 * (X[up, j] - med)
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, 1, 1]
    for q in np.nonzero(pos == "QB")[0]:
        R.append(-2.0 * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if not V.endswith("nobb"): R.append(-1.0 * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST"))); rl.append(0); rh.append(np.inf)
        if V != "real_qbrb": R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q)); rl.append(-np.inf); rh.append(3)
    for d in np.nonzero(pos == "DST")[0]:
        R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(9)
    con = LinearConstraint(np.array(R), rl, rh); pool = set()
    for d in range(OFF, OFF + ND):
        r = milp(-X[d], constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1))
        if r.x is not None: pool.add(tuple(sorted(np.nonzero(r.x > .5)[0])))
    pool = list(pool); A = np.array([sum(P[ids[k]]["act"] or 0 for k in lu) for lu in pool]); T = np.stack([X[:, list(lu)].sum(1) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    for N in (150, 50):
        cap = int(np.ceil(.35 * N)); used, kept = {}, []
        for j in np.argsort(-k3):
            if len(kept) >= N: break
            if all(used.get(k, 0) < cap for k in pool[j]):
                kept.append(j)
                for k in pool[j]: used[k] = used.get(k, 0) + 1
        a = A[kept]; res[(W, N)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    res[(W, "pool")] = A.max() - bars[W]["first"]
    print(W, V, {k[1]: (round(v[0], 1) if isinstance(v, tuple) else round(v, 1)) for k, v in res.items() if k[0] == W}, flush=True)
for N in (150, 50):
    t = [res[(W, N)][0] for W in (3, 4, 5, 6)]; h = [res[(W, N)][0] for W in (8, 10, 11, 12, 13)]
    print(f"{V} n {N}: tune {np.mean(t):+.1f} | hold {' '.join(f'{x:+.1f}' for x in h)} mean {np.mean(h):+.1f} | top-0.1% hold {sum(res[(W, N)][1] for W in (8, 10, 11, 12, 13))}")
print(V, "pool best vs 1st", {W: round(res[(W, 'pool')], 1) for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)})

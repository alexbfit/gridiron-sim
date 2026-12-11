"""Round 55 (argv: base | corr). corr = raise QB-own WR/TE sim correlation to the realized level from R54 (mate rank 0/1/2+: 0.37/0.32/0.24) keeping each mate's mean and sd. Selection: k3 + 35% cap vs sim-derived exposures (cap_i = clip(1.5 x player's share of per-draw optimal lineups, 5%, 60%)).
Forked from Round 53 (argv: base | wide): R50 found the sim's low tiers too thin (tier 37+ beats its own p99 2.6% of the time,
WR 37+ 3.3%, vs 1%). Widen upper tails (x > median -> median + 1.35*(x - median)) for players ranked 37+ at their
position and WR/TE 13-36, then MILP optimum per draw (400 draws, builder rules) and k3 + 35% selection on that matrix.
base = the same with the original matrix. Weeks 3-6 tune, 8, 10-13 hold."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
V = sys.argv[1]; ND = int(sys.argv[2]) if len(sys.argv) > 2 else 400
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
res = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    if V == "wide":
        for p_ in ("QB", "RB", "WR", "TE", "DST"):
            k = np.nonzero(pos == p_)[0]; k = k[np.argsort(-np.array([P[ids[j]]["proj"] for j in k]))]
            for r, j in enumerate(k):
                if r >= 36 or (p_ in ("WR", "TE") and r >= 12):
                    med = np.median(X[:, j]); up = X[:, j] > med; X[up, j] = med + 1.35 * (X[up, j] - med)
    if V == "corr":
        tgt = (0.37, 0.32, 0.24)
        for q in np.nonzero(pos == "QB")[0]:
            mt = [j for j in np.nonzero((team == team[q]) & np.isin(pos, ["WR", "TE"]))[0] if P[ids[j]]["proj"] >= 6]
            mt.sort(key=lambda j: -P[ids[j]]["proj"]); zq = (X[:, q] - X[:, q].mean()) / (X[:, q].std() + 1e-9)
            for r, j in enumerate(mt):
                m, sd = X[:, j].mean(), X[:, j].std(); zm = (X[:, j] - m) / (sd + 1e-9); rho = np.corrcoef(zq, zm)[0, 1]; t = tgt[min(r, 2)]
                if rho >= t: continue
                for lam in np.linspace(0, 1.5, 151):
                    if (rho + lam) / np.sqrt(1 + 2 * lam * rho + lam ** 2) >= t: break
                y = zm + lam * zq; y = (y - y.mean()) / y.std(); X[:, j] = np.maximum(m + sd * y, X[:, j].min())
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, 1, 1]
    for q in np.nonzero(pos == "QB")[0]:
        R.append(-2.0 * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST"))); rl.append(0); rh.append(np.inf)
        R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q)); rl.append(-np.inf); rh.append(3)
    for d in np.nonzero(pos == "DST")[0]:
        R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(9)
    con = LinearConstraint(np.array(R), rl, rh); pool = set()
    for d in range(ND):
        r = milp(-X[d], constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1))
        if r.x is not None: pool.add(tuple(sorted(np.nonzero(r.x > .5)[0])))
    pool = list(pool); freq = np.zeros(n)
    for lu in pool: freq[list(lu)] += 1
    freq /= len(pool); A = np.array([sum(P[ids[k]]["act"] or 0 for k in lu) for lu in pool]); T = np.stack([X[:, list(lu)].sum(1) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    for N, S in ((150, "c35"), (50, "c35"), (150, "sx"), (50, "sx")):
        capv = np.full(n, np.ceil(.35 * N)) if S == "c35" else np.ceil(np.clip(1.5 * freq, .05, .60) * N); used, kept = {}, []
        for j in np.argsort(-k3):
            if len(kept) >= N: break
            if all(used.get(k, 0) < capv[k] for k in pool[j]):
                kept.append(j)
                for k in pool[j]: used[k] = used.get(k, 0) + 1
        a = A[kept]; res[(W, N, S)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    res[(W, "pool")] = A.max() - bars[W]["first"]
    print(W, V, len(pool), {k[1:]: (round(v[0], 1) if isinstance(v, tuple) else round(v, 1)) for k, v in res.items() if k[0] == W}, flush=True)
for N, S in ((150, "c35"), (50, "c35"), (150, "sx"), (50, "sx")):
    t = [res[(W, N, S)][0] for W in (3, 4, 5, 6)]; h = [res[(W, N, S)][0] for W in (8, 10, 11, 12, 13)]
    print(f"{V} {S} n {N}: tune {np.mean(t):+.1f} | hold {' '.join(f'{x:+.1f}' for x in h)} mean {np.mean(h):+.1f} | top-0.1% hold {sum(res[(W, N, S)][1] for W in (8, 10, 11, 12, 13))}")
print(V, "pool best vs 1st", {W: round(res[(W, 'pool')], 1) for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)})

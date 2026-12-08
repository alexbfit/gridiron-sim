"""Round 23 (leave one rule out; argv[1] = all | nobring | stack1 | te2 | qbrb). Was round 22b: same sim draws, MILP optimum per draw with the builder's stacking rules (stack 2, bring-back, no QB+own RB,
no DST vs own players, max TE 1) vs with none. Then the builder's selection (k3, 35% exposure cap), n 150 and 50."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
V = sys.argv[1]
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
res = {}
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; S0 = 2000
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S0, P[i]["proj"], np.float32)
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([dr(i) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    base = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; lo = [9, 0, 1, 2, 3, 1, 1]; hi = [9, 50000, 1, 3, 4, 2, 1]
    R, rl, rh = list(base), list(lo), list(hi)
    hi_te = list(hi); hi_te[5] = 2 if V == "te2" else 1; rh = hi_te
    for q in np.nonzero(pos == "QB")[0]:
        r = -(1.0 if V == "stack1" else 2.0) * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"])); R.append(r); rl.append(0); rh.append(np.inf)          # stack 2
        if V != "nobring": r = -1.0 * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST")); R.append(r); rl.append(0); rh.append(np.inf)                       # bring-back
        if V != "qbrb": r = 1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q); R.append(r); rl.append(-np.inf); rh.append(3)                # no QB + own RB
    for d in np.nonzero(pos == "DST")[0]:
        r = 1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d); R.append(r); rl.append(-np.inf); rh.append(9)                # no DST vs own players
    cons = {V: LinearConstraint(np.array(R), rl, rh)}
    for cn, con in cons.items():
        pool = set()
        for d in range(1000):
            r = milp(-X[(d + int(os.environ.get("OFF", 0))) % S0], constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1))
            if r.x is not None: pool.add(tuple(sorted(np.nonzero(r.x > .5)[0])))
        pool = list(pool); A = np.array([sum(P[ids[k]]["act"] or 0 for k in lu) for lu in pool]); T = np.stack([X[:, list(lu)].sum(1) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
        for N in (150, 50):
            cap = int(np.ceil(.35 * N)); used, kept = {}, []
            for j in np.argsort(-k3):
                if len(kept) >= N: break
                if all(used.get(k, 0) < cap for k in pool[j]):
                    kept.append(j)
                    for k in pool[j]: used[k] = used.get(k, 0) + 1
            a = A[kept]; res[(W, cn, N)] = [(a.max() - f["first"], int((a >= f["top01"]).sum()), int((a >= f["first"] - .005).sum())) for f in fields[W]]
        res[(W, cn, "pool")] = A.max() - bars[W]["first"]
    print(W, {k[1:]: round(v[0][0] if isinstance(v, list) else v, 1) for k, v in res.items() if k[0] == W}, flush=True)
json.dump({f"{k[0]}|{k[1]}|{k[2]}": v for k, v in res.items()}, open(f"{C}/relax23_{V}_{os.environ.get('OFF', 0)}.json", "w"))
for cn in (V,):
    for N in (150, 50):
        t = [res[(W, cn, N)][0][0] for W in (3, 4, 5, 6)]; h = [res[(W, cn, N)][0][0] for W in (8, 10, 11, 12, 13)]; hf = [x for W in (8, 10, 11, 12, 13) for x in res[(W, cn, N)]]
        print(f"{cn:5} n {N:3}: tune {np.mean(t):+6.1f} | hold {' '.join(f'{x:+6.1f}' for x in h)} mean {np.mean(h):+6.1f} | 1st {sum(x[2] > 0 for x in hf)}/{len(hf)} top-0.1% {sum(x[1] for x in hf)}")
    print(f"{cn:5} whole pool best vs 1st: " + " ".join(f"wk{W} {res[(W, cn, 'pool')]:+.1f}" for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)))

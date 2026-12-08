"""Round 25 controls (argv: mode top2|top3|top4|rand3|all, seed, draw offset). Was round 24c: QB stack game forced per draw, drawn from the sim's top-3 games by P(top game); all builder rules;
selection k3 + 35% cap with per-game quotas (none / equal thirds / proportional). Was round 22b: same sim draws, MILP optimum per draw with the builder's stacking rules (stack 2, bring-back, no QB+own RB,
no DST vs own players, max TE 1) vs with none. Then the builder's selection (k3, 35% exposure cap), n 150 and 50."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
MODE, SEED, OFF = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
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
    hi_te = list(hi); hi_te[5] = 1; rh = hi_te
    for q in np.nonzero(pos == "QB")[0]:
        r = -2.0 * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"])); R.append(r); rl.append(0); rh.append(np.inf)          # stack 2
        r = -1.0 * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST")); R.append(r); rl.append(0); rh.append(np.inf)                       # bring-back
        r = 1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q); R.append(r); rl.append(-np.inf); rh.append(3)                # no QB + own RB
    for d in np.nonzero(pos == "DST")[0]:
        r = 1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d); R.append(r); rl.append(-np.inf); rh.append(9)                # no DST vs own players
    gl = sorted(set(P[i]["game"] for i in ids)); gx = np.array([gl.index(P[i]["game"]) for i in ids])
    Gs = np.stack([X[:, (gx == g) & (pos != "DST")].sum(1) for g in range(len(gl))], 1); ptop = np.bincount(Gs.argmax(1), minlength=len(gl)) / len(Gs)
    rng = np.random.default_rng(SEED)
    if MODE.startswith("top"): top3 = np.argsort(-ptop)[:int(MODE[3:])]; w3 = ptop[top3] / ptop[top3].sum()
    elif MODE == "rand3": top3 = rng.choice(len(gl), 3, replace=False); w3 = np.full(3, 1 / 3)
    else: top3 = np.arange(len(gl)); w3 = np.full(len(gl), 1 / len(gl))
    pool, tag = {}, {}
    for d in range(1000):
        g = int(rng.choice(top3, p=w3)); qrow = ((pos == "QB") & (gx == g)).astype(float)
        con = LinearConstraint(np.array(R + [qrow]), rl + [1], rh + [1])
        r = milp(-X[(d + OFF) % S0], constraints=con, integrality=np.ones(n), bounds=Bounds(0, 1))
        if r.x is not None: lu = tuple(sorted(np.nonzero(r.x > .5)[0])); pool[lu] = g
    tag = list(pool.values()); pool = list(pool); A = np.array([sum(P[ids[k]]["act"] or 0 for k in lu) for lu in pool]); T = np.stack([X[:, list(lu)].sum(1) for lu in pool], 1); k3 = T.mean(0) + 3 * T.std(0)
    for cn, quota in (("no quota", None),):
        for N in (150, 50):
            cap = int(np.ceil(.35 * N)); used, kept, gc = {}, [], collections.Counter()
            for j in np.argsort(-k3):
                if len(kept) >= N: break
                if quota and gc[tag[j]] >= int(np.ceil(quota[tag[j]] * N)): continue
                if all(used.get(k, 0) < cap for k in pool[j]):
                    kept.append(j); gc[tag[j]] += 1
                    for k in pool[j]: used[k] = used.get(k, 0) + 1
            a = A[kept]; res[(W, cn, N)] = [(a.max() - f["first"], int((a >= f["top01"]).sum()), int((a >= f["first"] - .005).sum())) for f in fields[W]]
        res[(W, cn, "pool")] = A.max() - bars[W]["first"]
    print(W, {k[1:]: round(v[0][0] if isinstance(v, list) else v, 1) for k, v in res.items() if k[0] == W}, flush=True)
print("MODE", MODE, SEED, OFF)
for cn in ("no quota",):
    for N in (150, 50):
        t = [res[(W, cn, N)][0][0] for W in (3, 4, 5, 6)]; h = [res[(W, cn, N)][0][0] for W in (8, 10, 11, 12, 13)]; hf = [x for W in (8, 10, 11, 12, 13) for x in res[(W, cn, N)]]
        print(f"{cn:5} n {N:3}: tune {np.mean(t):+6.1f} | hold {' '.join(f'{x:+6.1f}' for x in h)} mean {np.mean(h):+6.1f} | 1st {sum(x[2] > 0 for x in hf)}/{len(hf)} top-0.1% {sum(x[1] for x in hf)}")
    print(f"{cn:5} whole pool best vs 1st: " + " ".join(f"wk{W} {res[(W, cn, 'pool')]:+.1f}" for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)))

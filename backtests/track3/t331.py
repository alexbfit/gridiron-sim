"""T3-31 (queue Q47): re-test the frozen n-150 lead hcA (T3-17) on the 2024-25 synthetic classic slates (t330_build).
Per week and seed (7/11/13): the live-like 400 from the roadmap gen.py recipe (score (0.6 proj + 0.4 p85) x (1 + 0.15 N
sd/proj), MILP with builder rules for an 8-man lineup: QB + 2 own WR/TE, bring-back 1, no QB + own RB, TE 1 (+0 FLEX), max
4 per team, salary <= 46,600, min-uniq 3, usage cap 35% of 400). c35 = k3 + 35%; hcA = + climbed on draws 0-999.
Grading: hindsight optimum on actual points (same positions + salary, no stack rules); gap of best-of-n to it, lineups
within 10 points of it, and gap to the rules-legal optimum. argv: season."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
SEASON = int(sys.argv[1]); CAP = 46600
data = pickle.load(open(f"{C}/synth_{SEASON}.pkl", "rb"))
def ok8(c, P):
    ps = [P[i] for i in c]; qb = [p for p in ps if p["pos"] == "QB"]
    if len(qb) != 1: return False
    qb = qb[0]; cnt = {k: sum(p["pos"] == k for p in ps) for k in ("RB", "WR", "TE")}
    if not (2 <= cnt["RB"] <= 3 and 3 <= cnt["WR"] <= 4 and cnt["TE"] == 1 and len(ps) == 8): return False
    if sum(p["salary"] for p in ps) > CAP: return False
    if sum(1 for p in ps if p["team"] == qb["team"] and p["pos"] in ("WR", "TE")) < 2: return False
    if sum(1 for p in ps if p["team"] == qb["opp"]) < 1: return False
    if any(p["team"] == qb["team"] and p["pos"] == "RB" for p in ps): return False
    from collections import Counter
    return max(Counter(p["team"] for p in ps).values()) <= 4
def base_rows(P, ids, rules=True):
    n = len(ids); pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([P[i]["salary"] for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE")]; rl = [8, 0, 1, 2, 3, 1]; rh = [8, CAP, 1, 3, 4, 1]
    if rules:
        for t in set(team): R.append((team == t).astype(float)); rl.append(0); rh.append(4)
        for q in np.nonzero(pos == "QB")[0]:
            e = (np.arange(n) == q).astype(float)
            R.append(-2.0 * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
            R.append(-1.0 * e + (team == opp[q])); rl.append(0); rh.append(np.inf)
            R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    return csr_matrix(np.array(R)), np.array(rl, float), np.array(rh, float)
def gen(P, M, ids, seed, n_cand=400):
    X = np.stack([M[i] for i in ids], 1).astype(float); n = len(ids); proj = np.array([P[i]["proj"] for i in ids])
    p85 = np.percentile(X, 85, 0); sd = X.std(0); base = .6 * proj + .4 * p85; A0, rl, rh = base_rows(P, ids)
    rng = np.random.default_rng(seed); mu = 8 - 3; ucap = round(.35 * n_cand); prior, usage, ub, out = [], np.zeros(n), np.ones(n), []
    for k in range(n_cand):
        sc = base * (1 + .15 * rng.standard_normal(n) * sd / np.maximum(proj, 1)); act_ = []
        while True:
            A = vstack([A0] + ([csr_matrix(np.array([prior[j] for j in act_]))] if act_ else [])); lo = np.concatenate([rl, np.full(len(act_), -np.inf)]); hi = np.concatenate([rh, np.full(len(act_), mu)])
            r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub))
            if r.x is None: break
            xx = (r.x > .5).astype(float); bad = [j for j, pv in enumerate(prior) if pv @ xx > mu and j not in act_]
            if not bad: break
            act_ += bad
        if r.x is None: break
        x = (r.x > .5).astype(float); prior.append(x); usage += x; ub[usage >= ucap] = 0; out.append(tuple(sorted(ids[j] for j in np.nonzero(x)[0])))
    return out
def k3v(t): return t.mean() + 3 * t.std()
def climb(c, t, D, P, bypos):
    cur = k3v(t)
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            for r in bypos[P[i]["pos"]]:
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > CAP: continue
                v = k3v(t - D[i] + D[r])
                if v > best[0] + 1e-6:
                    cc = c[:k] + [r] + c[k + 1:]
                    if ok8(cc, P): best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D[c[k]] + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
out = {}; VS = ("c35", "hcA")
for wk, d in sorted(data.items()):
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    opt = {}
    for tag, rr in (("opt", False), ("optR", True)):
        A0, rl, rh = base_rows(P, ids, rr); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt[tag] = float(actv @ (r.x > .5))
    bypos = {}
    for i in ids: bypos.setdefault(P[i]["pos"], []).append(i)
    D = {i: M[i][:1000].astype(float) for i in ids}
    for s in SEEDS:
        t0 = time.time(); L = gen(P, M, ids, s); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); Ls = set(L)
        cl = {climb(list(L[j]), T[:1000, j].copy(), D, P, bypos) for j in range(len(L))}; U = L + [c for c in cl if c not in Ls]; TU = tot(U, M); kU = TU.mean(0) + 3 * TU.std(0)
        for N in (150, 50):
            for V, (Z, sc) in dict(c35=(L, k3), hcA=(U, kU)).items():
                a = act([Z[j] for j in select(Z, sc, N)], P); out[(wk, s, N, V)] = (float(a.max() - opt["opt"]), int((a >= opt["opt"] - 10).sum()), float(a.max() - opt["optR"]))
        print(SEASON, wk, s, len(L), len(U), {V: round(out[(wk, s, 150, V)][0], 1) for V in VS}, {V: round(out[(wk, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(out, open(f"{C}/t331_{SEASON}.pkl", "wb"))
for N in (150, 50):
    d = np.array([[out[(w, s, N, "hcA")][m] - out[(w, s, N, "c35")][m] for m in (0, 1)] for w in data for s in SEEDS if (w, s, N, "c35") in out])
    print(f"{SEASON} n {N}: c35 gap {np.mean([out[k][0] for k in out if k[2] == N and k[3] == 'c35']):+.1f} hcA {np.mean([out[k][0] for k in out if k[2] == N and k[3] == 'hcA']):+.1f} | paired gap {d[:,0].mean():+.2f} t {d[:,0].mean()/(d[:,0].std(ddof=1)/np.sqrt(len(d))):+.1f} w{(d[:,0]>0).sum()}/l{(d[:,0]<0).sum()} | within-10 {d[:,1].mean():+.2f} t {d[:,1].mean()/(d[:,1].std(ddof=1)/np.sqrt(len(d))+1e-9):+.1f}")

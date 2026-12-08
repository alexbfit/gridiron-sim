"""T3-41: T3-37 on the T3-40 variance-aware synthetic set (SYN=synthv). T3-37: T3-31 with more variants and saved pools: c35, hcA, hcS (climb non-stack slots only), Hu2 (hcA with min-uniq 2
in the final selection), F (QB-game floor f 0.8 on the live-like 400). Pools saved to cache/weekly/t337_pools_<season>.pkl.
T3-31 doc: (queue Q47): re-test the frozen n-150 lead hcA (T3-17) on the 2024-25 synthetic classic slates (t330_build).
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
DS = os.environ.get("SYN", "synth"); data = pickle.load(open(f"{C}/{DS}_{SEASON}.pkl", "rb"))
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
def climb(c, t, D, P, bypos, stackfix=False):
    cur = k3v(t); qb = next(P[i] for i in c if P[i]["pos"] == "QB")
    fixed = {i for i in c if P[i]["pos"] == "QB" or (P[i]["team"] == qb["team"] and P[i]["pos"] in ("WR", "TE")) or P[i]["team"] == qb["opp"]} if stackfix else set()
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            if i in fixed: continue
            for r in bypos[P[i]["pos"]]:
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > CAP: continue
                v = k3v(t - D[i] + D[r])
                if v > best[0] + 1e-6:
                    cc = c[:k] + [r] + c[k + 1:]
                    if ok8(cc, P): best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D[c[k]] + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
def sel_u(cands, score, N, u, cap=.35, floor=None, P=None):
    capn = np.ceil(cap * N); used, kept, sets, g = {}, [], [], {}
    order = np.argsort(-np.asarray(score))
    def fits(j):
        s = set(cands[j]); return (not u or not any(len(s - t) < u for t in sets)) and all(used.get(i, 0) < capn for i in s) and j not in kept
    def add(j):
        kept.append(j); sets.append(set(cands[j])); q = next(P[i]["game"] for i in cands[j] if P[i]["pos"] == "QB"); g[q] = g.get(q, 0) + 1
        for i in cands[j]: used[i] = used.get(i, 0) + 1
    if floor:
        for gm, need in sorted(floor.items(), key=lambda x: -x[1]):
            for j in order:
                if g.get(gm, 0) >= need or len(kept) >= N: break
                if next(P[i]["game"] for i in cands[j] if P[i]["pos"] == "QB") == gm and fits(j): add(j)
    for j in order:
        if len(kept) >= N: break
        if fits(j): add(j)
    return kept
out = {}; VS = ("c35", "hcA", "hcS", "Hu2", "F"); pools = {}
for wk, d in sorted(data.items()):
    P, M = d["P"], d["M"]; ids = list(P); actv = np.array([P[i]["act"] for i in ids])
    A0, rl, rh = base_rows(P, ids, False); r = milp(-actv, constraints=LinearConstraint(A0, rl, rh), integrality=np.ones(len(ids)), bounds=Bounds(0, 1)); opt = float(actv @ (r.x > .5))
    bypos = {}
    for i in ids: bypos.setdefault(P[i]["pos"], []).append(i)
    D = {i: M[i][:1000].astype(float) for i in ids}
    games = sorted({P[i]["game"] for i in P}); G = np.stack([sum(M[i].astype(float) for i in P if P[i]["game"] == g) for g in games]); ptop = dict(zip(games, np.bincount(G.argmax(0), minlength=len(games)) / G.shape[1]))
    for s in SEEDS:
        t0 = time.time(); L = gen(P, M, ids, s); T = tot(L, M); Ls = set(L)
        cA = {climb(list(L[j]), T[:1000, j].copy(), D, P, bypos) for j in range(len(L))}; cS = {climb(list(L[j]), T[:1000, j].copy(), D, P, bypos, True) for j in range(len(L))}
        pools[(wk, s)] = dict(L=L, cA=list(cA), cS=list(cS))
        UA = L + [c for c in cA if c not in Ls]; US = L + [c for c in cS if c not in Ls]
        k = lambda Z: (lambda TT: TT.mean(0) + 3 * TT.std(0))(tot(Z, M)); kL, kA, kS = k(L), k(UA), k(US)
        for N in (150, 50):
            fl = {g: np.ceil(p * N * .8) for g, p in ptop.items()}
            for V, (Z, sc, u, f_) in dict(c35=(L, kL, 0, None), hcA=(UA, kA, 0, None), hcS=(US, kS, 0, None), Hu2=(UA, kA, 2, None), F=(L, kL, 0, fl)).items():
                a = act([Z[j] for j in sel_u(Z, sc, N, u, floor=f_, P=P)], P); out[(wk, s, N, V)] = (float(a.max() - opt),)
        print(SEASON, wk, s, {V: round(out[(wk, s, 150, V)][0], 1) for V in VS}, {V: round(out[(wk, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
    pickle.dump(out, open(f"{C}/t337{DS}_{SEASON}.pkl", "wb")); pickle.dump(pools, open(f"{C}/t337{DS}_pools_{SEASON}.pkl", "wb"))
for N in (150, 50):
    for V in VS[1:]:
        dd = np.array([out[(w, s, N, V)][0] - out[(w, s, N, "c35")][0] for w in data for s in SEEDS if (w, s, N, V) in out])
        print(f"{SEASON} n {N} {V} vs c35: {dd.mean():+.2f} t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f} w{(dd > 0).sum()}/l{(dd < 0).sum()}")

"""T3-38 (queue Q75): re-solve the non-stack slots at generation time. For every live candidate keep QB, his WR/TE stack
mates, the bring-back players and the DST; on draws 0-999 (split protocol) find the draws where that fixed core's total is
in its own top 10%; re-fill the other slots by MILP (builder rules, salary <= 50K) maximising each player's mean over those
draws (best fill given the stack booms). Pool = live 400 + refills; k3 + 35% on all 2,000. Compared with hcS (T3-35's
non-stack climb), n 150 / 50 and the entered 20 (every other of the 50)."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import rules
from scipy.optimize import milp, LinearConstraint, Bounds
import milp3
def k3v(t): return t.mean() + 3 * t.std()
def core(c, P):
    qb = next(P[i] for i in c if P[i]["pos"] == "QB")
    return {i for i in c if P[i]["pos"] in ("QB", "DST") or (P[i]["team"] == qb["team"] and P[i]["pos"] in ("WR", "TE")) or (P[i]["team"] == qb["opp"] and P[i]["pos"] != "DST")}
def climbS(c, t, D, P, bypos, proj):
    cur = k3v(t); fixed = core(c, P)
    for it in range(6):
        best = (cur, None); sal = sum(P[i]["salary"] for i in c)
        for k, i in enumerate(c):
            if i in fixed: continue
            for r in bypos.get(P[i]["pos"], []):
                if r in c or sal - P[i]["salary"] + P[r]["salary"] > 50000: continue
                v = k3v(t - D.get(i, proj[i]) + D[r])
                if v > best[0] + 1e-6:
                    cc = c[:k] + [r] + c[k + 1:]
                    if rules(cc, P)["ok"]: best = (v, (k, r))
        if best[1] is None: break
        k, r = best[1]; t = t - D.get(c[k], proj[c[k]]) + D[r]; c = c[:k] + [r] + c[k + 1:]; cur = best[0]
    return tuple(sorted(c))
VS = ("c35", "hcS", "refill", "refill+hcS"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = milp3.setup(P, M); ids, XA = S["ids"], S["X"][:1000]; col = {i: k for k, i in enumerate(ids)}
    con = LinearConstraint(S["R"], S["rl"], S["rh"])
    ok_ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    bypos = {}
    for i in ok_ids: bypos.setdefault(P[i]["pos"], []).append(i)
    D = {i: np.asarray(M[i], np.float64)[:1000] for i in ok_ids}; proj = {i: np.full(1000, P[i]["proj"]) for i in P}
    for s in SEEDS:
        t0 = time.time(); L = [tuple(sorted(c)) for c in live(W, s, M)]; Ls = set(L); T = tot(L, M)
        cS = {climbS(list(L[j]), T[:1000, j].copy(), D, P, bypos, proj) for j in range(len(L))}
        RF = set()
        for c in L:
            fx = [col[i] for i in core(c, P) if i in col]
            if len(fx) < 4: continue
            ct = XA[:, fx].sum(1); m = ct >= np.quantile(ct, .9); obj = XA[m].mean(0)
            lb = np.zeros(S["n"]); lb[fx] = 1
            r = milp(-obj, constraints=con, integrality=np.ones(S["n"]), bounds=Bounds(lb, 1))
            if r.x is not None: RF.add(tuple(sorted(ids[k] for k in np.nonzero(r.x > .5)[0])))
        pools = {"c35": L, "hcS": L + [c for c in cS if c not in Ls], "refill": L + [c for c in RF if c not in Ls], "refill+hcS": L + [c for c in RF | cS if c not in Ls]}
        for V, U in pools.items():
            TU = tot(U, M); kU = TU.mean(0) + 3 * TU.std(0); AU = act(U, P)
            for N in (150, 50):
                kept = select(U, kU, N); out[(W, s, N, V)] = grade(W, AU[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, AU[kept[0:40:2]])
        print(W, s, len(RF), {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, {V: round(out[(W, s, 50, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t338.pkl", "wb")); summary(out, VS, Ns=(150, 50, 20))

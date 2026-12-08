"""T3-01: the modelled field as the candidate pool. The builder's field sampler (pre-lock projected ownership) makes 20K
field-like lineups per week (rng seeds 7/11/13 = the 3 seeds). Each lineup is scored against the sim and the best 150/50
picked with the 35% cap. Variants:
 c35    live 400 baseline (k3 + 35%), builder seeds 7/11/13
 fk3    field pool, k3
 fwin   field pool, # sim draws where the lineup is the top lineup of the 20K pool (ties by k3)
 ft01   field pool, # draws above that draw's top-0.1% line of the pool itself
 *R     same, only lineups that pass the builder's stacking rules
 u_t01  live 400 + rule-passing field pool, ft01 score"""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from contest_sim import sample_field
from lib import rules
VS = ("c35", "fk3", "fwin", "ft01", "fk3R", "fwinR", "ft01R", "u_t01"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], np.float32) if i in M else np.full(S, P[i]["proj"], np.float32)
    rows = [dict(site_player_id=i, position=r["pos"], team=r["team"], opponent=r["opp"], salary=r["salary"]) for i, r in P.items()
            if r["proj"] > 0 and r["status"] not in ("OUT", "IR", "O", "D", "PUP", "SUS") and (r["own"] > 0 or r["proj"] >= 3)]
    for s in SEEDS:
        t0 = time.time()
        if s == 7: F = pickle.load(open(f"{C}/fieldgen_{W}.pkl", "rb"))["proj"]
        else: F = [list(x) for x in sample_field(rows, {i: P[i]["own"] for i in P}, 50000, 20000, np.random.default_rng(s), max_team=4)]
        F = list({tuple(sorted(map(str, x))) for x in F if len(x) == 9})
        T = np.zeros((len(F), S), np.float32)
        for k, c in enumerate(F):
            for i in c: T[k] += dr(i)
        k3 = T.mean(1) + 3 * T.std(1); A = act(F, P)
        win = np.bincount(T.argmax(0), minlength=len(F)) + 1e-4 * k3 / k3.max()
        bar = np.quantile(T, 0.999, axis=0); t01 = (T >= bar).sum(1) + 1e-4 * k3 / k3.max()
        ok = np.array([rules(list(c), P)["ok"] for c in F])
        L = live(W, s, M); TL = tot(L, M); k3L = TL.mean(0) + 3 * TL.std(0); AL = act(L, P)
        Fr = [c for c, o in zip(F, ok) if o]; U = L + Fr; TU = np.concatenate([TL.T, T[ok]]); AU = np.concatenate([AL, A[ok]])
        barU = np.quantile(T, 0.999, axis=0); kU = TU.mean(1) + 3 * TU.std(1); tU = (TU >= barU).sum(1) + 1e-4 * kU / kU.max()
        for N in (150, 50):
            for V, (cands, sc, AA) in dict(c35=(L, k3L, AL), fk3=(F, k3, A), fwin=(F, win, A), ft01=(F, t01, A),
                                          fk3R=(Fr, k3[ok], A[ok]), fwinR=(Fr, win[ok], A[ok]), ft01R=(Fr, t01[ok], A[ok]), u_t01=(U, tU, AU)).items():
                kept = select(cands, sc, N); out[(W, s, N, V)] = grade(W, AA[kept])
        print(W, s, len(F), int(ok.sum()), "pool best", round(A.max() - BARS[W]["first"], 1), {V: round(out[(W, s, 150, V)][0], 1) for V in VS}, f"{time.time()-t0:.0f}s", flush=True)
pickle.dump(out, open(f"{C}/t301.pkl", "wb")); summary(out, VS)

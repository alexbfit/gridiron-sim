"""T3-50 (Q101 follow-up): are the sim's joint tails too thin? Per 2026 week: the real hindsight optimum (DK rules only, and
under builder stack rules) vs the distribution of per-draw optimums over 300 sim draws (seed-7 matrix). If the real optimum
sits high in the sim's optimum distribution week after week, the sim's slate-level tails are too thin. argv: weeks."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from milp3 import setup, solve
for W in map(int, sys.argv[1:]):
    b, P, M = week(W); res = {}
    for nm, st, bk in (("dk", 0, 0), ("rules", 2, 1)):
        S = setup(P, M, st, bk); a = np.array([P[i]["act"] or 0 for i in S["ids"]]); t0 = time.time()
        ro = a[list(solve(S, a))].sum(); opt = []
        for d in range(0, 2000, 2000 // 300):
            x = S["X"][d]; opt.append(x[list(solve(S, x))].sum())
        opt = np.array(opt); res[nm] = dict(real=ro, sim=opt)
        print(f"wk {W} {nm}: real opt {ro:.1f} | sim opt p10 {np.percentile(opt,10):.0f} p50 {np.median(opt):.0f} p90 {np.percentile(opt,90):.0f} max {opt.max():.0f} | real pct {(opt < ro).mean():.2f} | 1st {BARS[W]['first']:.1f} pct {(opt < BARS[W]['first']).mean():.2f} {time.time()-t0:.0f}s", flush=True)
    pickle.dump(res, open(f"{C}/t350_{W}.pkl", "wb"))

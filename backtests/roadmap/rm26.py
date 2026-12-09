"""RM26 (new idea from RM25): the sim's team means look too compressed (actual team pts ~ 1.26 x sim team mean, se .14;
weeks 4-6 1.25, 8-13 1.39). Lab test: shift each player's draws by share_i * g * (team mean - slate avg team mean),
share_i = player's sim mean / team sim mean, then k3 + 35% on the live 400. g in 0 / .15 / .26 / .40.
Seeds 7/11/13, tune 3-6, hold 8, 10-12. n 150, n 50, Sunday 20 (build 50, keep[0:40:2])."""
import os, sys, json, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy, bars, fields, C
GS = (0, .15, .26, .40)
def job(arg):
    W, s = arg
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    cands = [tuple(c) for c in b["cands"] if len(c) == 9]
    mu = {i: np.asarray(M[i], float).mean() for i in M}; tm = {}
    for i in M: tm[P[i]["team"]] = tm.get(P[i]["team"], 0) + max(mu[i], 0)
    avg = np.mean(list(tm.values()))
    A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); res = {}
    for g in GS:
        def dr(i):
            if i not in M: return np.full(S, P[i]["proj"])
            t = tm[P[i]["team"]]; return np.asarray(M[i], float) + (max(mu[i], 0) / t if t > 0 else 0) * g * (t - avg)
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0); o = np.argsort(-k3)
        for N, lab in ((150, "150"), (50, "50"), (50, "sun20")):
            sel, _ = greedy(o, cands, N); sel = sel[0:40:2] if lab == "sun20" else sel
            a = A[sel]; res[(lab, g)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    return W, s, res
if __name__ == "__main__":
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(4) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    pickle.dump(out, open(os.path.dirname(os.path.abspath(__file__)) + "/rm26.pkl", "wb"))
    for lab in ("150", "50", "sun20"):
        for g in GS:
            r = []
            for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                m = [np.mean([out[(W, s)][(lab, g)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s)][(lab, g)][1] for W in ws for s in (7, 11, 13))
                d = [np.mean([out[(W, s)][(lab, g)][0] - out[(W, s)][(lab, 0)][0] for s in (7, 11, 13)]) for W in ws]
                r.append(f"{sp} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t:2} wk+ {sum(x > 1e-9 for x in d)} wk- {sum(x < -1e-9 for x in d)}")
            print(f"{lab:5} g={g:.2f} " + " | ".join(r))

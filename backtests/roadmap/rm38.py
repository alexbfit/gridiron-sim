"""RM38 (Q120 gf15/gf22 = generated and ranked on the game-pace-corrected matrix, gfmat.py; Q113 objective mix, Q114 gen-time usage block, Q117 max 4 per game): gen.py variants vs the live-rule pools
(gen_W_s_400), each ranked by k3 + 35% on the stored draws. Seeds 7/11/13, tune 3-6, hold 8, 10-12.
Variants: w80 / w40 (proj weight in the candidate objective, live 60), p95 (ceiling p95 instead of p85), g4 (max 4 per game),
blk50 / blkX (gen-time usage block 50% / none, live 35%). Also reports the share of kept-50 lineups with 5+ from one game."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy, bars, fields, C
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; VS = ["base"] + (sys.argv[1:] or ["gf22", "gf15", "w80", "w40", "p95", "blk50"])
def run(W, s, V):
    f = f"{G}/gen_{W}_{s}_400{'' if V == 'base' else '_' + V}.pkl"
    if not os.path.exists(f): return None
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    cands = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
    if V.startswith("gf"):   # Q120: rank on the same corrected matrix the pool was generated on
        from gfmat import corrected; M = corrected(W, int(V[2:]) / 100, P, M)
    dr = {i: (np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])) for c in cands for i in c}
    A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
    T = np.stack([sum(dr[i] for i in c) for c in cands], 1); o = np.argsort(-(T.mean(0) + 3 * T.std(0))); res = {}
    for N, lab in ((150, "150"), (50, "50"), (50, "sun20")):
        sel, _ = greedy(o, cands, N); sel = sel[0:40:2] if lab == "sun20" else sel; a = A[sel]
        g5 = np.mean([max(np.unique([P[i]["game"] for i in cands[j]], return_counts=True)[1]) >= 5 for j in sel])
        res[lab] = (a.max() - bars[W]["first"], sum(int((a >= f_["top01"]).sum()) for f_ in fields[W]), a.mean(), g5)
    return res
if __name__ == "__main__":
    out = {(W, s, V): run(W, s, V) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13, 17, 19) for V in VS}
    for lab in ("150", "50", "sun20"):
        for V in VS:
            r = []
            for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                ok = [(W, s) for W in ws for s in (7, 11, 13, 17, 19) if out[(W, s, V)] and out[(W, s, "base")]]
                if not ok: r.append(f"{sp} n/a"); continue
                g = np.mean([out[(W, s, V)][lab][0] for W, s in ok]); d = np.array([out[(W, s, V)][lab][2] - out[(W, s, "base")][lab][2] for W, s in ok])
                dg = np.array([out[(W, s, V)][lab][0] - out[(W, s, "base")][lab][0] for W, s in ok])
                t = sum(out[(W, s, V)][lab][1] for W, s in ok); g5 = np.mean([out[(W, s, V)][lab][3] for W, s in ok])
                r.append(f"{sp} k={len(ok):2d} gap {g:+.1f} (d {dg.mean():+.1f}) d_avg {d.mean():+.1f} (+{(d>0).sum()}/-{(d<0).sum()}) top01 {t:2} 5+game {g5:.2f}")
            print(f"{lab:5} {V:5} " + " | ".join(r))

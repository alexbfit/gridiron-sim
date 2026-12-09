"""RM30b (Q82, generation + selection): gen.py pools built with the Sunday news overrides (arm all / cut) vs without (gen_W_s_400),
each ranked by k3 + 35% on that arm's own adjusted draws (as the live build would). Seeds 7/11/13, tune 3-6, hold 8, 10-12."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy, bars, fields, C
from rm30 import NEWS, kind
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; ARMS = ("none", "all", "cut")
def run(W, s, V):
    f = f"{G}/gen_{W}_{s}_400{'' if V == 'none' else '_news' + V}.pkl"
    if not os.path.exists(f): return None
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    cands = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
    dr = {i: (np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])) for c in cands for i in c}
    if V != "none":
        for i, (a, v) in NEWS.get(W, {}).items():
            if i not in dr: continue
            k, new = kind(a, v, P[i]["proj"])
            if new == 0 or (V == "cut" and k == "boost"): continue
            m = dr[i].mean(); dr[i] = dr[i] * (new / m) if m > 0 else dr[i]
    A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
    T = np.stack([sum(dr[i] for i in c) for c in cands], 1); o = np.argsort(-(T.mean(0) + 3 * T.std(0))); res = {}
    for N, lab in ((150, "150"), (50, "50"), (50, "sun20")):
        sel, _ = greedy(o, cands, N); sel = sel[0:40:2] if lab == "sun20" else sel; a = A[sel]
        res[lab] = (a.max() - bars[W]["first"], sum(int((a >= f_["top01"]).sum()) for f_ in fields[W]), a.mean())
    return res
if __name__ == "__main__":
    out = {(W, s, V): run(W, s, V) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13) for V in ARMS}
    for lab in ("150", "50", "sun20"):
        for V in ARMS:
            r = []
            for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                ok = [(W, s) for W in ws for s in (7, 11, 13) if out[(W, s, V)] and out[(W, s, "none")]]
                if not ok: r.append(f"{sp} n/a"); continue
                g = np.mean([out[(W, s, V)][lab][0] for W, s in ok]); av = np.mean([out[(W, s, V)][lab][2] for W, s in ok])
                d = np.array([out[(W, s, V)][lab][2] - out[(W, s, "none")][lab][2] for W, s in ok]); t = sum(out[(W, s, V)][lab][1] for W, s in ok)
                r.append(f"{sp} k={len(ok):2d} gap {g:+.1f} avg {av:6.1f} d_avg {d.mean():+.1f} (+{(d>0).sum()}/-{(d<0).sum()}) top01 {t:2}")
            print(f"{lab:5} {V:4} " + " | ".join(r))

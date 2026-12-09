"""RM27: Q85 (non-starters with real projections) + Q88 (value traps: top-2% projection-over-salary residuals).
Replay pools weeks 3-13 seed 7 (players, live cands, kept). 'Did not play' proxy: act == 0 (or None) with proj >= 5 (non-DST).
Reports rates, and exposure in the live 400 and the pool's kept list; then a lab filter on the live 400 (k3 + 35%):
 drop  : remove candidates holding any flagged player (flag = Q88 top-2% residual, known pre-lock)
 shrink: flagged players' draws scaled toward the salary curve value."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy, bars, fields, C
WEEKS = range(3, 14)
def flags(P, top=.02):
    out = set(); R = {}
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        ids = [i for i, p in P.items() if p["pos"] == pos and p["proj"] and p["proj"] > 1]
        if len(ids) < 10: continue
        x = np.array([P[i]["salary"] for i in ids]); y = np.array([P[i]["proj"] for i in ids]); b = np.polyfit(x, y, 1)
        r = y - np.polyval(b, x)
        for i, v, f in zip(ids, r, np.polyval(b, x)): R[i] = (v, f)
    allr = sorted(R, key=lambda i: -R[i][0]); out = set(allr[:max(1, int(round(top * len(allr))))])
    return out, R
print("Q85/Q88 descriptive (seed 7 pools)")
tot = {"flag": [], "rest": []}; dnp = {}
for W in WEEKS:
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P = b["players"]
    F, R = flags(P); cands = [tuple(c) for c in b["cands"] if len(c) == 9]; kept = b.get("kept") or []
    kc = [tuple(cands[j]) if isinstance(j, (int, np.integer)) else tuple(j) for j in kept]
    inc = lambda i, L: sum(i in c for c in L) / max(len(L), 1)
    for i, p in P.items():
        if p["pos"] == "DST" or not p["proj"] or p["proj"] < 5 or p["act"] is None: continue
        g = "flag" if i in F else "rest"; tot[g].append((p["act"] - p["proj"], p["act"] == 0, inc(i, cands), inc(i, kc)))
        if p["act"] == 0 and (inc(i, cands) > .02 or i in F):
            dnp.setdefault(W, []).append(f"{p['name']} {p['pos']} ${int(p['salary'])} proj {p['proj']:.1f} st '{p['status']}' cand {inc(i,cands):.0%} kept {inc(i,kc):.0%}{' FLAG' if i in F else ''}")
for g, v in tot.items():
    a = np.array(v, float); print(f"  {g}: n={len(a)} resid {a[:,0].mean():+.2f} (se {a[:,0].std()/np.sqrt(len(a)):.2f}) zero rate {a[:,1].mean():.3f} mean cand share {a[:,2].mean():.3f} kept share {a[:,3].mean():.3f}")
for W, L in dnp.items():
    print(f" wk {W}: " + "; ".join(L))
if __name__ == "__main__" and os.environ.get("LAB", "1") == "1":
    from multiprocessing import Pool
    def job(arg):
        W, s = arg
        b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); F, R = flags(P)
        cands = [tuple(c) for c in b["cands"] if len(c) == 9]; A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); res = {}
        for V in ("base", "drop", "shrink"):
            def dr(i):
                d = np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
                if V == "shrink" and i in F: f = max(R[i][1], .5); d = d * f / max(d.mean(), 1e-6)
                return d
            T = np.stack([sum(dr(i) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
            if V == "drop": k3 = np.where([any(i in F for i in c) for c in cands], -1e9, k3)
            o = np.argsort(-k3)
            for N, lab in ((150, "150"), (50, "50"), (50, "sun20")):
                sel, _ = greedy(o, cands, N); sel = sel[0:40:2] if lab == "sun20" else sel; a = A[sel]
                res[(lab, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
        return W, s, res
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(4) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    for lab in ("150", "50", "sun20"):
        for V in ("base", "drop", "shrink"):
            r = []
            for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                m = [np.mean([out[(W, s)][(lab, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s)][(lab, V)][1] for W in ws for s in (7, 11, 13))
                d = [np.mean([out[(W, s)][(lab, V)][0] - out[(W, s)][(lab, "base")][0] for s in (7, 11, 13)]) for W in ws]
                r.append(f"{sp} {np.mean(m):+.1f}+/-{np.std(m):.1f} top01 {t:2} wk+ {sum(x > 1e-9 for x in d)} wk- {sum(x < -1e-9 for x in d)}")
            print(f"{lab:5} {V:6} " + " | ".join(r))

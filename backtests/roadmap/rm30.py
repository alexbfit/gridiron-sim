"""RM30 (Q82, selection part): the Sunday news overrides (run 'sun', confidence >= 0.7, latest per player; news_2026.txt).
Player level: for boosts / cuts / excludes, actual vs the base projection vs the overridden one.
Lineup level (re-rank only; generation unchanged): the replay live 400 ranked by k3 + 35% with draws scaled to the overridden mean
(exclude = drop candidates holding him) vs without. Arms: none, all, boost-only, cut-only, half (cuts + half-size boosts) (cuts include excludes and set <= 1).
Seeds 7/11/13, tune 3-6, hold 8, 10-12 (week 7/9 pools lack fields; player level uses 3-13)."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rm4 import greedy, bars, fields, C
D = os.path.dirname(os.path.abspath(__file__))
NEWS = {}
for r in open(f"{D}/news_2026.txt").read().strip().split(";"):
    w, i, a, v = r.split("|"); NEWS.setdefault(int(w), {})[i] = (a, float(v) if v else None)
def kind(a, v, base):
    if a == "exclude" or (a == "set" and v <= 1): return "cut", 0.0
    new = base * v if a == "scale" else v
    return ("boost" if new > base else "cut"), new
print("player level (act vs base proj vs overridden)")
agg = {}
for W in range(3, 14):
    P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    for i, (a, v) in NEWS.get(W, {}).items():
        if i not in P or P[i]["act"] is None: continue
        p = P[i]; k, new = kind(a, v, p["proj"]); sub = "exclude" if new == 0 else k
        agg.setdefault(sub, []).append((p["proj"], new, p["act"]))
for k, v in agg.items():
    a = np.array(v); print(f"  {k:7} n {len(a):3d} base {a[:,0].mean():5.2f} news {a[:,1].mean():5.2f} act {a[:,2].mean():5.2f} | MAE base {np.abs(a[:,2]-a[:,0]).mean():.2f} news {np.abs(a[:,2]-a[:,1]).mean():.2f}  played-0 rate {(a[:,2]==0).mean():.2f}")
from multiprocessing import Pool
ARMS = ("none", "all", "boost", "cut", "half")
def job(arg):
    W, s = arg
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    cands = [tuple(c) for c in b["cands"] if len(c) == 9]; A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); res = {}
    base = {i: (np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])) for c in cands for i in c}
    for V in ARMS:
        dr, bad = dict(base), set()
        if V != "none":
            for i, (a, v) in NEWS.get(W, {}).items():
                if i not in dr: continue
                k, new = kind(a, v, P[i]["proj"])
                if V not in ("all", "half", k): continue
                if new == 0: bad.add(i); continue
                if V == "half" and k == "boost": new = P[i]["proj"] + .5 * (new - P[i]["proj"])
                m = dr[i].mean(); dr[i] = dr[i] * (new / m) if m > 0 else dr[i]
        T = np.stack([sum(dr[i] for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
        k3 = np.where([any(i in bad for i in c) for c in cands], -1e9, k3); o = np.argsort(-k3)
        for N, lab in ((150, "150"), (50, "50"), (50, "sun20")):
            sel, _ = greedy(o, cands, N); sel = sel[0:40:2] if lab == "sun20" else sel; a = A[sel]
            res[(lab, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]), a.mean())
    return W, s, res
if __name__ == "__main__":
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(4) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    for lab in ("150", "50", "sun20"):
        for V in ARMS:
            r = []
            for sp, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                m = [np.mean([out[(W, s)][(lab, V)][0] for W in ws]) for s in (7, 11, 13)]; t = sum(out[(W, s)][(lab, V)][1] for W in ws for s in (7, 11, 13))
                av = np.mean([out[(W, s)][(lab, V)][2] for W in ws for s in (7, 11, 13)])
                d = [np.mean([out[(W, s)][(lab, V)][0] - out[(W, s)][(lab, "none")][0] for s in (7, 11, 13)]) for W in ws]
                r.append(f"{sp} gap {np.mean(m):+.1f}+/-{np.std(m):.1f} avg {av:6.1f} top01 {t:2} wk+ {sum(x > 1e-9 for x in d)} wk- {sum(x < -1e-9 for x in d)}")
            print(f"{lab:5} {V:5} " + " | ".join(r))

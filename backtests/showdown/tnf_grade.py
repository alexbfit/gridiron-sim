"""One-shot grader for the frozen TNF 12/10 variants on a replay lab (argv tag, e.g. 2026-12-10). Robust metrics per RM17:
full 10k + 4 blocks of 2.5k draws; picks in the real top 1% / 0.1%, best and 2nd-best rank, solo top-3 (rank <= 3 with no real
field copy of that lineup). Variants: live near97 u1 cap5, (a) one captain per 6-set, (c) cap5 + salary <= 49K, (d) no cap,
(e) K/DST re-correlated draws, (f) w0.5 no cap, (g) kicker refit, (j) min-uniq 2, (k) 150 stratified by margin third, (m) roadmap Q222 band: only lineups below the 97th projection percentile;
3 entries top3 / script3; 20 entries near97 / strat. (b) market tilt runs from roadmap/rm9.py, (l) from resim_sd.py + r161.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R, stratlib as S
from select_lab import pick
from near28 import near_multi
from r83 import recorr
from r88 import wnear
tag = sys.argv[1]
z0 = R.load(tag); pl, X0 = replay.load_inputs(tag); X0 = X0[:10000]; mc = z0["model_copies"]; rc = z0["real_copies"]; N = rc.sum(); L = z0["L"]
def kfix(X):
    X = X.copy(); mu = np.array([p["proj"] for p in pl], np.float32)
    for i, p in enumerate(pl):
        if p["pos"] == "K":
            imp = (p["proj"] - 0.7) / 0.33; new = 0.20 * imp + 4.0; X[:, i] *= new / max(X[:, i].mean(), 0.1); mu[i] = new
    z = dict(z0); z["mean"] = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); return X, z
def one_cpt(order, z, n):
    out, six = [], set()
    for j in order:
        s6 = frozenset(z["L"][j].tolist())
        if s6 in six: continue
        six.add(s6); out.append(int(j))
        if len(out) == n: break
    return out
mats = {"orig": (X0, z0), "kd": (recorr(X0.astype(np.float32), pl, "kd")[0], z0), "kdK": (recorr(X0.astype(np.float32), pl, "kdK")[0], z0), "kfix": kfix(X0)}
pf = mc / max(mc.sum(), 1e-9)
for mat, (X, z) in mats.items():
    agg = {}
    for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
        nr, _ = near_multi(XX, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        pr = z["mean"].argsort().argsort() / len(L); b97 = pr < .97
        arms = {"live cap5": pick(on, z, None, 150, min_uniq=1, mask=mc <= 5), "(d) no cap": pick(on, z, None, 150, min_uniq=1),
                "(m) 0-97 cap5": pick(on, z, None, 150, min_uniq=1, mask=(mc <= 5) & b97), "(m) 0-97": pick(on, z, None, 150, min_uniq=1, mask=b97)}
        if mat == "orig":
            W = wnear(XX, L, mc); ow = np.lexsort((-z["mean"], -W[.5]))
            arms.update({"(a) 1cpt/6set": one_cpt(on, z, 150), "(c) cap5 sal49": pick(on, z, None, 150, min_uniq=1, mask=(mc <= 5) & (z["sal"] <= 49000)),
                         "(f) w0.5": pick(ow, z, None, 150, min_uniq=1), "(j) u2": pick(on, z, None, 150, min_uniq=2), "(j) u2 cap5": pick(on, z, None, 150, min_uniq=2, mask=mc <= 5),
                         "(k) strat": S.strat(XX, L, z, pl, 150), "(k) strat cap5": S.strat(XX, L, z, pl, 150, mask=mc <= 5), "3 top3": pick(on, z, None, 3, min_uniq=1), "3 script3": S.script3(XX, L, z, pl),
                         "20 near97": pick(on, z, None, 20, min_uniq=1), "20 0-97": pick(on, z, None, 20, min_uniq=1, mask=b97), "3 0-97": pick(on, z, None, 3, min_uniq=1, mask=b97), "20 strat": S.strat(XX, L, z, pl, 20)})
        for k, p in arms.items():
            p = np.asarray(p); r = z["rank"][p]; o = np.argsort(r); r, p = r[o], p[o]
            agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1]) if len(r) > 1 else -1, int(((r <= 3) & (rc[p] == 0)).sum())))
    for k, v in agg.items():
        a = np.array(v); print(f"{tag} {mat:4} {k:15} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best {a[:,2].tolist()} | 2nd med {int(np.median(a[:,3]))} | solo top3 {a[:,4].sum()}", flush=True)

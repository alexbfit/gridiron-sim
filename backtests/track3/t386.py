"""T3-86: the LIVE 2026 sim's within-game role-pair correlations (pool_W matrices, weeks 3-13) vs real 2024 fit (roadmap Q157)
and real 2026 (residual = actual - sim mean, copula scale via rank within player's own draws -> normal score)."""
import os, sys, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import week  # noqa
from scipy import stats
def cat(a, b):
    pa, pb = sorted([a["pos"], b["pos"]])
    if "DST" in (pa, pb):
        d, o = (a, b) if a["pos"] == "DST" else (b, a)
        if o["pos"] == "DST": return "DST-DST"
        return f"DST-own {o['pos']}" if o["team"] == d["team"] else f"DST-opp {o['pos']}"
    return (f"same {pa}-{pb}" if a["team"] == b["team"] else f"opp {pa}-{pb}")
FIT = {}
for line in open(os.path.dirname(os.path.abspath(__file__)) + "/q157_rm.log"):
    t = line.split()
    if len(t) >= 9 and t[0] in ("opp", "same", "DST-own", "DST-opp", "DST-DST"):
        k = " ".join(t[:2]) if t[0] != "DST-DST" else t[0]; v = t[2:] if k != "DST-DST" else t[1:]; FIT[k] = (float(v[2]), float(v[3]), float(v[4]))
sim = collections.defaultdict(list); real = collections.defaultdict(list)
for W in range(3, 14):
    b, P, M = week(W); ids = [i for i in M if (P[i].get("proj") or 0) >= 3 or P[i]["pos"] == "DST"]
    X = np.stack([np.asarray(M[i], float) for i in ids], 1); Z = stats.norm.ppf((stats.rankdata(X, axis=0) - .5) / X.shape[0])
    C = np.corrcoef(Z.T); a = np.array([P[i].get("act") for i in ids], dtype=float)
    u = np.array([np.mean(X[:, k] < a[k]) + .5 * np.mean(X[:, k] == a[k]) if np.isfinite(a[k]) else np.nan for k in range(len(ids))])
    zr = stats.norm.ppf(np.clip(u, .005, .995))
    for x in range(len(ids)):
        for y in range(x + 1, len(ids)):
            px, py = P[ids[x]], P[ids[y]]
            if px["game"] != py["game"]: continue
            c = cat(px, py); sim[c].append(C[x, y])
            if np.isfinite(zr[x]) and np.isfinite(zr[y]): real[c].append((zr[x], zr[y]))
print(f"{'cat':14} {'live sim':>8} {'real26':>7} {'n26':>5} | real24 real25 SSlab")
for c in sorted(FIT, key=lambda c: -len(real[c])):
    r = np.array(real[c]); rc = np.corrcoef(r.T)[0, 1] if len(r) > 20 else np.nan
    print(f"{c:14} {np.mean(sim[c]):8.3f} {rc:7.3f} {len(r):5d} | {FIT[c][0]:6.3f} {FIT[c][1]:6.3f} {FIT[c][2]:5.2f}")

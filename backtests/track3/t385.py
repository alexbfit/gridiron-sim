"""T3-85 (roadmap Q157b at 5 seeds, track3 copy): re-sim the T3-75 labs with the role-pair correlations refit on 2024 real outcomes (q157.log real_2024 column, by category),
same SS ladders, same seed stream as the lab build; rank genlab pools (seeds 7/11/13) by k3 + 35% on old vs refit draws; grade on the
real boards (gap to 1st, top-0.1% / top-1%). 2024 = in-sample fit, 2025 = hold."""
import os, sys, glob, pickle, itertools, numpy as np, pandas as pd
from scipy import stats
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); sys.path.insert(0, B + "/roadmap")
import ssload  # noqa
sys.path.insert(0, B + "/track3"); from t3lib import select  # noqa
src = open(f"{B}/track3/t375_build.py").read(); exec(src[src.index("def cor"):src.index("YEARS = ")])
exec(open(f"{B}/roadmap/q157.py").read().split("acc = collections")[0].split("def cat")[1].join(["def cat", ""])) if False else None
def cat(a, b):
    pa, pb = sorted([a["pos"], b["pos"]])
    if "DST" in (pa, pb):
        d, o = (a, b) if a["pos"] == "DST" else (b, a)
        if o["pos"] == "DST": return "DST-DST"
        return f"DST-own {o['pos']}" if o["team"] == d["team"] else f"DST-opp {o['pos']}"
    return (f"same {pa}-{pb}" if a["team"] == b["team"] else f"opp {pa}-{pb}")
FIT = {}
for line in open(f"{B}/track3/q157_rm.log"):
    t = line.split()
    if len(t) >= 9 and t[0] in ("opp", "same", "DST-own", "DST-opp", "DST-DST"):
        k = " ".join(t[:2]) if t[0] in ("opp", "same", "DST-own", "DST-opp") else t[0]; vals = t[2:] if k != "DST-DST" else t[1:]
        FIT[k] = float(vals[2])   # real_2024
rows = {r["contest_id"]: r for r in ssload.index()}; out = {}
for f in sorted(glob.glob(f"{B}/cache/sabersim/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]
    z = ssload.field(rows[cid]); pl = z["pl"]; keep = list(P)  # lab keys = pl indices kept at build
    for i in keep:
        p = pl[i]; p["rk"] = sum(1 for j in keep if pl[j]["team"] == p["team"] and pl[j]["pos"] == p["pos"] and pl[j]["proj"] > p["proj"]); p["game"] = P[i]["game"]
    n = len(keep); R = np.eye(n)
    for a in range(n):
        for b in range(a + 1, n):
            pa, pb = pl[keep[a]], pl[keep[b]]
            if pa["game"] == pb["game"]: R[a, b] = R[b, a] = FIT.get(cat(pa, pb), cor(pa, pb))
    w, V = np.linalg.eigh(R); R = V @ np.diag(np.clip(w, 1e-3, None)) @ V.T; dd = np.sqrt(np.diag(R)); R = R / dd[:, None] / dd[None, :]
    Zs = stats.norm.cdf(np.random.default_rng(int(cid) % 2**31).standard_normal((2000, n)) @ np.linalg.cholesky(R).T)
    Xn = {}
    for k_, i in enumerate(keep):
        x = qf(pl[i])(Zs[:, k_]).astype(np.float32); mu = max(float(x.mean()), .1); Xn[i] = x * (P[i]["proj"] / mu)
    Xo = {i: np.asarray(lab["X"][i]["ss"], np.float32) for i in keep}
    for g in sorted(glob.glob(f"{B}/track3/gen/lab/genlab_{cid}_*_400_avg.pkl")):
        s = int(g.split("_")[-3])
        if s not in (7, 11, 13, 17, 19): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act_fix"] for i in c) for c in L])
        for arm, X in (("old", Xo), ("refit", Xn)):
            T = np.stack([sum(X[i] for i in c) for c in L], 1); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for m, av in sets.items(): out[(lab["date"], s, m, arm)] = (float(av.max() - lab["first"]), int((av >= lab["top01"]).sum()), int((av >= lab["top1"]).sum()))
    print(lab["date"], flush=True)
pickle.dump(out, open(f"{B}/cache/t385_q157.pkl", "wb")); print("FIT", FIT)
for N in (150, 50, 20):
    r = []
    for yr in ("2024", "2025"):
        ks = sorted({(d, s) for (d, s, m, a) in out if m == N and a == "old" and (d[:4] == yr if d[5:7] >= "08" else str(int(d[:4]) - 1) == yr)})
        dd = np.array([out[(d, s, N, "refit")][0] - out[(d, s, N, "old")][0] for d, s in ks])
        t01 = sum(out[(d, s, N, "refit")][1] - out[(d, s, N, "old")][1] for d, s in ks); t1 = sum(out[(d, s, N, "refit")][2] - out[(d, s, N, "old")][2] for d, s in ks)
        r.append(f"{yr} gap {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top.1% {t01:+d} top1% {t1:+d}")
    print(f"n {N:3} refit vs old: " + " | ".join(r))

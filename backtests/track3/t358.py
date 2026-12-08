"""T3-58 (Q118): DST choice. Audit: DST projection rank on the slate and opponent offense rank (sum of the opponent's
QB/RB/WR/TE sim means; low = weak offense) for the real 1st / top-0.1% / field sample / our kept 50 (seed 7). Then selection
arms: only candidates whose DST is among the top 6 by projection (d6) or faces one of the 6 weakest offenses (o6). Live 400,
seeds 7/11/13, k3 + 35%."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups
aud = collections.defaultdict(list); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); ds = sorted([i for i in M if P[i]["pos"] == "DST"], key=lambda i: -P[i]["proj"]); drk = {i: k for k, i in enumerate(ds)}
    off = collections.Counter()
    for i in M:
        if P[i]["pos"] in ("QB", "RB", "WR", "TE"): off[P[i]["team"]] += float(np.mean(M[i]))
    ork = {i: sorted(off.values()).index(off[P[i]["opp"]]) if P[i]["opp"] in off else 99 for i in ds}
    fl = field_lineups(W, P); fl.sort(key=lambda x: -x[1]); t01 = BARS[W]["top01"]; rng = np.random.default_rng(1)
    def dst(c): return next((i for i in c if i in drk), None)
    groups = {"first": [fl[0][0]], "top01": [x[0] for x in fl if x[1] >= t01], "field": [fl[k][0] for k in rng.choice(len(fl), 5000, replace=False)]}
    L = live(W, 7, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); groups["ours50"] = [L[j] for j in select(L, k3, 50)]
    for g, Ls in groups.items():
        for c in Ls:
            d = dst(tuple(c))
            if d is not None: aud[g].append((drk[d], ork[d]))
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        for V in ("c35", "d6", "o6"):
            okm = np.array([True if V == "c35" else (drk[dst(c)] < 6 if V == "d6" else ork[dst(c)] < 6) for c in L])
            sc = np.where(okm, k3, k3 - 1e4)
            for N in (150, 50):
                kept = select(L, sc, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
for g, v in aud.items():
    v = np.array(v); print(f"{g:7} n {len(v):5} DST proj rank mean {v[:,0].mean():.1f} (top-6 share {(v[:,0] < 6).mean():.2f}) | opp offense rank mean {v[:,1].mean():.1f} (weakest-6 share {(v[:,1] < 6).mean():.2f})")
pickle.dump(out, open(f"{C}/t358.pkl", "wb")); summary(out, ("c35", "d6", "o6"), Ns=(150, 50, 20))

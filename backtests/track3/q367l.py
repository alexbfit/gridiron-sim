"""T3-137b (Q367): same covariance stop-or-go on the t375 real-Milly copula labs (SS draws). live / ind (per-player shuffle) / team / game shuffles."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
LD = "/home/user/t375labs"; G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
ARMS = {"live": None, "ind": "ind", "team": "team", "game": "game"}
PM = {"QB": 17.70/16.90, "RB": 11.36/12.36, "WR": 11.01/10.29, "TE": 8.81/8.54, "DST": 4.10/6.28}  # 2024 act_fix / ss mean (T3-78)
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; ids = list(P); X = np.stack([lab["X"][i]["ss"] for i in ids], 1).astype(float)
    rng = np.random.default_rng(int(cid) % 99991); games = sorted({P[i]["game"] for i in ids}); gi = np.array([games.index(P[i]["game"]) for i in ids])
    Ms = {}
    for V, a in ARMS.items():
        n = X.shape[0]
        if a is None: Y = X
        elif a == "ind": Y = np.stack([X[rng.permutation(n), k] for k in range(X.shape[1])], 1)
        else:
            keys = [P[i]["team"] if a == "team" else P[i]["game"] for i in ids]; perm = {}
            Y = X.copy()
            for k, kk in enumerate(keys):
                if kk not in perm: perm[kk] = rng.permutation(n)
                Y[:, k] = X[perm[kk], k]
        Ms[V] = {i: Y[:, k] for k, i in enumerate(ids)}
    for s_ in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s_}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        for V in ARMS:
            T = tot(L, Ms[V]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]; sets['p20'] = np.concatenate([np.repeat(A[kept[:3]], 4), A[kept[3:11]]])
                for n_, a in sets.items(): out[(lab["date"], s_, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/q367l.pkl", "wb"))
for N in (150, 50, 20, 'p20'):
    for V in list(ARMS)[1:]:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks); t01 = sum(out[(d, s, N, V)][1] - out[(d, s, N, "live")][1] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d} top.1% {t01:+d}")
        print(f"n {N} {V:6} " + " | ".join(r) + f" (n {len(ks)})")

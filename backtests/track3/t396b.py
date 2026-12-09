"""T3-96b: targets in fantasy-offense terms: o05 = live sim (old SDs) opp-offense corr, o16 = live with the Q203 fix, o22 = real (R118).
T3-96 (Q250): the Q203 mechanism in the real-Milly lab. Per game and draw a factor f ~ N(0,1): team A offense x exp(b f - b^2/2),
team B offense x exp(s b f - b^2/2) (s = +1 shared / -1 opposed), each DST x exp(-c * opp side) so DSTs move against the opponent's
offense. b found by bisection so corr(team A offense+, team B offense) hits the target: 'anti' -0.25 (live sim style) vs 'real' +0.05
(the lab copula as built sits near ~0). Means kept. Re-rank genlab avg pools (5 seeds) by k3 + 35%; grade gap, top-5 mean, top-1% /
top-0.1% counts on the real Milly; 2024 | 2025."""
import os, sys, pickle, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}; cors = {}
def impose(X, P, ids, target, rng):
    Y = X.copy(); pos = np.array([P[i]["pos"] for i in ids]); team = np.array([P[i]["team"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); got = []
    for g in sorted(set(game)):
        ts = sorted(set(team[game == g]))
        if len(ts) != 2: continue
        A = np.where((team == ts[0]) & (pos != "DST") & (game == g))[0]; B = np.where((team == ts[1]) & (pos != "DST") & (game == g))[0]
        DA = np.where((team == ts[0]) & (pos == "DST"))[0]; DB = np.where((team == ts[1]) & (pos == "DST"))[0]
        f = rng.standard_normal(X.shape[0]); c0 = np.corrcoef(X[:, A].sum(1), X[:, B].sum(1))[0, 1]; s = 1.0 if target > c0 else -1.0
        def cor(b): return np.corrcoef((X[:, A] * np.exp(b * f - b * b / 2)[:, None]).sum(1), (X[:, B] * np.exp(s * b * f - b * b / 2)[:, None]).sum(1))[0, 1]
        lo, hi = 0.0, 1.0
        for _ in range(22):
            mid = (lo + hi) / 2
            if (cor(mid) - target) * s < 0: lo = mid
            else: hi = mid
        b = (lo + hi) / 2; ma = np.exp(b * f - b * b / 2); mb = np.exp(s * b * f - b * b / 2)
        Y[:, A] *= ma[:, None]; Y[:, B] *= mb[:, None]
        if len(DA): Y[:, DA] *= (1 / mb * np.mean(mb))[:, None] ** .5   # DST against the opponent's offense (soft), mean-renormalized
        if len(DB): Y[:, DB] *= (1 / ma * np.mean(ma))[:, None] ** .5
        got.append((c0, cor(b)))
    return Y, np.mean(got, 0)
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; ids = list(P); X = np.stack([lab["X"][i]["ss"] for i in ids], 1).astype(float)
    Ms = {"base": {i: X[:, k] for k, i in enumerate(ids)}}
    for arm, tg in (("o05", .05), ("o16", .16), ("o22", .22)):
        Y, cc = impose(X, P, ids, tg, np.random.default_rng(int(cid) % 99991)); Ms[arm] = {i: Y[:, k] for k, i in enumerate(ids)}; cors[(lab["date"], arm)] = cc
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        for V, M in Ms.items():
            T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), float(np.sort(a)[-5:].mean()), int((a >= lab["top1"]).sum()), int((a >= lab["top01"]).sum()))
pickle.dump((out, cors), open(f"{C}/t396b.pkl", "wb"))
print("team corr base -> imposed:", {a: np.round(np.mean([v for (d, aa), v in cors.items() if aa == a], 0), 3).tolist() for a in ("o05", "o16", "o22")})
for N in (150, 50, 20):
    for V, B in (("o16", "o05"), ("o22", "o05"), ("o22", "o16")):
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "base" and d.startswith(yr)})
            g = np.array([out[(d, s, N, V)][0] - out[(d, s, N, B)][0] for d, s in ks]); t5 = np.array([out[(d, s, N, V)][1] - out[(d, s, N, B)][1] for d, s in ks])
            h1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, B)][2] for d, s in ks); h01 = sum(out[(d, s, N, V)][3] - out[(d, s, N, B)][3] for d, s in ks)
            r.append(f"{yr} gap {g.mean():+.2f} top5 {t5.mean():+.2f} (t {t5.mean()/(t5.std(ddof=1)/np.sqrt(len(t5))+1e-9):+.1f}) top1% {h1:+d} top.1% {h01:+d}")
        print(f"n {N} {V} vs {B}: " + " | ".join(r))

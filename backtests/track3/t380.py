"""T3-82 (Q199): combine the two T3-76/77 hold-out survivors: QB-game floor f 1.2 and per-game common draw factor g 0.15
(T3-77 construction, same rng). Arms: live, floor1.2, g0.15, both (floor computed on the g draws). 5 seeds, 2024 | 2025."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t347.py")).read(); exec(src[src.index("def fsel"):src.index("FS = ")])
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
NS = int(sys.argv[3]) if len(sys.argv) > 3 else 0; F = float(sys.argv[1]) if len(sys.argv) > 1 else 1.2; GS = float(sys.argv[2]) if len(sys.argv) > 2 else .15
ARMS = ("live", "floor", "g", "both")
def ptop_of(M, P):
    games = sorted({P[i]["game"] for i in P}); Gm = np.stack([sum(M[i].astype(float) for i in P if P[i]["game"] == g) for g in games])
    return dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1]))
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; ids = list(P); X = np.stack([lab["X"][i]["ss"] for i in ids], 1).astype(float)
    rng = np.random.default_rng(int(cid) % 99991 + 1000 * NS); games = sorted({P[i]["game"] for i in ids}); gi = np.array([games.index(P[i]["game"]) for i in ids])
    for _ in range(3 if NS == 0 else 0): rng.standard_normal(X.shape)   # T3-77 drew i0.2/.35/.5 first: NS 0 reproduces its g0.15 draws
    Y = X * np.exp(GS * rng.standard_normal((X.shape[0], len(games)))[:, gi] - GS * GS / 2)
    Ms = {i: X[:, k] for k, i in enumerate(ids)}; Mg = {i: Y[:, k] for k, i in enumerate(ids)}; pt = {"s": ptop_of(Ms, P), "g": ptop_of(Mg, P)}
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, Ms); k3 = T.mean(0) + 3 * T.std(0); Tg = tot(L, Mg); k3g = Tg.mean(0) + 3 * Tg.std(0)
        for N in (150, 50):
            sel = {"live": select(L, k3, N), "g": select(L, k3g, N),
                   "floor": fsel(L, k3, N, P, {g_: np.ceil(p * N * F) for g_, p in pt["s"].items()}),
                   "both": fsel(L, k3g, N, P, {g_: np.ceil(p * N * F) for g_, p in pt["g"].items()})}
            for V, kept in sel.items():
                sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t380_{F}_{GS}_{NS}.pkl", "wb"))
for N in (150, 50, 20):
    for V in ARMS[1:]:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
        print(f"n {N} {V:6} " + " | ".join(r) + f" (n {len(ks)})")

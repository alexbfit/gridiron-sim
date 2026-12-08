"""T3-76 (Q169): live classic rules re-graded on the 32 real 2024-25 Milly fields (T3-75 lab), one arm at a time vs live
(k3 + 35% on the SS-mean draws). Arms: QB-game floor f 0.8 / 1.2; k 2 / 4; cap 25 / 45%; avg-mean ranking; props-mean ranking.
2024 = tune, 2025 = hold. Pools: genlab avg, all seeds present."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t347.py")).read(); exec(src[src.index("def fsel"):src.index("FS = ")])
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
ARMS = ("live", "floor0.8", "floor1.2", "k2", "k4", "cap25", "cap45", "avg", "props")
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    games = sorted({P[i]["game"] for i in P}); Gm = np.stack([sum(Mss[i].astype(float) for i in P if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1]))
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, Mss); mu, sd = T.mean(0), T.std(0)
        Tm = {m: tot(L, {i: lab["X"][i][m] for i in P}) for m in ("avg", "props")}
        for N in (150, 50):
            sel = {"live": select(L, mu + 3 * sd, N), "k2": select(L, mu + 2 * sd, N), "k4": select(L, mu + 4 * sd, N),
                   "cap25": select(L, mu + 3 * sd, N, .25), "cap45": select(L, mu + 3 * sd, N, .45),
                   "floor0.8": fsel(L, mu + 3 * sd, N, P, {g_: np.ceil(p * N * .8) for g_, p in ptop.items()}),
                   "floor1.2": fsel(L, mu + 3 * sd, N, P, {g_: np.ceil(p * N * 1.2) for g_, p in ptop.items()})}
            for m in ("avg", "props"): sel[m] = select(L, Tm[m].mean(0) + 3 * Tm[m].std(0), N)
            for V, kept in sel.items():
                sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t376.pkl", "wb"))
for N in (150, 50, 20):
    for V in ARMS[1:]:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
        print(f"n {N} {V:9} " + " | ".join(r) + f" (n {len(ks)})")

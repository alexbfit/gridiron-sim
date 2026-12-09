"""T3-94 (Q210, selection-level): per-QB coverage floor. Top-K projected QBs (SS proj) each anchor >= ceil(m * N) of the selected
lineups (best-k3 lineups with that QB first, respecting the 35% cap), rest by k3 + 35%. Arms K6 m.03, K6 m.05, K10 m.03, plus
K6 m.03 + QB-game floor f1.2. Real Milly fields, 5 seeds, 2024 | 2025."""
import os, sys, pickle, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "t347.py")).read(); exec(src[src.index("def fsel"):src.index("FS = ")])
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
def qsel(L, score, N, qof, qbs, m, cap=.35, base=None):
    capn = np.ceil(cap * N); used, kept = {}, []; order = np.argsort(-np.asarray(score)); need = int(np.ceil(m * N))
    def ok(j): return all(used.get(i, 0) < capn for i in L[j])
    def add(j):
        kept.append(j)
        for i in L[j]: used[i] = used.get(i, 0) + 1
    for q in qbs:
        c = 0
        for j in order:
            if c >= need or len(kept) >= N: break
            if qof[j] == q and j not in kept and ok(j): add(j); c += 1
    rest = base if base is not None else order
    for j in rest:
        if len(kept) >= N: break
        if j not in kept and ok(j): add(j)
    return kept
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    qrank = sorted([i for i in P if P[i]["pos"] == "QB"], key=lambda i: -P[i]["proj"])
    games = sorted({P[i]["game"] for i in P}); Gm = np.stack([sum(Mss[i].astype(float) for i in P if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1]))
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        qof = [next(i for i in c if P[i]["pos"] == "QB") for c in L]
        T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0)
        for N in (150, 50):
            fl = fsel(L, k3, N, P, {g_: np.ceil(p * N * 1.2) for g_, p in ptop.items()})
            sel = {"live": select(L, k3, N), "K6m3": qsel(L, k3, N, qof, qrank[:6], .03), "K6m5": qsel(L, k3, N, qof, qrank[:6], .05),
                   "K10m3": qsel(L, k3, N, qof, qrank[:10], .03), "floor": fl}
            for V, kept in sel.items():
                sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t394.pkl", "wb"))
for N in (150, 50, 20):
    for V in ("K6m3", "K6m5", "K10m3", "floor"):
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
        print(f"n {N} {V:6} " + " | ".join(r) + f" (n {len(ks)})")

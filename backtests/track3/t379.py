"""T3-79 (main R157 lead: live WR upper tail ~2x too thin; T3-78 shows the same on the SS lab: WR >p90 15%/12%).
Arms: WR upper-tail stretch above the median (1.3/1.6), all-position mean scale fit on 2024 actuals (posm), and both. Re-rank genlab
pools by k3 + 35%, grade on real Milly fields 2024 (fit) | 2025 (hold). Older doc: T3-77 (Q156 follow-up): de-sharpen the sim. Roadmap Q156: SS-ladder draws are ~2x overconfident about which lineups reach the
real top 0.1% (reliability slope ~0.5). Add per-draw, per-player multiplicative noise x * exp(s z - s^2/2) (mean kept), s 0.2 /
0.35 / 0.5, and a per-draw per-game common factor version (g 0.15 / 0.3), re-rank the genlab pools by k3 + 35% on the noisier
draws and grade on the real Milly fields. 2024 | 2025, paired vs live. Saves the noisy SS matrices for q156 scoring."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
ARMS = {"live": None, "wr1.3": ("w", 1.3), "wr1.6": ("w", 1.6), "posm": ("m", 1), "posm+wr1.3": ("mw", 1.3), "wrte1.3": ("wt", 1.3)}
PM = {"QB": 17.70/16.90, "RB": 11.36/12.36, "WR": 11.01/10.29, "TE": 8.81/8.54, "DST": 4.10/6.28}  # 2024 act_fix / ss mean (T3-78)
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; ids = list(P); X = np.stack([lab["X"][i]["ss"] for i in ids], 1).astype(float)
    rng = np.random.default_rng(int(cid) % 99991); games = sorted({P[i]["game"] for i in ids}); gi = np.array([games.index(P[i]["game"]) for i in ids])
    Ms = {}
    for V, a in ARMS.items():
        if a is None: Y = X
        else:
            Y = X.copy(); pos = np.array([P[i]["pos"] for i in ids])
            if "m" in a[0]: Y = Y * np.array([PM.get(p, 1.0) for p in pos])
            if "w" in a[0]:
                sel = (pos == "WR") | ((pos == "TE") & ("t" in a[0])); med = np.median(Y[:, sel], 0); Z = Y[:, sel]
                Y[:, sel] = np.where(Z > med, med + (Z - med) * a[1], Z)
        Ms[V] = {i: Y[:, k] for k, i in enumerate(ids)}
    for s_ in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s_}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        for V in ARMS:
            T = tot(L, Ms[V]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s_, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t379.pkl", "wb"))
for N in (150, 50, 20):
    for V in list(ARMS)[1:]:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
        print(f"n {N} {V:6} " + " | ".join(r) + f" (n {len(ks)})")

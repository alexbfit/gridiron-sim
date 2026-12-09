"""T3-81 (Q194 + T3-80): template-share pools on the 32 real Milly fields. Base = genlab avg pool (400); rule pools from genlab2
(stk3 = QB + 3 own WR/TE, g5 = 5+ from the QB's game, wr13 = generated on draws with the WR upper tail x1.3). Arms: s15 / s30 =
replace the last 15% / 30% of the base pool with the first rule candidates; s100 = rule pool alone. Ranked by live k3 + 35% on SS
draws (wr13 also ranked on the widened draws: 'wrr'). Seeds 7/11/13, 2024 fit | 2025 hold, paired vs base."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
RULES = sys.argv[1].split(",") if len(sys.argv) > 1 else ["stk3", "g5", "wr13"]
def widen(X, P, ids, k=1.3):
    Y = X.copy(); s_ = np.array([P[i]["pos"] == "WR" for i in ids]); med = np.median(Y[:, s_], 0); Z = Y[:, s_]
    Y[:, s_] = np.where(Z > med, med + (Z - med) * k, Z); return Y
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; ids = list(P); Mss = {i: lab["X"][i]["ss"] for i in P}
    Xw = widen(np.stack([Mss[i].astype(float) for i in ids], 1), P, ids); Mw = {i: Xw[:, k] for k, i in enumerate(ids)}
    for s in (7, 11, 13, 17, 19):
        gb = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(gb): continue
        Lb = [tuple(sorted(c)) for c in pickle.load(open(gb, "rb"))["cands"]]; pools = {"base": (Lb, Mss)}
        for r in RULES:
            gr = (glob.glob(f"{G}/genlab_{cid}_{s}_*_avg_{r}.pkl") or [None])[0]
            if gr is None: continue
            Lr = [tuple(sorted(c)) for c in pickle.load(open(gr, "rb"))["cands"]]
            for sh in (15, 30):
                k = round(len(Lb) * sh / 100); L = list(dict.fromkeys(Lb[:len(Lb) - k] + Lr[:k])); pools[f"{r}_s{sh}"] = (L, Mss)
            if len(Lr) >= 300: pools[f"{r}_s100"] = (Lr, Mss)
            if r.startswith("wr"): pools[f"{r}_s100wrr"] = (Lr, Mw); pools[f"{r}_s30wrr"] = (pools[f"{r}_s30"][0], Mw)
        for V, (L, M) in pools.items():
            A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t378.pkl", "wb"))
arms = sorted({v for (_, _, _, v) in out} - {"base"})
for N in (150, 50, 20):
    for V in arms:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == V and d.startswith(yr)})
            if len(ks) < 3: r.append(f"{yr} n/a"); continue
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "base")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "base")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d} (n {len(ks)})")
        print(f"n {N} {V:12} " + " | ".join(r))

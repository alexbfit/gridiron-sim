"""T3-75: SaberSim Milly real-field lab (2024-25). Pools from genlab.py (offline builder copy on the 50/50 mean, seeds
7/11/13), ranked by k3 + 35% on draws with SaberSim means (ss), props means (props) or 50/50 (avg). Gap to the real 1st place,
top-0.1% / top-1% hits, best place; n 150 / 50 / entered 20. Paired vs ss (SaberSim plays the role of 'our' projection)."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}; VS = ("ss", "props", "avg")
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; yr = lab["date"][:4]
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        for V in VS:
            M = {i: lab["X"][i][V] for i in P}; T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items():
                    out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()), int(1 + (lab["pts"] > a.max()).sum()), yr)
pickle.dump(out, open(f"{C}/t375.pkl", "wb"))
for N in (150, 50, 20):
    for yr in ("2024", "2025"):
        ks = sorted({(d, s) for (d, s, n_, V) in out if n_ == N and V == "ss" and d.startswith(yr)})
        if not ks: continue
        line = []
        for V in VS:
            g = np.array([out[(d, s, N, V)][0] for d, s in ks]); t01 = sum(out[(d, s, N, V)][1] for d, s in ks); t1 = sum(out[(d, s, N, V)][2] for d, s in ks)
            first = sum(out[(d, s, N, V)][0] >= 0 for d, s in ks); pl = np.median([out[(d, s, N, V)][3] for d, s in ks])
            dd = g - np.array([out[(d, s, N, "ss")][0] for d, s in ks])
            line.append(f"{V} gap {g.mean():+.1f} (vs ss {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f}) top0.1% {t01} top1% {t1} 1st {first} med place {pl:.0f}")
        print(f"n {N} {yr} ({len(ks)} slate-seeds): " + " | ".join(line))

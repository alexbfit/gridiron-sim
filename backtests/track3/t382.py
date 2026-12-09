"""T3-84: how to pick the entered 20 from the n50 build, on the real Milly fields (5 seeds). Live = kept50[0:40:2].
Arms: sel20 = select(L, k3, 20) directly (35% cap at 20); top20 = kept50[:20]; cap50 = select(L, k3, 20, cap .5);
cap25 = select(..., 20, .25)."""
import os, sys, pickle, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, np, C  # noqa
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    for s in (7, 11, 13, 17, 19):
        g = f"{G}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0); k50 = select(L, k3, 50)
        sel = {"live": k50[0:40:2], "top20": k50[:20], "sel20": select(L, k3, 20), "cap50": select(L, k3, 20, .5), "cap25": select(L, k3, 20, .25)}
        for V, kept in sel.items():
            a = A[kept]; out[(lab["date"], s, 20, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
pickle.dump(out, open(f"{C}/t382.pkl", "wb"))
for V in ("top20", "sel20", "cap50", "cap25"):
    r = []
    for yr in ("2024", "2025"):
        ks = sorted({(d, s) for (d, s, n_, v) in out if v == "live" and d.startswith(yr)})
        dd = np.array([out[(d, s, 20, V)][0] - out[(d, s, 20, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, 20, V)][2] - out[(d, s, 20, "live")][2] for d, s in ks)
        r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
    print(f"n 20 {V:6} " + " | ".join(r) + f" (n {len(ks)})")

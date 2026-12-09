"""Q236 classic: injury-tag tie-break on k3 in the T3-75 real-Milly lab, 5 seeds. score = k3 + eps * (#Q - #promoted), eps .5 / 2, anti = -eps 2."""
import os, sys, pickle, glob, numpy as np, warnings; warnings.filterwarnings("ignore")
from multiprocessing import Pool
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); import injtags as J
src = open(f"{D}/t3lib.py").read(); exec(src[src.index("def tot"):src.index("def act(")]); exec(src[src.index("def select"):src.index("def grade")])
ARMS = {"base": 0, "e0.5": .5, "e2": 2, "anti2": -2}; PD = "/home/user/t375p/pools"
def run(f):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}; y, w = J.wk(lab["date"]); out = {}
    tg = {i: (1 if J.tag(y, w, P[i]["team"], P[i]["name"]) == "Q" else 0) - (1 if P[i]["pos"] in ("RB", "WR", "TE") and J.promoted(y, w, P[i]["team"], P[i]["pos"], P[i]["name"]) == "promoted" else 0) for i in P}
    for s in (7, 11, 13, 17, 19):
        g = f"{PD}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]
        A = np.array([sum((P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0 for i in c) for c in L])
        T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0); tb = np.array([sum(tg[i] for i in c) for c in L], float)
        for N in (150, 50):
            for V, e in ARMS.items():
                kept = select(L, k3 + e * tb, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()), float(np.sort(a)[-5:].mean()), float(tb[kept].mean()))
    return out
if __name__ == "__main__":
    out = {}
    with Pool(4) as p:
        for o in p.imap_unordered(run, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): out.update(o)
    pickle.dump(out, open(f"{D}/q236c.pkl", "wb"))
    for N in (150, 50, 20):
        for V in list(ARMS)[1:]:
            r = []
            for yr in ("2024", "2025"):
                ks = sorted({(d, s) for (d, s, n, v) in out if n == N and v == "base" and d.startswith(yr)})
                d5 = np.array([out[(d, s, N, V)][2] - out[(d, s, N, "base")][2] for d, s in ks])
                t1 = sum(out[(d, s, N, V)][1] - out[(d, s, N, "base")][1] for d, s in ks); t01 = sum(out[(d, s, N, V)][0] - out[(d, s, N, "base")][0] for d, s in ks)
                mt = np.mean([out[(d, s, N, V)][3] - out[(d, s, N, "base")][3] for d, s in ks])
                r.append(f"{yr} top5 {d5.mean():+.2f} top1% {t1:+d} top.1% {t01:+d} dtag/lu {mt:+.2f}")
            print(f"n {N:3} {V:5} | " + " | ".join(r))

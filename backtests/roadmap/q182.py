"""Q182: QB-game floor level by slate size on the T3-75 real-Milly lab (32 Sundays 2024-25), 5 seeds, n 150/50/20.
Floor f in {0, .5, .8, 1.2} x slate size bucket (<=10, 11-12, 13+ games). Fit 2024, hold 2025. Actuals = act_fix."""
Needs t3lib.py and t347.py from backtests/track3 on branch claude/project-thread-dc3taf copied beside it; pools from research/t375/pools.tar in /home/user/t375p.
import os, sys, pickle, glob, numpy as np
from multiprocessing import Pool
D = os.path.dirname(os.path.abspath(__file__))
src = open(f"{D}/t3lib.py").read(); exec(src[src.index("def tot"):src.index("def act(")]); exec(src[src.index("def select"):src.index("def grade")])
src = open(f"{D}/t347.py").read(); exec(src[src.index("def fsel"):src.index("FS = ")])
FS = (0, .5, .8, 1.2); PD = "/home/user/t375p/pools"
def run(f):
    lab = pickle.load(open(f, "rb")); cid = lab["cid"]; P = lab["P"]; Mss = {i: lab["X"][i]["ss"] for i in P}
    games = sorted({P[i]["game"] for i in P}); Gm = np.stack([sum(Mss[i].astype(float) for i in P if P[i]["game"] == g) for g in games])
    ptop = dict(zip(games, np.bincount(Gm.argmax(0), minlength=len(games)) / Gm.shape[1])); out = {}
    for s in (7, 11, 13, 17, 19):
        g = f"{PD}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]
        A = np.array([sum((P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0 for i in c) for c in L])
        T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0)
        for N in (150, 50):
            for fl in FS:
                kept = select(L, k3, N) if fl == 0 else fsel(L, k3, N, P, {g_: np.ceil(p * N * fl) for g_, p in ptop.items()})
                sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items():
                    top5 = np.sort(a)[-5:].mean()
                    out[(lab["date"], len(games), s, n_, fl)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()), float(top5))
    return out
if __name__ == "__main__":
    out = {}
    with Pool(4) as pool:
        for o in pool.imap_unordered(run, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): out.update(o)
    pickle.dump(out, open(f"{D}/q182.pkl", "wb"))
    bk = lambda ng: "<=10" if ng <= 10 else ("11-12" if ng <= 12 else "13+")
    print("slates per bucket:", {b: len({(d) for (d, ng, s, n, fl) in out if bk(ng) == b and n == 150 and fl == 0}) for b in ("<=10", "11-12", "13+")})
    for N in (150, 50, 20):
        for b in ("<=10", "11-12", "13+", "all"):
            for fl in FS[1:]:
                r = []
                for yr in ("2024", "2025"):
                    ks = sorted({(d, ng, s) for (d, ng, s, n, v) in out if n == N and v == 0 and d.startswith(yr) and (b == "all" or bk(ng) == b)})
                    if not ks: r.append(f"{yr} -"); continue
                    dg = np.array([out[(d, ng, s, N, fl)][0] - out[(d, ng, s, N, 0)][0] for d, ng, s in ks])
                    d5 = np.array([out[(d, ng, s, N, fl)][3] - out[(d, ng, s, N, 0)][3] for d, ng, s in ks])
                    t1 = sum(out[(d, ng, s, N, fl)][2] - out[(d, ng, s, N, 0)][2] for d, ng, s in ks)
                    t01 = sum(out[(d, ng, s, N, fl)][1] - out[(d, ng, s, N, 0)][1] for d, ng, s in ks)
                    r.append(f"{yr} gap {dg.mean():+.2f} top5 {d5.mean():+.2f} (t {d5.mean()/(d5.std(ddof=1)/np.sqrt(len(d5))+1e-9):+.1f}) top1% {t1:+d} top.1% {t01:+d} n{len(ks)}")
                print(f"n {N:3} {b:5} f {fl:.1f} | " + " | ".join(r))

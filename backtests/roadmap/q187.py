"""Q187 (game theory): pair leverage. T3-75 lab (31 real Millys 2024-25), genlab pools seeds 7/11/13, SS draws.
Per pair in our pool: P_sim(both >= own p85) / field pair rate (RM43 fitted field, 20K sample, +1 smoothing).
Lineup term = mean of its top-3 log-leverage pairs. Score = z(k3) + b * z(term), b in 0 (live) / .25 / .5 / 1, 35% cap.
Grade on the real board: gap to 1st, top-0.1% / top-1% counts. Pick b on 2024, read 2025."""
import os, sys, glob, pickle, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/roadmap")
from rm43 import sample; from rmlib import select  # noqa
LABS = "/home/user/t375"; FIT = (1.5, 0.0, 0.5, 0.98, 0.03); BS = (0, .25, .5, 1.0); out = {}
z = lambda a: (a - a.mean()) / (a.std() or 1)
iu = np.triu_indices(9, 1)
for f in sorted(glob.glob(f"{LABS}/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; n = len(keys)
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); boom = X >= np.percentile(X, 85, axis=1, keepdims=True)
    pl = [dict(pos=P[k]["pos"], proj_own_mme=(P[k]["own"] if P[k]["own"] == P[k]["own"] else 0), team=P[k]["team"], opp=P[k]["opp"], sal=P[k]["salary"], proj=P[k]["proj"]) for k in keys]
    try: Lf = sample(pl, 20000, *FIT, np.random.default_rng(int(lab["cid"]) % 2**31))
    except ValueError: continue
    S = np.sort(Lf, 1); pid = (S[:, iu[0]].astype(np.int64) * n + S[:, iu[1]]).ravel(); u, c = np.unique(pid, return_counts=True); rate = dict(zip(u.tolist(), c.tolist()))
    for g in sorted(glob.glob(f"{LABS}/pools/genlab_{lab['cid']}_*_400_avg.pkl")):
        s = int(g.split("_")[-3])
        if s not in (7, 11, 13): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.sort(np.array([[pos_[i] for i in c] for c in L]), 1)
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T; k3 = T.mean(0) + 3 * T.std(0)
        a, b_ = Lj[:, iu[0]], Lj[:, iu[1]]; pb = (boom[a] & boom[b_]).mean(-1)  # (400, 36)
        fr = np.vectorize(lambda k: rate.get(int(k), 0))(a.astype(np.int64) * n + b_) + 1
        lev = np.log(pb * 20000 / fr + 1e-9); term = -np.sort(-lev, 1)[:, :3].mean(1)
        for bb in BS:
            key = z(k3) + bb * z(term)
            for N in (150, 50):
                kept = select(L, key, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for m, av in sets.items(): out[(lab["date"], s, m, bb)] = (float(av.max() - lab["first"]), int((av >= lab["top01"]).sum()), int((av >= lab["top1"]).sum()))
    print(lab["date"], flush=True)
pickle.dump(out, open(f"{B}/roadmap/q187.pkl", "wb"))
for N in (150, 50, 20):
    for bb in BS[1:]:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, m, b2) in out if m == N and b2 == 0 and d.startswith(yr)})
            dd = np.array([out[(d, s, N, bb)][0] - out[(d, s, N, 0)][0] for d, s in ks])
            t01 = sum(out[(d, s, N, bb)][1] - out[(d, s, N, 0)][1] for d, s in ks); t1 = sum(out[(d, s, N, bb)][2] - out[(d, s, N, 0)][2] for d, s in ks)
            r.append(f"{yr} gap {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top.1% {t01:+d} top1% {t1:+d}")
        print(f"n {N:3} b {bb:4} " + " | ".join(r))

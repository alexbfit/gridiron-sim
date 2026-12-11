"""Q214 (roadmap, GT): late swap against the REAL field's state at the 4pm lock. t375 labs (2024-25 Sunday mains), our kept 50 ->
the live 20 (kept[0:40:2]) and the 150, seeds 7/11/13. Early players (games before 16:00 per nfldata) are fixed at their real points;
late players are drawn from the lab's SS-ladder draws (first 1000 for decisions). Field = 20K real Milly lineups (early real + late
draws) -> per-draw 1st and top-10 bars for the full field size (q176 tail fit). Greedy same-position late swaps (salary-legal) per
lineup, objective: mean (late mean), pstat (P > mean 1st bar), p1 (P > per-draw 1st bar = leverage vs the actual leaders), p10.
Graded on real final points: gap to real 1st, top-1% / top-0.1% hits, vs no swap."""
import os, sys, glob, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, os.path.join(B, "sabersim")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa
import ssload
from rmlib import select
FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
gm = pd.read_csv("/home/user/ext/games.csv"); rows = {r["contest_id"]: r for r in ssload.index()}
def bars(S, N, k=50, r=1):
    F = S.shape[0]; top = -np.sort(-np.partition(S, F - k, 0)[F - k:], 0); u = top[-1]; beta = np.maximum(top[:-1].mean(0) - u, 1e-3)
    return u + beta * np.log(max(k * N / (F * r), 1.0))
R = []
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    g = gm[gm.gameday == lab["date"]]; late = set(g[g.gametime >= "16:00"].home_team) | set(g[g.gametime >= "16:00"].away_team)
    isl = np.array([FIX.get(P[k]["team"], P[k]["team"]) in late for k in keys])
    if isl.sum() < 10: continue
    act = np.array([P[k].get("act_fix", P[k]["act"]) or 0 for k in keys], np.float32)
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); Xd = X[:, :1000]  # (n, D)
    Xl = np.where(isl[:, None], Xd, act[:, None])  # early fixed at real, late drawn
    z = ssload.field(rows[cid]); rng = np.random.default_rng(int(cid) % 2**31); Fp = z["P"]; Fp = Fp[rng.choice(len(Fp), min(len(Fp), 20000), replace=False)]
    ok = np.array([all(int(i) in pos_ for i in r) for r in Fp]); Fj = np.array([[pos_[int(i)] for i in r] for r in Fp[ok]])
    Sf = sum(Xl[Fj[:, c]] for c in range(9)); b1 = bars(Sf, lab["entries"]); b10 = bars(Sf, lab["entries"], r=10); del Sf
    sal = np.array([P[k]["salary"] for k in keys]); pos = np.array([P[k]["pos"] for k in keys]); mu = Xd.mean(1)
    cand_late = {p: [j for j in range(len(keys)) if isl[j] and pos[j] == p and mu[j] > 1] for p in ("QB", "RB", "WR", "TE", "DST")}
    for gp in sorted(glob.glob(f"/home/user/t375/pools/genlab_{cid}_*_400_avg.pkl")):
        s = int(gp.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(gp, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T
        kept = select(L, T.mean(0) + 3 * T.std(0), 150); sets = {"20": [Lj[j] for j in kept[0:40:2]] if len(kept) >= 40 else [], "150": [Lj[j] for j in kept]}
        for nm_, lus in sets.items():
            if not lus: continue
            for obj in ("none", "mean", "pstat", "p1", "p10"):
                fin = []
                for lu in lus:
                    lu = list(lu)
                    if obj != "none":
                        def score(l):
                            v = Xl[l].sum(0)
                            return {"mean": v.mean(), "pstat": (v > b1.mean()).mean() + 1e-6 * v.mean(), "p1": (v > b1).mean() + 1e-6 * v.mean(), "p10": (v > b10).mean() + 1e-6 * v.mean()}[obj]
                        cur = score(lu)
                        for si in range(9):
                            if not isl[lu[si]]: continue
                            best = None
                            for c in cand_late[pos[lu[si]]]:
                                if c in lu or sal[lu].sum() - sal[lu[si]] + sal[c] > 50000: continue
                                l2 = lu.copy(); l2[si] = c; sc = score(l2)
                                if sc > cur + 1e-9: cur, best = sc, c
                            if best is not None: lu[si] = best
                    fin.append(act[lu].sum())
                fin = np.array(fin)
                R.append(dict(date=lab["date"], yr=lab["date"][:4], seed=s, n=nm_, obj=obj, gap=fin.max() - lab["first"], t1=int((fin >= lab["top1"]).sum()), t01=int((fin >= lab["top01"]).sum())))
    print(lab["date"], "late teams", len(late), flush=True)
    pd.DataFrame(R).to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q214.pkl"))
d = pd.DataFrame(R); b = d[d.obj == "none"].set_index(["date", "seed", "n"])
for obj in ("mean", "pstat", "p1", "p10"):
    x = d[d.obj == obj].set_index(["date", "seed", "n"]).join(b, rsuffix="_b")
    for (n, y), v in x.groupby([x.index.get_level_values(2), "yr"]):
        out = []
        for m in ("gap", "t1", "t01"):
            dd = v[m] - v[m + "_b"]; out.append(f"{m} {dd.mean():+.2f} (t {dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9):+.1f})")
        print(f"{obj:5} n{n:>3} {y}: " + "  ".join(out))

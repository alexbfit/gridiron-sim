"""RM23 (Q74): R36's modelled-field ranking (t01 = share of draws where the lineup clears the field's top-0.1% line) with
RM21's sharpened ownership. Field = jobs/contest_sim.sample_field fed own^b by position (b from RM21, fit on weeks 3-6, 8:
QB 1.83, RB 1.60, WR 1.63, TE 1.36, DST 0.77; the sampler normalises within position so only b matters). 20K lineups per
week, scored on the seed-7 draws, unweighted top-0.1% line per draw. Keys on the live 400: k3, t01_proj (cached fieldfit,
flat own), t01_sharp, t01_fit (cached), blend rank(k3)+rank(t01_sharp), and t01_rown (real ownership, oracle bound).
35% cap; n 150, n 50, Sunday 20; seeds 7/11/13; paired vs k3."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/harness")
import paths  # noqa
import numpy as np
from scipy.stats import rankdata
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/jobs")
from contest_sim import sample_field
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
B = {"QB": 1.83, "RB": 1.60, "WR": 1.63, "TE": 1.36, "DST": 0.77}
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def bar01(L, dr):
    T = np.stack([sum(dr(i) for i in c) for c in L], 0); return np.quantile(T, 0.999, axis=0)
def job(W):
    import lib
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    dr = lambda i: np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"])
    rows = [dict(site_player_id=i, position=r["pos"], team=r["team"], opponent=r["opp"], salary=r["salary"]) for i, r in P.items()
            if r["proj"] > 0 and r["status"] not in ("OUT", "IR", "O", "D", "PUP", "SUS") and (r["own"] > 0 or r["proj"] >= 3)]
    sharp = {i: max(P[i]["own"] or 0, 0.05) ** B.get(P[i]["pos"], 1.5) for i in P}
    Ls = sample_field(rows, sharp, 50000, 20000, np.random.default_rng(7), max_team=4); bs = bar01(Ls, dr)
    real_own, _ = lib.real_table(W, P); rows_r = [dict(site_player_id=i, position=r["pos"], team=r["team"], opponent=r["opp"], salary=r["salary"]) for i, r in P.items() if real_own.get(i, 0) > 0]
    br = bar01(sample_field(rows_r, real_own, 50000, 20000, np.random.default_rng(7), max_team=4), dr)
    ff = np.load(f"{C}/fieldfit_{W}.npz"); res = {}
    for s in (7, 11, 13):
        b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
        T = np.stack([sum(dr(i) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
        t = lambda bar: (T >= bar[:T.shape[0], None]).mean(0) + 1e-6 * k3
        ts = t(bs); keys = {"k3": k3, "t01_proj": t(ff["proj_bar01"]), "t01_fit": t(ff["fit_bar01"]), "t01_sharp": ts, "blend": -(rankdata(-k3) + rankdata(-ts)), "t01_rown": t(br)}
        for V, key in keys.items():
            for N in (150, 50, "sun20"):
                k = sel(key, cands, 50 if N == "sun20" else N); k = k[0:40:2] if N == "sun20" else k
                res[(s, N, V)] = A[k].max() - bars[W]["first"]
    print(W, "bars: proj", round(float(ff["proj_bar01"].mean()), 1), "sharp", round(float(bs.mean()), 1), "rown", round(float(br.mean()), 1), "fit", round(float(ff["fit_bar01"].mean()), 1), flush=True)
    return W, res
if __name__ == "__main__":
    with Pool(4) as pool: out = dict(pool.map(job, (3, 4, 5, 6, 8, 10, 11, 12)))
    for N in (150, 50, "sun20"):
        for V in ("k3", "t01_proj", "t01_fit", "t01_sharp", "blend", "t01_rown"):
            r = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                dw = np.array([np.mean([out[W][(s, N, V)] - out[W][(s, N, "k3")] for s in (7, 11, 13)]) for W in ws])
                r.append(f"{lab} {np.mean([out[W][(s, N, V)] for W in ws for s in (7, 11, 13)]):+.1f} paired {dw.mean():+.1f} (+{(dw > 1e-9).sum()}/-{(dw < -1e-9).sum()})")
            print(f"n {N!s:5} {V:9} " + " | ".join(r))

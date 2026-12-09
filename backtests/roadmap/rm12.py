"""RM12 (own idea, from RM6: the k3 pick is draw-noisy at n 50): lower-noise versions of k3 on the live 400.
 c35   : k3 = sim mean + 3 sim sd (2,000 draws), 35% cap  (baseline)
 k3p   : projected mean (exact sum of player projections, no draw noise) + 3 sim sd
 bagR  : bagged rank: average rank of k3 over 50 bootstrap resamples of the draws
 k3cov : mean + 3 sd with sd from the player covariance matrix shrunk 30% toward its diagonal-scaled target (sd noise down)
Also each on a 1,000-draw half (A) to see if the variant closes the 1,000 -> 2,000 gap (a proxy for 2,000 -> 10,000)."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.stats import rankdata
from multiprocessing import Pool
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}; ex = json.load(open(f"{C}/bars_extra.json"))
fields = {W: [bars[W]] + [v for v in ex.values() if v["week"] == W] for W in bars}
def sel(key, cands, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def keys(T, Xp, B, proj_sum, rng):
    mu, sd = T.mean(0), T.std(0); out = {"c35": mu + 3 * sd, "k3p": proj_sum + 3 * sd}
    R = np.zeros(T.shape[1])
    for _ in range(50):
        ix = rng.integers(0, T.shape[0], T.shape[0]); t = T[ix]; R += rankdata(-(t.mean(0) + 3 * t.std(0)))
    out["bagR"] = -R
    Cv = np.cov(Xp, rowvar=False); d = np.diag(np.diag(Cv)); Cs = 0.7 * Cv + 0.3 * d
    out["k3cov"] = mu + 3 * np.sqrt(np.einsum("ij,jk,ik->i", B, Cs, B))
    return out
def job(arg):
    W, s = arg; rng = np.random.default_rng(W * 100 + s)
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; S = len(next(iter(M.values())))
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); cands = [tuple(c) for c in b["cands"] if len(c) == 9]
    pid = sorted({i for c in cands for i in c}); pk = {i: k for k, i in enumerate(pid)}
    Xp = np.stack([np.asarray(M[i], float) if i in M else np.full(S, P[i]["proj"]) for i in pid], 1)
    B = np.zeros((len(cands), len(pid)))
    for j, c in enumerate(cands):
        for i in c: B[j, pk[i]] = 1
    T = Xp @ B.T; A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands]); ps = np.array([sum(P[i]["proj"] for i in c) for c in cands])
    res = {}
    for dl, sl in (("2000", slice(0, S)), ("1000", slice(0, S // 2))):
        for V, key in keys(T[sl], Xp[sl], B, ps, rng).items():
            for N in (150, 50):
                a = A[sel(key, cands, N)]; res[(dl, N, V)] = (a.max() - bars[W]["first"], sum(int((a >= f["top01"]).sum()) for f in fields[W]))
    return W, s, res
if __name__ == "__main__":
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(2) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    for dl in ("2000", "1000"):
        for N in (150, 50):
            for V in ("c35", "k3p", "bagR", "k3cov"):
                r = []
                for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                    m = [np.mean([out[(W, s)][(dl, N, V)][0] for W in ws]) for s in (7, 11, 13)]
                    dw = np.array([np.mean([out[(W, s)][(dl, N, V)][0] - out[(W, s)][("2000", N, "c35")][0] for s in (7, 11, 13)]) for W in ws])
                    r.append(f"{lab} {np.mean(m):+.1f}+/-{np.std(m):.1f} vs live {dw.mean():+.1f} (wks+ {int((dw > 1e-9).sum())}/4) top01 {sum(out[(W, s)][(dl, N, V)][1] for W in ws for s in (7, 11, 13))}")
                print(f"draws {dl} n {N:3} {V:6} " + " | ".join(r))

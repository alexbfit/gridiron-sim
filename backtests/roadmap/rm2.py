"""RM2: sim-world EV of the uniqueness tradeoff by contest size, against a modelled field made of the REAL field's lineups
(their real ownership and dupes) scored on the same pre-lock sim draws. Same keys as RM1 (k3 + lam*U, 35% cap).
For each week/seed/size: sim EV (ROI) for each lam, averaged over D draws. Pre-lock only, so 'pick lam by sim EV' is a
legal rule; its picks are then graded on real points with rm1's subsampled-field ROI and best-lineup percentile."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/harness")
import paths  # noqa
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rm1 import TAB, SIZES, LAMS, payout, table  # noqa
C = paths.cache("weekly"); HERE = os.path.dirname(os.path.abspath(__file__)); FMAX = 50000; D = 400

def field_idx(W):
    f = f"{HERE}/field_{W}.npy"
    if os.path.exists(f): return np.load(f)
    import lib
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P = b7["players"]
    fl = lib.field_lineups(W, P, n=FMAX + 5000, seed=7); ids = list(P); pos = {i: k for k, i in enumerate(ids)}
    a = np.array([[pos[i] for i in l] for l, _, _ in fl[:FMAX]], np.int32); np.save(f, a); return a

def sel(key, cands, n):
    used, kept = {}, []; cap = np.ceil(.35 * n)
    for j in np.argsort(-key):
        if len(kept) >= n: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept

def ev(ours_draws, Fs, N, n):
    """ours_draws: (D, n) our scores; Fs: (D, F) field scores. Mean ROI over draws; field rank scaled to N-n entries."""
    F = Fs.shape[1]; m = N - n; tot = 0.0
    tab = TAB[N]; cs = np.concatenate([[0], np.cumsum(tab)])
    for d in range(Fs.shape[0]):
        f = Fs[d] if m >= F else Fs[d, :m]; k = m / len(f)
        fs = -np.sort(f)[::-1]; o = ours_draws[d]
        # ranks among field+ours: field ahead (scaled) + ours ahead
        fa = np.searchsorted(fs, -o, "left") * k; ft = (np.searchsorted(fs, -o, "right") - np.searchsorted(fs, -o, "left")) * k
        oo = np.sort(o)[::-1]; oa = np.searchsorted(-oo, -o, "left"); ot = np.searchsorted(-oo, -o, "right") - oa
        hi = np.clip(fa + oa, 0, N - 1); lo = np.clip(hi + ft + ot, hi + 1, N)
        hi_i, lo_i = hi.astype(int), lo.astype(int)
        tot += ((cs[lo_i] - cs[hi_i]) / (lo_i - hi_i)).sum()
    return tot / Fs.shape[0] / (3 * n) - 1

def job(arg):
    W, s = arg
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]; ids = list(P); S = len(next(iter(M.values())))
    Mx = np.stack([np.asarray(M[i], np.float32) if i in M else np.full(S, P[i]["proj"], np.float32) for i in ids])
    rng = np.random.default_rng(7 + W); dsel = rng.choice(S, D, replace=False)
    fi = field_idx(W); rng.shuffle(fi)
    Fs = np.stack([Mx[fi[:, k], :][:, dsel] for k in range(9)]).sum(0).T  # (D, F)
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
    T = np.stack([sum(np.asarray(M[i], float) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
    U = -np.array([sum(np.log(max(P[i]["own"] or 0.1, 0.1)) for i in c) for c in cands]); U = (U - U.mean()) / U.std()
    res = {}
    for lam in LAMS:
        for N, n in SIZES:
            kept = sel(k3 + lam * U, cands, n); res[(lam, N, n)] = ev(T[dsel][:, kept], Fs, N, n)
    return W, s, res

if __name__ == "__main__":
    weeks = (3, 4, 5, 6, 8, 10, 11, 12)
    with Pool(4) as pool: pool.map(field_idx, weeks)
    with Pool(4) as pool: out = {(W, s): r for W, s, r in pool.map(job, [(W, s) for W in weeks for s in (7, 11, 13)])}
    pickle.dump(out, open(f"{HERE}/rm2.pkl", "wb"))
    for N, n in SIZES:
        print(f"--- N {N} n {n}  sim ROI (mean over week-seeds)  tune | hold")
        for lam in LAMS:
            t = np.mean([out[(W, s)][(lam, N, n)] for W in (3, 4, 5, 6) for s in (7, 11, 13)]); h = np.mean([out[(W, s)][(lam, N, n)] for W in (8, 10, 11, 12) for s in (7, 11, 13)])
            best = sum(max(LAMS, key=lambda l: out[k][(l, N, n)]) == lam for k in out)
            print(f"lam {lam:4}  tune {t*100:+7.1f}%  hold {h*100:+7.1f}%  best in {best}/24")

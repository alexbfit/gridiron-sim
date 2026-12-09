"""Roadmap round RM1 (Alex's notes 12/8, idea 2): does the best projection-vs-uniqueness tradeoff grow with contest size?
Live 400 per week/seed (7/11/13), seed-7 sim matrix, real actual points. Sort key k3 + lam * U, U = -(sum of log pre-lock
ownership of the 9 players) standardised within the week's 400 (so lam is in k3 points per sd of uniqueness), then the
builder's 35% cap. Graded against the real Play-Action field, subsampled to N entries (our n entries added), with the
Play-Action payout curve rescaled by percentile so the pool stays 85% of fees ($3 fee), ties split. ROI averaged over
R subsamples. Tune weeks 3-6, hold 8, 10-12."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from multiprocessing import Pool
C = paths.cache("weekly")
PAY = json.load(open(f"{C}/payouts.json"))["play_action"]; NPA = 198176
pa = np.zeros(NPA + 1)
for a, b, v in PAY: pa[a - 1:b] = v
cum = np.concatenate([[0], np.cumsum(pa)])
LAMS = (0, 0.5, 1, 2, 4, 8); SIZES = ((1000, 20), (10000, 20), (10000, 150), (50000, 150), (198176, 150)); R = 30

def table(N):
    """prize by rank 1..N: Play-Action prizes averaged over each 1/N percentile block, pool scaled to 0.85*3*N."""
    edges = np.round(np.arange(N + 1) * NPA / N).astype(int); t = (cum[edges[1:]] - cum[edges[:-1]])
    return t * (0.85 * 3 * N) / t.sum()

TAB = {N: table(N) for N, _ in SIZES}

def payout(ours, field, tab):
    """ours: scores of our n entries; field: other scores. Rank with ties split (all entries incl. ours)."""
    allv = np.sort(np.concatenate([ours, field]))[::-1]; N = len(allv); tab = np.concatenate([tab[:N], np.zeros(max(0, N - len(tab)))])
    cs = np.concatenate([[0], np.cumsum(tab)])
    hi = np.searchsorted(-allv, -ours, side="left"); lo = np.searchsorted(-allv, -ours, side="right")  # ranks hi..lo-1 tied
    return ((cs[lo] - cs[hi]) / (lo - hi)).sum()

def job(arg):
    W, s = arg
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    b = b7 if s == 7 else pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
    cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
    T = np.stack([sum(np.asarray(M[i], float) for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0)
    A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
    U = -np.array([sum(np.log(max(P[i]["own"] or 0.1, 0.1)) for i in c) for c in cands]); U = (U - U.mean()) / U.std()
    field = np.asarray(pickle.load(open(f"{C}/field_{W}.pkl", "rb")), float); rng = np.random.default_rng(1000 * W + s)
    res = {}
    for lam in LAMS:
        key = k3 + lam * U
        for N, n in SIZES:
            used, kept = {}, []; cap = np.ceil(.35 * n)
            for j in np.argsort(-key):
                if len(kept) >= n: break
                if all(used.get(i, 0) < cap for i in cands[j]):
                    kept.append(j)
                    for i in cands[j]: used[i] = used.get(i, 0) + 1
            ours = A[kept]; m = N - n
            if m >= len(field): r = [payout(ours, field, TAB[N])]
            else: r = [payout(ours, field[rng.choice(len(field), m, replace=False)], TAB[N]) for _ in range(R)]
            pct = (field[None, :] > ours.max()).mean()
            res[(lam, N, n)] = (np.mean(r) / (3 * n) - 1, pct, float(np.mean(U[kept])), float(np.mean(k3[kept])))
    return (W, s, res)

if __name__ == "__main__":
    jobs = [(W, s) for W in (3, 4, 5, 6, 8, 10, 11, 12) for s in (7, 11, 13)]
    with Pool(4) as pool: out = {(W, s): r for W, s, r in pool.map(job, jobs)}
    pickle.dump(out, open(f"{os.path.dirname(os.path.abspath(__file__))}/rm1.pkl", "wb"))
    for N, n in SIZES:
        print(f"--- N {N} n {n}")
        for lam in LAMS:
            row = []
            for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12))):
                roi = [np.mean([out[(W, s)][(lam, N, n)][0] for W in ws]) for s in (7, 11, 13)]
                med = np.median([out[(W, s)][(lam, N, n)][0] for W in ws for s in (7, 11, 13)])
                row.append(f"{lab} ROI {np.mean(roi)*100:+7.1f}% +/-{np.std(roi)*100:5.1f} med {med*100:+6.1f}%")
            ex = np.mean([out[k][(lam, N, n)][2] for k in out]); kk = np.mean([out[k][(lam, N, n)][3] for k in out])
            print(f"lam {lam:4} U {ex:+.2f} k3 {kk:6.1f} | " + " | ".join(row))

"""RM20 (Q66): week 13, the live 400 (seed 7) ranked by k3 + 35% on the real 10k sim draws (full file, rescaled per player to
the builder's blended matrix) vs 2k (the stored file = the first 2,000; plus the 4 other disjoint 2k blocks) vs 5k (2 blocks).
Graded on all 4 real week-13 fields: best-of-n rank (log10), gap to 1st, top-1% count; n 150, n 50, Sunday 20."""
import os, sys, gzip, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = pickle.load(gzip.open(f"{HERE}/packed/weekly/pool_13_7.pkl.gz")); P, M = p["players"], p["matrix"]
F = np.load(f"{HERE}/packed/weekly/full_13.npz"); fi = {i: k for k, i in enumerate(F["ids"])}
X = {}
for i in {i for c in p["cands"] for i in c}:
    if i in M and i in fi:
        f = F["X"][fi[i]].astype(float); a = np.asarray(M[i], float); m = f[:2000].mean(); X[i] = f * (a.mean() / m) if m else np.full(10000, a.mean())
    else: X[i] = np.full(10000, P[i]["proj"])
cands = [tuple(c) for c in p["cands"] if len(c) == 9]; T = np.stack([sum(X[i] for i in c) for c in cands], 1); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in cands])
fields = {}
for name, f in (("play_action", "DK-2026-13-main_playaction_standings.csv.gz"), ("first_down", "DK-2026-13-main_firstdown_standings_198386146.csv.gz"),
                ("front_four", "DK-2026-13-main_frontfour_standings_198394909.csv.gz"), ("freeroll", "DK-2026-13-main_tmobilefreeroll_standings_198390202.csv.gz")):
    d = pd.read_csv(paths.field(f), usecols=["Points"], low_memory=False); fields[name] = -np.sort(-d.Points.dropna().astype(float).values)
def sel(key, N):
    cap, used, kept = np.ceil(.35 * N), {}, []
    for j in np.argsort(-key):
        if len(kept) >= N: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
blocks = {"2k stored (live)": [slice(0, 2000)], "2k other blocks": [slice(k, k + 2000) for k in range(2000, 10000, 2000)], "5k": [slice(0, 5000), slice(5000, 10000)], "10k": [slice(0, 10000)]}
for N in (150, 50, "sun20"):
    for lab, sls in blocks.items():
        r = []
        for sl in sls:
            t = T[sl]; k = sel(t.mean(0) + 3 * t.std(0), 50 if N == "sun20" else N); k = k[0:40:2] if N == "sun20" else k; a = A[k]
            row = [a.max() - fields["play_action"][0], a.mean()]
            for fn, fs in fields.items(): row += [np.log10(1 + np.searchsorted(-fs, -a.max(), "left")), (a >= fs[len(fs) // 100]).sum()]
            r.append(row)
        r = np.array(r).mean(0)
        print(f"n {N!s:5} {lab:16} gap PA {r[0]:+6.1f} avg {r[1]:6.1f} | log10 best rank PA {r[2]:.2f} FD {r[4]:.2f} FF {r[6]:.2f} free {r[8]:.2f} | top-1% PA {r[3]:.1f} FD {r[5]:.1f} FF {r[7]:.1f} free {r[9]:.1f}")

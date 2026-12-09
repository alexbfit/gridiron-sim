"""Q141 diagnostic: is generation noise path dependence (MILP sequence) or jitter? Same seed, live rule as base vs w60 (identical
objective, determinism check) vs w61 (proj weight .61 instead of .60). Candidate overlap, kept-150 overlap and graded gap to 1st."""
import os, sys, pickle, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
C = paths.cache("weekly"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
for W, s in ((10, 7), (11, 7), (12, 7), (10, 11), (11, 11)):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    out = {}
    for v in ("", "_w60", "_w61"):
        f = f"{G}/gen_{W}_{s}_400{v}.pkl"
        if not os.path.exists(f): continue
        L = [tuple(sorted(c)) for c in pickle.load(open(f, "rb"))["cands"]]
        T = sum(np.asarray([M[i] for i in c], np.float32).sum(0)[None, :] for c in [()]) if False else None
        S = np.stack([np.sum([np.asarray(M[i], np.float32) for i in c], 0) for c in L], 1)
        kept = select(L, S.mean(0) + 3 * S.std(0), 150); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in L])
        out[v or "base"] = (set(L), {L[j] for j in kept}, A[kept].max() - bars[W]["first"] if "first" in bars[W] else A[kept].max(), A[kept[:50]].max())
    bL, bK, bg, b50 = out["base"]
    print(f"wk{W} s{s}: " + "  ".join(f"{k}: cand overlap {len(v[0] & bL) / 400:.2f}, kept overlap {len(v[1] & bK) / 150:.2f}, best150 {v[2]:+.1f} (base {bg:+.1f}), best50 {v[3]:.1f} (base {b50:.1f})" for k, v in out.items() if k != "base"), flush=True)

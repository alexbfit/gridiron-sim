"""Paired read of a saved round: per week-seed difference vs a baseline, mean and t, tune / hold / all. argv: pkl base var [var...]"""
import sys, pickle, numpy as np
sys.path.insert(0, '.'); from t3lib import C, TUNE, HOLD, SEEDS
o = pickle.load(open(f"{C}/{sys.argv[1]}", "rb")); o = o.get("out", o) if isinstance(o, dict) and "out" in o else o
base = sys.argv[2]
for V in sys.argv[3:]:
    for N in (150, 50):
        r = []
        for lab, ws in (("tune", TUNE), ("hold", HOLD), ("all", TUNE + HOLD)):
            k = [(W, s) for W in ws for s in SEEDS if (W, s, N, V) in o]
            for m, nm in ((0, "gap"), (1, "t01")):
                d = np.array([o[(W, s, N, V)][m] - o[(W, s, N, base)][m] for W, s in k], float)
                r.append(f"{lab} {nm} {d.mean():+.2f} t{d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-9):+.1f} w{(d > 0).sum()}/l{(d < 0).sum()}")
        print(f"{V} n {N}: " + " | ".join(r))

"""Round 54: QB stack correlation audit (Alex note: ours 0.28 vs SaberSim 0.59). Sim correlation of QB with own WR/TE
(seed-7 matrix) vs realized: correlation of (actual - proj) residuals across all QB-pass-catcher pairs, weeks 3-13.
Pairs restricted to pass catchers with proj >= 6 (real targets)."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
C = paths.cache("weekly"); sim, rq, rc, tier = [], [], [], []
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]
    qbs = [i for i in M if P[i]["pos"] == "QB" and P[i]["proj"] >= 12 and P[i].get("act") is not None]
    for q in qbs:
        mates = [i for i in M if P[i]["team"] == P[q]["team"] and P[i]["pos"] in ("WR", "TE") and P[i]["proj"] >= 6 and P[i].get("act") is not None]
        mates.sort(key=lambda i: -P[i]["proj"])
        for r, m in enumerate(mates):
            x, y = np.asarray(M[q], float), np.asarray(M[m], float)
            sim.append(np.corrcoef(x, y)[0, 1]); rq.append(P[q]["act"] - P[q]["proj"]); rc.append(P[m]["act"] - P[m]["proj"]); tier.append(min(r, 2))
sim, rq, rc, tier = map(np.array, (sim, rq, rc, tier))
print("pairs", len(sim), "sim corr mean", sim.mean().round(3))
print("realized corr (residuals)", np.corrcoef(rq, rc)[0, 1].round(3))
for t in (0, 1, 2):
    k = tier == t; print(f"mate rank {t}{'+' if t == 2 else ''}: n {k.sum()} sim {sim[k].mean():.3f} realized {np.corrcoef(rq[k], rc[k])[0, 1]:.3f}")
# bootstrap CI for realized
rng = np.random.default_rng(0); bs = [np.corrcoef(*(lambda i: (rq[i], rc[i]))(rng.integers(0, len(rq), len(rq))))[0, 1] for _ in range(2000)]
print("realized 90% CI", np.percentile(bs, [5, 95]).round(3))

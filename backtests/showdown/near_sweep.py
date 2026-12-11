"""Round 8: near-optimal threshold sweep (0.85-0.99) and a captain rule, at 150 entries, min-uniq 1, on the real labs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import rules as R, replay
from select_lab import pick
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]
    best = np.full(X.shape[0], -1e9, np.float32)
    for a in range(0, len(L), 4000): best = np.maximum(best, replay.lscores(X, L[a:a + 4000]).max(1))
    TH = (0.85, 0.90, 0.94, 0.97, 0.99); cnt = {t: np.zeros(len(L), np.int32) for t in TH}
    for a in range(0, len(L), 4000):
        T = replay.lscores(X, L[a:a + 4000])
        for t in TH: cnt[t][a:a + 4000] = (T >= t * best[:, None]).sum(0)
    proj = np.array([p["proj"] for p in pl]); top6 = np.argsort(-proj)[:6]; cptok = np.isin(L[:, 0], top6)
    for t in TH:
        o = np.lexsort((-z["mean"], -cnt[t]))
        g = R.grade(z, pick(o, z, None, 150, min_uniq=1)); g2 = R.grade(z, pick(o, z, None, 150, min_uniq=1, mask=cptok))
        print(f"{tag} near {t:.2f}: best {g['best']:>5} top1% {g['top1']:>2} | captain in top-6 proj: best {g2['best']:>5} top1% {g2['top1']:>2}")

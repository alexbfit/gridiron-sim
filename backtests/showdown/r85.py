"""Round 85: regrade R83 (real K/DST links) on robust metrics, per roadmap RM17: best-rank on real fields is close to a coin flip.
argv tag. For orig / kd / all matrices, full + 4 blocks of 2.5k draws: picks in the real top 1% and top 0.1% (by real entry count),
best rank and the drop-the-best-pick rank (2nd best). Rules near97 u1, cap5, cap5 q24."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
from r70 import q24
from r83 import recorr
tag = sys.argv[1]
z = R.load(tag); pl, X0 = replay.load_inputs(tag); X0 = X0[:10000]; mc = z["model_copies"]; N = z["real_copies"].sum()
mats = {"orig": X0, "kd": recorr(X0, pl, "kd")[0], "all": recorr(X0, pl, "all")[0]}
for mat, X in mats.items():
    agg = {}
    for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for k, p in (("near97", pick(on, z, None, 150, min_uniq=1)), ("cap5", pick(on, z, None, 150, min_uniq=1, mask=mc <= 5)), ("cap5 q24", q24(on, z, mc <= 5))):
            r = np.sort(z["rank"][np.asarray(p)]); agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
    for k, v in agg.items():
        a = np.array(v); print(f"{tag} {mat:4} {k:9} top1% {a[:,0].tolist()} mean {a[:,0].mean():.1f} | top0.1% mean {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd-best med {int(np.median(a[:,3]))}", flush=True)

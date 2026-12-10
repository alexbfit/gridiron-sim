"""Round 104 (Q87 follow-up): live kicker mean refit (0.20 x implied + 4.0 instead of 0.33 x implied + 0.7) on the 2 real labs.
Kicker draw columns scaled to the new mean, lineup means recomputed. Robust metrics like r85 (top 1% / 0.1% picks, full + 4 blocks)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
tag = sys.argv[1]
z0 = R.load(tag); pl, X0 = replay.load_inputs(tag); X0 = X0[:10000]; mc = z0["model_copies"]; N = z0["real_copies"].sum(); L = z0["L"]
def arm(fix):
    X = X0.copy(); mu = np.array([p["proj"] for p in pl], np.float32)
    if fix:
        for i, p in enumerate(pl):
            if p["pos"] == "K":
                imp = (p["proj"] - 0.7) / 0.33; new = 0.20 * imp + 4.0; f = new / max(X[:, i].mean(), 0.1); X[:, i] *= f; mu[i] = new
                print(tag, p["name"], f"implied {imp:.1f} proj {p['proj']:.1f} -> {new:.1f}")
    z = dict(z0); z["mean"] = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); return X, z
for nm, fix in (("live", 0), ("kfix", 1)):
    X, z = arm(fix); agg = {}
    for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
        nr, _ = near_multi(XX, L, fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for k, p in (("near97", pick(on, z, None, 150, min_uniq=1)), ("cap5", pick(on, z, None, 150, min_uniq=1, mask=mc <= 5))):
            r = np.sort(z["rank"][np.asarray(p)]); kc = np.mean([pl[L[j, 0]]["pos"] == "K" for j in p]); kin = np.mean([any(pl[q]["pos"] == "K" for q in L[j]) for j in p])
            agg.setdefault(k, []).append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1]), kin))
    for k, v in agg.items():
        a = np.array(v); print(f"{tag} {nm:4} {k:6} top1% {a[:,0].astype(int).tolist()} mean {a[:,0].mean():.1f} | top0.1% {a[:,1].mean():.1f} | best med {int(np.median(a[:,2]))} | 2nd med {int(np.median(a[:,3]))} | K share {a[0,4]:.2f}", flush=True)

"""T3-112 (Q331): 12/7 DAL@SEA Showdown re-sim arms t3base (13.5/10.5) / t3sd (Q203 12.5/13.0) / t3dep (Q203 + Q330 calibration pack),
common seed, packed/resim/sd/2026-12-07/<arm>. (a) player calibration: Spearman of sim means vs actual, bias by position;
(b) r161-style selection on the real field: near97 u1, cap none / 5, full 10k + 4 blocks of 2.5k: top-1% / top-0.1% picks, best rank."""
import os, sys, gzip, io, json
SD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown"); sys.path.insert(0, SD)
import numpy as np
from scipy import stats
import replay, rules as R
from select_lab import pick
from near28 import near_multi
ARMS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["t3base", "t3sd", "t3dep"]
tag = "2026-12-07"; z = R.load(tag); pl, _ = replay.load_inputs(tag); mc = z["model_copies"]; rc = z["real_copies"]; N = rc.sum()
pos = np.array([p["pos"] for p in pl]); names = [p["name"] for p in pl]
_, act, _ = replay.load_field(tag)
base = os.path.join(os.path.dirname(SD), "packed", "resim", "sd", tag)
for arm in ARMS:
    js = json.load(open(os.path.join(base, arm, "inputs.json"))); jn = js["names"]
    X0 = np.load(io.BytesIO(gzip.decompress(open(os.path.join(base, arm, "X.npy.gz"), "rb").read())))[:10000]
    X = X0[:, [jn.index(n) for n in names]]   # lab player order
    if act is not None:
        a = np.array([act.get(n, np.nan) for n in names], float); ok = ~np.isnan(a) & (X.mean(0) >= 2)
        m = X.mean(0); rho = stats.spearmanr(m[ok], a[ok])[0]
        bias = {p_: round(float((m - a)[ok & (pos == p_)].mean()), 2) for p_ in ("QB", "RB", "WR", "TE")}
        p90 = float((a[ok] > np.percentile(X[:, ok], 90, axis=0)).mean())
        print(f"{arm}: Spearman {rho:.3f} (n {ok.sum()}), bias {bias}, p90 exc {p90:.3f}")
    for c in (None, 5):
        agg = []
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
            p = np.asarray(pick(on, z, None, 150, min_uniq=1, mask=None if c is None else mc <= c)); r = np.sort(z["rank"][p])
            agg.append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
        A = np.array(agg)
        print(f"  cap {str(c):4} top1% {A[:,0].tolist()} mean {A[:,0].mean():.1f} | top0.1% {A[:,1].tolist()} | best {A[:,2].tolist()} | 2nd {A[:,3].tolist()}", flush=True)

"""Round 161 (Q204): 12/7 DAL@SEA Showdown re-simmed with base (13.5/10.5) vs candidate (12.5/13.0) game SDs (common seed,
backtests/packed/resim/sd/2026-12-07/<arm>), graded on the real field like r146: near97 u1, cap none / 5, full 10k + 4 blocks of 2.5k.
Also the 150's team split (DAL players of 6) and the arms' team-offense correlation."""
import os, sys, gzip, io, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
tag = "2026-12-07"; z = R.load(tag); pl, _ = replay.load_inputs(tag); mc = z["model_copies"]; rc = z["real_copies"]; N = rc.sum()
team = np.array([p["team"] for p in pl]); pos = np.array([p["pos"] for p in pl]); off = np.isin(pos, ["QB", "RB", "WR", "TE"])
base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packed", "resim", "sd", tag)
for arm in (sys.argv[1:] or ["base", "sd125_130"]):
    X = np.load(io.BytesIO(gzip.decompress(open(os.path.join(base, arm, "X.npy.gz"), "rb").read())))[:10000]
    t = sorted(set(team)); a, b = X[:, off & (team == t[0])].sum(1), X[:, off & (team == t[1])].sum(1)
    print(f"{arm}: team offense corr {np.corrcoef(a, b)[0, 1]:.3f}, sd {a.std():.1f}/{b.std():.1f}")
    for c in (None, 5):
        agg = []
        for XX in [X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]:
            nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
            p = np.asarray(pick(on, z, None, 150, min_uniq=1, mask=None if c is None else mc <= c)); r = z["rank"][p]; o = np.argsort(r); r, p = r[o], p[o]
            agg.append((int((r <= .01 * N).sum()), int((r <= .001 * N).sum()), int(r[0]), int(r[1])))
            if XX is X: split = np.bincount((team[z["L"][p]] == t[0]).sum(1), minlength=7)
        A = np.array(agg)
        print(f"  cap {str(c):4} top1% {A[:,0].tolist()} mean {A[:,0].mean():.1f} | top0.1% {A[:,1].tolist()} | best {A[:,2].tolist()} | 2nd {A[:,3].tolist()} | {t[0]} count 0..6 {split.tolist()}", flush=True)

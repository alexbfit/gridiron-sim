"""Q248: is the $20 65K Showdown room worth entering? Live rule near97 u1 cap5 (and no cap, u2cap5) on the 12/3 and 12/7 real fields, full 10k + 4 blocks of 2.5k draws.
Prize via merge-and-pay of our n entries into the real field with the 12/3 payout table (scaled by entries for 12/7), ties split. n = 150 / 20 / 3 (top of the order). ROI vs $20 fees."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "showdown")); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, paths
import replay, rules as R
from select_lab import pick
from near28 import near_multi
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json")))
def paytab(NF):
    ps = NF / 65666; P = np.zeros(NF + 200)
    for a, b, v in T3: P[int(round((a - 1) * ps)):int(round(b * ps))] = v
    return P
def prize(ours, fpts, P):
    allp = np.sort(np.r_[fpts, ours])[::-1]; out = []
    for s in ours:
        above = np.searchsorted(-allp, -s - 0.005, side="right"); tie = np.searchsorted(-allp, -s + 0.005, side="right") - above
        out.append(P[above:above + tie].sum() / tie)
    return np.array(out)
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; mc = z["model_copies"]; fp = z["fpts"]; NF = len(fp); P = paytab(NF)
    fieldroi = P[:NF].sum() / (20 * NF) - 1; res = {}
    for bi, XX in enumerate([X] + [X[k * 2500:(k + 1) * 2500] for k in range(4)]):
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); on = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for c in ("u1cap5", "u1", "u2cap5"):
            p = np.asarray(pick(on, z, None, 150, min_uniq=int(c[1]), mask=(mc <= 5) if "cap" in c else None))
            for n in (150, 20, 3):
                pr = prize(z["actual"][p[:n]], fp, P); res.setdefault((c, n), []).append((pr.sum() / (20 * n) - 1, (z["rank"][p[:n]] <= .01 * NF).mean() / .01))
    print(f"{tag} field {NF} entries, field ROI {fieldroi:+.1%} (pool/fees)")
    for (c, n), v in res.items():
        a = np.array(v); print(f"  {c:6} n{n:3d} ROI full {a[0,0]:+.0%} blocks {np.round(a[1:,0]*100).astype(int).tolist()} mean {a[:,0].mean():+.0%} | top-1% multiple full {a[0,1]:.2f} blocks mean {a[1:,1].mean():.2f}", flush=True)

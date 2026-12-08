"""Round 41: grade Showdown selections by gross prize won (ties with real entries split), 150 entries.
12/3: real payout table. 12/7: APPROXIMATION, the 12/3 curve scaled to a $1.11M pool and 65,359 entries."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from replay import paths
from select_lab import pick
from near28 import near_multi
T3 = json.load(open(os.path.join(paths.cache("showdown/2026-12-03"), "payouts.json")))
def table(tag, n_ent):
    if tag == "2026-12-03": tiers, sc, ps = T3, 1.0, 1.0
    else: tiers, sc, ps = T3, 1.11 / 1.2, n_ent / 65666
    pay = np.zeros(n_ent + 200)
    for a, b, v in tiers:
        lo, hi = int(round((a - 1) * ps)), int(round(b * ps)); pay[lo:hi] = v * sc
    return pay
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); sal = z["sal"]; mc = z["model_copies"]; rc = z["real_copies"]
    ents, _, _ = replay.load_field(tag); f = np.sort(np.array([e[0] for e in ents]))[::-1]; n = len(f); pay = table(tag, n)
    act = z["actual"]
    above = np.searchsorted(-f, -act - 0.005, side="right")            # entries strictly above
    tie = np.searchsorted(-f, -act + 0.005, side="right") - above       # entries tied
    cum = np.concatenate([[0], np.cumsum(pay)])
    prize = (cum[above + tie + 1] - cum[above]) / (tie + 1)              # our entry shares positions above..above+tie
    pl, X = replay.load_inputs(tag); X = X[:10000]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        for cap in (None, 5):
            for mx in (50000, 49500, 49000, 48500):
                msk = (sal <= mx) if cap is None else (mc <= cap) & (sal <= mx)
                p = np.array(pick(o, z, None, 150, min_uniq=1, mask=msk))
                agg.setdefault((cap, mx), []).append((prize[p].sum(), int((prize[p] > 0).sum()), prize[p].max()))
    print(tag, f"field {n}, pool ${pay.sum():,.0f}", "(approx table)" if tag != "2026-12-03" else "")
    for (cap, mx), v in agg.items():
        v = np.array(v); print(f"  cap {str(cap):4} sal<={mx}: won by block {[int(x) for x in v[:, 0]]} median ${np.median(v[:, 0]):,.0f} | cashes {v[:, 1].astype(int).tolist()} | top prize {[int(x) for x in v[:, 2]]}", flush=True)

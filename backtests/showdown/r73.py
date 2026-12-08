"""Round 73: Alex's rule "highest ceiling first, ownership only as a tie-break" inside near97: tie-break near-count ties by
fewest model copies instead of highest mean (and a coarse version: near-count rounded to 5% bands, then fewest copies).
Real labs, full + 4 blocks, with and without q24 and cap5."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import near_multi
from r70 import q24
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; mc = z["model_copies"]; agg = {}
    for lab, XX in [("full", X)] + [(f"b{k + 1}", X[k * 2500:(k + 1) * 2500]) for k in range(4)]:
        nr, _ = near_multi(XX, z["L"], fracs=(.97,)); v = nr[.97].astype(float); band = np.floor(v / max(1, .05 * v.max()))
        orders = {"mean-tb": np.lexsort((-z["mean"], -v)), "own-tb": np.lexsort((mc, -v)), "band+own": np.lexsort((-z["mean"], mc, -band))}
        for on, o in orders.items():
            for mn, m in (("none", None), ("cap5", mc <= 5)):
                for qn in ("off", "q24"):
                    p = pick(o, z, None, 150, min_uniq=1, mask=m) if qn == "off" else q24(o, z, m)
                    agg.setdefault((on, mn, qn), []).append(int(z["rank"][p].min()))
    for k, v in agg.items(): print(tag, *k, v, "median", int(np.median(v)), flush=True)

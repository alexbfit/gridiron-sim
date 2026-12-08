"""Round 30: real-field duplicates of our Showdown picks (near97 u1, p99 u1), full 10k and 4 blocks; plus near97 with a
cap on pre-lock modeled copies (model_copies <= 1, 3)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from near28 import orders
for tag in ("2026-12-03", "2026-12-07"):
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; rc = z["real_copies"]; mc = z["model_copies"]
    print(tag, "field", len(z["fpts"]), "| all legal lineups: median real copies", int(np.median(rc)), flush=True)
    agg = {}
    for lab, XX in [("full", X)] + [(f"b{b + 1}", X[b * 2500:(b + 1) * 2500]) for b in range(4)]:
        o = orders(z, XX)
        for on, ordr, mask in (("near97", o["near97"], None), ("p99", o["p99"], None), ("near97 mc<=3", o["near97"], mc <= 3), ("near97 mc<=1", o["near97"], mc <= 1)):
            p = np.array(pick(ordr, z, None, 150, min_uniq=1, mask=mask)); r = z["rank"][p]; j = p[np.argmin(r)]
            agg.setdefault(on, []).append((int(r.min()), float(rc[p].mean()), float((rc[p] == 0).mean()), int(rc[j]), float(mc[p].mean())))
    for on, v in agg.items():
        v = np.array(v)
        print(tag, f"{on:13} best {v[:, 0].astype(int).tolist()} (median {int(np.median(v[:, 0]))}) | real copies per pick {v[:, 1].mean():.2f}, "
              f"0-copy share {v[:, 2].mean():.0%}, copies on best pick {v[:, 3].astype(int).tolist()} | modeled copies {v[:, 4].mean():.2f}", flush=True)

"""T3-142/143 link check: Spearman links in re-sim arms (as stored, before injection) for DST-opp QB, DST-opp WR1, QB-WR1/WR2/TE1/RB1."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import t3lib
from rslib import resim
from scipy.stats import spearmanr
ARMS = sys.argv[1].split(","); acc = {}
for W in range(3, 14):
    b, P, M = t3lib.week(W); Ms = {a: resim(W, a) for a in ARMS}
    ids = [i for i in M if i in P and all(i in Ms[a] for a in ARMS)]
    rk = {i: sum(1 for j in ids if P[j]["team"] == P[i]["team"] and P[j]["pos"] == P[i]["pos"] and (P[j].get("proj") or 0) > (P[i].get("proj") or 0)) for i in ids}
    top = {(P[i]["team"], P[i]["pos"], rk[i]): i for i in ids}
    for t in {P[i]["team"] for i in ids}:
        d = top.get((t, "DST", 0)); q = top.get((t, "QB", 0)); opp = next((P[i]["opp"] for i in ids if P[i]["team"] == t), None)
        pairs = {"DST-oppQB": (d, top.get((opp, "QB", 0))), "DST-oppWR1": (d, top.get((opp, "WR", 0))), "QB-WR1": (q, top.get((t, "WR", 0))),
                 "QB-WR2": (q, top.get((t, "WR", 1))), "QB-TE1": (q, top.get((t, "TE", 0))), "QB-RB1": (q, top.get((t, "RB", 0)))}
        for k, (x, y) in pairs.items():
            if x is None or y is None: continue
            for a in ARMS: acc.setdefault((k, a), []).append(spearmanr(Ms[a][x][:2000], Ms[a][y][:2000])[0])
for k in ("DST-oppQB", "DST-oppWR1", "QB-WR1", "QB-WR2", "QB-TE1", "QB-RB1"):
    print(f"{k:11} " + "  ".join(f"{a} {np.nanmean(acc[(k, a)]):+.3f}" for a in ARMS if (k, a) in acc))

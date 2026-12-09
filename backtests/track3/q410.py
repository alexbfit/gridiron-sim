"""T3-147 (Q410): GTD kept share. Pre-lock pool tags Q / D (pool status), skill players with a live blend mean > 1 in the stored matrix.
Inactive -> actual 0. Full = props mean if present else sim mean. Live kept = blend / full. Fit act/full on wk 3-8, hold 9-13; also by props coverage."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
rows = []
for W in range(3, 14):
    b, P, M = week(W)
    for i, p in P.items():
        st = p.get("status") or ""
        if p["pos"] not in ("QB", "RB", "WR", "TE") or i not in M: continue
        bl = float(np.mean(M[i]))
        if bl <= 1: continue
        full = p["props"] if p.get("props") is not None else (p.get("sim_mean") or bl)
        rows.append(dict(W=W, st=st or "-", pos=p["pos"], bl=bl, full=full, haspr=p.get("props") is not None, act=float(p.get("act") or 0), out=p.get("act") is None or (p.get("act") or 0) == 0))
D = pd.DataFrame(rows)
for lab, m in (("wk3-8", D.W <= 8), ("wk9-13", D.W >= 9)):
    for st, g in D[m].groupby("st"):
        print(f"{lab} {st:2} n {len(g):4} zero-rate {g.out.mean():.2f}  act/full {g.act.sum()/g.full.sum():.3f}  live kept bl/full {g.bl.sum()/g.full.sum():.3f}  act/bl {g.act.sum()/g.bl.sum():.3f}  "
              + " | ".join(f"props={k}: n {len(h)} act/full {h.act.sum()/h.full.sum():.3f} bl/full {h.bl.sum()/h.full.sum():.3f}" for k, h in g.groupby("haspr")))
D.to_pickle(f"{C}/q410.pkl")

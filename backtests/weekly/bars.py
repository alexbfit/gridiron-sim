"""Top-3 bar per 2026 Play-Action week from the real standings: entries, 1st/3rd/20th scores, top-0.1% / top-1% lines,
and the top-10 lineups. -> out/bars.json, out/field_<wk>.pkl (sorted points)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, pickle, numpy as np, pandas as pd
import hx
out = {}
for W, path in sorted(hx.STANDINGS.items()):
    d = pd.read_csv(path, dtype=str, low_memory=False, usecols=['Rank', 'EntryName', 'Points', 'Lineup'])
    e = d[d.Points.notna()].copy(); e['pts'] = e.Points.astype(float); e = e.sort_values('pts', ascending=False)
    pts = e.pts.values; N = len(pts)
    top = [dict(rank=int(r), user=str(u).split(' (')[0], pts=float(p), lineup=hx.lineup_names(l) if isinstance(l, str) else None)
           for r, u, p, l in zip(e.Rank.values[:10], e.EntryName.values[:10], pts[:10], e.Lineup.values[:10])]
    out[W] = dict(entries=N, first=float(pts[0]), third=float(pts[2]), r20=float(pts[19]), r100=float(pts[99]), top01=float(pts[int(N * .001)]), top1=float(pts[int(N * .01)]),
                  top10=float(pts[int(N * .10)]), median=float(np.median(pts)), top=top)
    pickle.dump(np.sort(pts), open(f"{OUT}/field_{W}.pkl", "wb"))
    print(W, N, "1st", pts[0], "3rd", pts[2], "20th", pts[19], "top0.1%", out[W]['top01'], "top1%", out[W]['top1'], "median", out[W]['median'], flush=True)
json.dump(out, open(f"{OUT}/bars.json", "w"), indent=1)

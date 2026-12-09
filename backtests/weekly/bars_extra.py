"""Bars for the other fields of a replayed week (hx.EXTRA_FIELDS): Front Four, First Down, freeroll, Pocket Cup -> bars_extra.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
import json, numpy as np, pandas as pd
import hx
OUT = paths.cache('weekly'); out = {}
for key, (W, path) in hx.EXTRA_FIELDS.items():
    d = pd.read_csv(path, dtype=str, low_memory=False, usecols=['Points', 'Lineup'])
    pts = np.sort(d[d.Points.notna()].Points.astype(float).values)[::-1]; N = len(pts)
    out[key] = dict(week=W, entries=N, first=float(pts[0]), top01=float(pts[max(0, int(N * .001))]), top1=float(pts[int(N * .01)]))
    print(key, out[key])
json.dump(out, open(f"{OUT}/bars_extra.json", "w"), indent=1)

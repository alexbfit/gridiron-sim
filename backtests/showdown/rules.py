"""Selection rules on the replay lab (replay.py prep must have run). Shared loader + grading."""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay


def load(tag):
    d = paths.cache(f"showdown/{tag}")
    z = dict(np.load(f"{d}/lab.npz")); meta = json.load(open(f"{d}/lab.json"))
    ents, pts, own = replay.load_field(tag)
    fpts = np.sort(np.array([e[0] for e in ents]))
    z["rank"] = 1 + len(fpts) - np.searchsorted(fpts, z["actual"] + 0.005, side="right")
    z["fpts"] = fpts; z["meta"] = meta
    pl = meta["players"]
    z["pos"] = np.array([p["pos"] for p in pl]); z["team"] = np.array([p["team"] for p in pl])
    z["names"] = [p["name"] for p in pl]
    return z


def grade(z, picks):
    picks = np.asarray(picks, int); r = z["rank"][picks]; N = len(z["fpts"])
    return dict(n=len(picks), best=int(r.min()), win=int((r == 1).sum()), top10=int((r <= 10).sum()),
                top01=int((r <= max(1, N // 1000)).sum()), top1=int((r <= N // 100).sum()), avg=float(z["actual"][picks].mean()))


def describe(z, j):
    L = z["L"][j]; n = z["names"]
    return f"CPT {n[L[0]]} | " + ", ".join(n[i] for i in L[1:])

"""Role-pair rank-correlation tables: REAL (mean over the _sc 2024 synthetic X, built on real 2024-25 role correlations) and LIVE (12/7 live-pipeline as-of re-sim). Saves cache/showdown/r170_tables.pkl."""
import os, sys, gzip, io, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, replay
from scipy.stats import rankdata
def roles(pos, tm, proj):
    r = []
    for j in range(len(pos)):
        p = pos[j]
        if p in ("WR", "RB", "TE"):
            same = sorted([k for k in range(len(pos)) if pos[k] == p and tm[k] == tm[j]], key=lambda k: -proj[k]); r.append(p + ("1" if same.index(j) == 0 else "2"))
        else: r.append(p)
    return r
def key(ra, rb, same): return tuple(sorted([ra, rb])) + ("same" if same else "opp",)
def table(X, pos, tm, proj, out):
    C = np.corrcoef(np.apply_along_axis(rankdata, 0, X).T); r = roles(pos, tm, proj)
    for a in range(len(pos)):
        for b in range(a + 1, len(pos)): out[key(r[a], r[b], tm[a] == tm[b])].append(C[a, b])
if __name__ == "__main__":
    real = collections.defaultdict(list); live = collections.defaultdict(list)
    G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_sc_2024.pkl"), "rb"))
    for g, v in sorted(G.items()): table(v["X"], [p["pos"] for p in v["pl"]], [p["team"] for p in v["pl"]], [p["proj"] for p in v["pl"]], real)
    pl, _ = replay.load_inputs("2026-12-07"); X = np.load(io.BytesIO(gzip.decompress(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packed/resim/sd/2026-12-07/base_asof/X.npy.gz"), "rb").read())))[:10000]
    table(X, [p["pos"] for p in pl], [p["team"] for p in pl], [p["proj"] for p in pl], live)
    T = dict(real={k: float(np.mean(v)) for k, v in real.items()}, live={k: float(np.mean(v)) for k, v in live.items()})
    pickle.dump(T, open(os.path.join(paths.cache("showdown"), "r170_tables.pkl"), "wb")); print(len(T["real"]), len(T["live"]), set(T["real"]) - set(T["live"]))

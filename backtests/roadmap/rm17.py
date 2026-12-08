"""RM17 (Q29 + Q50): the Showdown package near97 cap5 x {q24 one captain per 6-set: off/on} x {market tilt: none/full},
on 12/3 and 12/7 (full 10k + 4 blocks of 2.5k). Q50 robustness: best rank, best after dropping the best pick, after dropping
the best two, picks in the real top 1%, and real copies per pick. 12/3 market: KC -1.5, 43.5 -> KC share 0.517; 12/7 SEA -6,
51 -> DAL share 0.441."""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/showdown"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import brentq
from scipy.special import softmax
import replay, rules as R
from rm7 import pick
MKT = {"2026-12-03": ("KC", 0.517), "2026-12-07": ("DAL", 0.441)}
def tilt(sh, tgt):
    g = lambda t: softmax(t * (sh - sh.mean())) @ sh - tgt
    t = brentq(g, -150, 150) if g(-150) * g(150) < 0 else (-150 if abs(g(-150)) < abs(g(150)) else 150)
    return softmax(t * (sh - sh.mean())) * len(sh)
for tag, (A, ms) in MKT.items():
    z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; L = z["L"]; mc = z["model_copies"]; rc = z["real_copies"]; team = np.array([p["team"] for p in pl])
    N = len(z["fpts"]); res = collections.defaultdict(list)
    for lab, sl in [("full", slice(0, 10000))] + [(f"b{k+1}", slice(k * 2500, (k + 1) * 2500)) for k in range(4)]:
        XX = X[sl]; a = XX[:, team == A].sum(1); sh = a / (a + XX[:, team != A].sum(1)); S = len(XX)
        best = np.full(S, -1e9, np.float32)
        for c in range(0, len(L), 8000): best = np.maximum(best, replay.lscores(XX, L[c:c + 8000]).max(1))
        hit = {}
        for tn in ("none", "full"):
            w = np.ones(S) if tn == "none" else tilt(sh, ms); nr = np.zeros(len(L))
            for c in range(0, len(L), 8000): nr[c:c + 8000] = w @ (replay.lscores(XX, L[c:c + 8000]) >= .97 * best[:, None])
            o = np.lexsort((-z["mean"], -nr))
            for q in (None, 1):
                p = np.array(pick(o, L, mask=mc <= 5, per_set=q)); r = np.sort(z["rank"][p])
                res[(tn, q)].append((r[0], r[1], r[2], int((r <= N // 100).sum()), float(rc[p].mean())))
    for (tn, q), v in res.items():
        v = np.array(v)
        print(f"{tag} tilt {tn:4} q24 {'on ' if q else 'off'} | best med {int(np.median(v[:, 0]))} {v[:, 0].astype(int).tolist()} | drop1 med {int(np.median(v[:, 1]))} | drop2 med {int(np.median(v[:, 2]))} | top1% picks {v[:, 3].mean():.1f} | copies/pick {v[:, 4].mean():.1f}", flush=True)

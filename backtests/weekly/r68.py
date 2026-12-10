"""Round 68 (queue Q12): second mini-stack audit. For each lineup: players in its biggest game, and whether the rest
contain 2+ players from one other game (a second mini-stack; DST excluded). Real 1st / top-0.1% / field vs our live 150."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness"))
import numpy as np
import lib
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
def shape(c, P):
    g = collections.Counter(P[i]["game"] for i in c if P[i]["pos"] != "DST"); top = g.most_common()
    return top[0][1], int(len(top) > 1 and top[1][1] >= 2)
aud = collections.defaultdict(list)
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; X = {i: np.asarray(M[i], float) for i in M}
    for ids, pts, rk in lib.field_lineups(W, P, n=20000, top=300):
        s = shape(ids, P); aud["field"].append(s)
        if rk == 1: aud["first"].append(s)
        if pts >= bars[W]["top01"]: aud["top0.1%"].append(s)
    cands = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
    T = np.stack([sum(X[i] for i in c) for c in cands], 1); k3 = T.mean(0) + 3 * T.std(0); cap, used, kept = 53, {}, []
    for j in np.argsort(-k3):
        if len(kept) >= 150: break
        if all(used.get(i, 0) < cap for i in cands[j]):
            kept.append(j); [used.__setitem__(i, used.get(i, 0) + 1) for i in cands[j]]
    for j in kept: aud["ours 150"].append(shape(cands[j], P))
    print(W, flush=True)
for k, v in aud.items():
    v = np.array(v); print(f"{k:9} n {len(v):6} biggest-game players mean {v[:, 0].mean():.2f} dist {dict(collections.Counter(v[:, 0].tolist()))} | second mini-stack {v[:, 1].mean():.2f}")

"""T3-137 (Q367): stop-or-go for sim-structure work. Same marginals as the live matrix, three covariance versions:
q367_live (as stored), q367_ind (each player shuffled across worlds), q367_team (one shuffle per team: keeps teammate links,
breaks opponent/game links), q367_game (one shuffle per game: keeps game links, breaks cross-game). Usage: python q367.py t406|t409 arms"""
import os, sys, runpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rslib, t3lib
_orig = rslib.resim
_cache = {}
def resim(W, arm):
    if (W, arm) in _cache: return _cache[(W, arm)]
    b, P, M = t3lib.week(W); rng = np.random.default_rng(1000 + W); n = len(next(iter(M.values())))
    v = arm.replace("q367_", ""); src = None
    if "@" in v: v, src = v.split("@")
    if not arm.startswith("q367_"): return _orig(W, arm)
    if src: M = _orig(W, src)
    if v == "live": X = M
    elif v == "ind": X = {i: x[rng.permutation(n)] for i, x in M.items()}
    else:
        key = (lambda i: P[i]["team"]) if v == "team" else (lambda i: P[i]["game"])
        perm = {}; X = {}
        for i, x in M.items():
            k = key(i) if i in P else i
            if k not in perm: perm[k] = rng.permutation(n)
            X[i] = x[perm[k]]
    _cache.clear(); _cache[(W, arm)] = X; return X
rslib.resim = resim
tool = sys.argv[1]; sys.argv = [tool + ".py"] + sys.argv[2:]
runpy.run_path(tool + ".py", run_name="__main__")

"""Round 13b: kicker draws re-ranked to follow own-team offense total (Spearman ~0.2, empirical) instead of the QB
(0.35 in jobs/showdown.py). Kicker marginals unchanged. Rerun the 12/3 and 12/7 labs, 150 entries, min-uniq 1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, rules as R
from select_lab import pick
from scipy.stats import spearmanr
def rerank(X, pos, team, rho, rng):
    X = X.copy(); S = X.shape[0]
    for j in np.nonzero(pos == "K")[0]:
        off = X[:, (team == team[j]) & ~np.isin(pos, ["K", "DST"])].sum(1)
        r = (np.argsort(np.argsort(off)) + .5) / S
        from scipy.special import erfinv
        z = rho * np.sqrt(2) * erfinv(2 * r - 1) + np.sqrt(1 - rho ** 2) * rng.standard_normal(S)
        g = np.sort(X[:, j]); X[np.argsort(z), j] = g
    return X
def stats(X, L):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); p99 = np.zeros(len(L), np.float32); k3 = np.zeros(len(L), np.float32); near = np.zeros(len(L), np.int32)
    for a in range(0, len(L), 8000):
        T = replay.lscores(X, L[a:a + 8000]); best = np.maximum(best, T.max(1))
        p99[a:a + 8000] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]; k3[a:a + 8000] = T.mean(0) + 3 * T.std(0)
    for a in range(0, len(L), 8000): near[a:a + 8000] = (replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0)
    return p99, k3, near
if __name__ == "__main__":
    for tag in ("2026-12-03", "2026-12-07"):
      z = R.load(tag); pl, X = replay.load_inputs(tag); X = X[:10000]; pos, team = z["pos"], z["team"]
      for j in np.nonzero(pos == "K")[0]:
          off = X[:, (team == team[j]) & ~np.isin(pos, ["K", "DST"])].sum(1); qb = X[:, (team == team[j]) & (pos == "QB")].sum(1)
          print(tag, z["names"][j], "now: Spearman K~offense %.2f K~QB %.2f" % (spearmanr(X[:, j], off)[0], spearmanr(X[:, j], qb)[0]))
      for lab, XX in (("current", X), ("off 0.20", rerank(X, pos, team, .2, np.random.default_rng(13))), ("off 0.20 s2", rerank(X, pos, team, .2, np.random.default_rng(14))), ("none 0.0", rerank(X, pos, team, 0., np.random.default_rng(13)))):
          p99, k3, near = stats(XX, z["L"]); row = []
          for on, o in (("p99", np.argsort(-p99)), ("k3", np.argsort(-k3)), ("near97", np.lexsort((-z["mean"], -near)))):
              p = pick(o, z, None, 150, min_uniq=1); r = z["rank"][p]; nk = (pos[z["L"][p]] == "K").any(1).sum()
              row.append(f"{on} best {r.min():>5} top100 {(r <= 100).sum():>3} K-in {nk:>3}")
          print(tag, f"{lab:12}", " | ".join(row), flush=True)

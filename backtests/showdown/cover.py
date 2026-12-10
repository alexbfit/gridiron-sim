"""Greedy top-end cover select for Showdown (roadmap Q550/Q556 rule "g1.0"), shared by r180/r180s/r182-style labs.
cand = the top `top` lineups of an order (near97); t = mean over draws of the best candidate total; each pick adds the candidate
covering the most draws not yet covered where its total >= t (ties keep the order). u = min-uniq vs earlier picks (0 = off)."""
import numpy as np
import replay


def greedy(H, n, L, u=0):
    cov = np.zeros(H.shape[0], bool); out, sets = [], []; alive = np.ones(H.shape[1], bool)
    for _ in range(n):
        g = (H & ~cov[:, None]).sum(0) - np.arange(H.shape[1]) * 1e-6; g = g.astype(float); g[~alive] = -np.inf
        while True:
            j = int(np.argmax(g))
            if not np.isfinite(g[j]): return out
            s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
            if u and any(len(s - t) < u for t in sets): g[j] = -np.inf; alive[j] = False; continue
            break
        out.append(j); sets.append(s); alive[j] = False; cov |= H[:, j]
    return out


def hits(X, L, order, top=4000):
    cand = np.asarray(order[:top]); T = replay.lscores(X, L[cand]); return cand, T >= T.max(1).mean()


def cover_pick(cand, H, L, n, u=0):
    return [int(cand[j]) for j in greedy(H, n, L[cand], u=u)]

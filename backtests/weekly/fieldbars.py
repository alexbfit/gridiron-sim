"""Per sim draw, where the REAL field's cut lines would have been (2026-12-04).

For each week with a contest field on disk: score every real entry of that contest in each of the 2,000 stored sim draws
and keep, per draw, the 3rd-best score, the top-0.1% line and the top-1% line. This is the field as it actually was
(who was rostered with whom), scored by our sim. It uses nothing from the real results.
-> cache/weekly/fieldbars_<week>.npz   (bar3, bar01, bar1, n, and a random sample of 6,000 real lineups as ids)
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import pickle, time
import numpy as np
from lib import *

CHUNK = 2000


def dense(P, draws, S):
    ids = sorted(P); row = {i: k for k, i in enumerate(ids)}
    D = np.stack([np.asarray(draws(i), dtype=np.float32) for i in ids])
    return ids, row, D


def top_per_draw(idx, D, keep):
    """idx: (n, 9) rows of D. Returns the `keep` highest lineup totals in every draw, sorted high to low: (keep, S)."""
    top = np.full((0, D.shape[1]), -1.0, dtype=np.float32)
    for a in range(0, len(idx), CHUNK):
        T = D[idx[a:a + CHUNK]].sum(1)
        top = np.concatenate([top, T])
        if len(top) > keep: top = -np.partition(-top, keep - 1, axis=0)[:keep]
    return -np.sort(-top, axis=0)


if __name__ == "__main__":
    for W in ([int(x) for x in sys.argv[1:]] or FIELD_WEEKS):
        t0 = time.time()
        base, pools, P, M, S, draws = load_week(W)
        ids, row, D = dense(P, draws, S)
        F = field_lineups(W, P)                                   # every matched real entry
        idx = np.array([[row[i] for i in f[0]] for f in F], dtype=np.int32); n = len(idx)
        k1, k01 = max(1, round(0.01 * n)), max(1, round(0.001 * n))
        top = top_per_draw(idx, D, k1)
        rng = np.random.default_rng(7); samp = rng.choice(n, min(6000, n), replace=False)
        np.savez_compressed(f'{OUT}/fieldbars_{W}.npz', bar3=top[2], bar01=top[k01 - 1], bar1=top[k1 - 1], first=top[0], n=n,
                            sample=np.array([F[k][0] for k in samp]), sample_pts=np.array([F[k][1] for k in samp]))
        print(W, 'entries matched', n, 'of', BARS[W].get('entries'), '| mean lines over draws: 3rd %.1f  top0.1%% %.1f  top1%% %.1f' % (top[2].mean(), top[k01 - 1].mean(), top[k1 - 1].mean()),
              '| real: 3rd %.1f top0.1%% %.1f top1%% %.1f' % (BARS[W]['third'], BARS[W]['top01'], BARS[W]['top1']), '| %.0fs' % (time.time() - t0), flush=True)

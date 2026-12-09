"""Shared helpers for roadmap lab scripts."""
import numpy as np
def select(cands, score, N, cap=.35):   # live 35% usage cap (= track3 t3lib.select)
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept

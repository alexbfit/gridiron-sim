"""Game-script stratified Showdown selection helpers (R159/R160)."""
import collections
import numpy as np
from near28 import near_multi
def script3(X, L, z, pl, mask=None):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3]); out = []
    for m in (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out and (mask is None or mask[j])))
    return out
def pick1cpt(order, z, n):
    out, six = [], set()
    for j in order:
        s6 = frozenset(z["L"][j].tolist())
        if s6 in six: continue
        six.add(s6); out.append(int(j))
        if len(out) == n: break
    return out
def cpt3(order, z):
    out, seen = [], set()
    for j in order:
        c = int(z["L"][j, 0])
        if c not in seen: seen.add(c); out.append(int(j))
        if len(out) == 3: break
    return out
def script3t(X, L, z, pl):
    tot = X[:, [i for i, p in enumerate(pl) if p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1); q = np.quantile(tot, [1 / 3, 2 / 3]); out = []
    for m in (tot <= q[0], (tot > q[0]) & (tot <= q[1]), tot > q[1]):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        out.append(next(int(j) for j in o2 if int(j) not in out))
    return out
def thirds(X, pl):
    tm = sorted({p["team"] for p in pl}); off = lambda t: X[:, [i for i, p in enumerate(pl) if p["team"] == t and p["pos"] in ("QB", "RB", "WR", "TE")]].sum(1)
    mg = off(tm[0]) - off(tm[1]); q = np.quantile(mg, [1 / 3, 2 / 3])
    return (mg <= q[0], (mg > q[0]) & (mg <= q[1]), mg > q[1])
def hybrid3(X, L, z, pl):
    out, caps = [], set()
    for m in thirds(X, pl):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); o2 = np.lexsort((-z["mean"], -n2[.97].astype(float)))
        j = next(int(j) for j in o2 if int(j) not in out and int(z["L"][j, 0]) not in caps); out.append(j); caps.add(int(z["L"][j, 0]))
    return out
def strat(X, L, z, pl, n, cptd=False, mask=None):
    ords = []
    for m in thirds(X, pl):
        n2, _ = near_multi(X[m], L, fracs=(.97,)); ords.append([int(j) for j in np.lexsort((-z["mean"], -n2[.97].astype(float)))[:5000]])
    out, seen, ptr, caps = [], set(), [0, 0, 0], collections.Counter()
    while len(out) < n:
        for t in range(3):
            if len(out) >= n: break
            o = ords[t]
            while ptr[t] < len(o):
                j = o[ptr[t]]; ptr[t] += 1
                if j in seen or (mask is not None and not mask[j]): continue
                if cptd and caps[int(z["L"][j, 0])] >= max(2, n // 6): continue
                seen.add(j); out.append(j); caps[int(z["L"][j, 0])] += 1; break
    return out

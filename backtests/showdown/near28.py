"""Round 28 helpers: near counts at several thresholds, and a 50/50 near97 + p99 interleaved order."""
import numpy as np
import replay
def near_multi(X, L, fracs=(.95, .97, .99), chunk=8000):
    S = X.shape[0]; best = np.full(S, -1e9, np.float32); p99 = np.zeros(len(L), np.float32)
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk]); best = np.maximum(best, T.max(1)); p99[a:a + chunk] = np.partition(T, int(S * .99), axis=0)[int(S * .99)]
    out = {f: np.zeros(len(L), np.int32) for f in fracs}
    for a in range(0, len(L), chunk):
        T = replay.lscores(X, L[a:a + chunk])
        for f in fracs: out[f][a:a + chunk] = (T >= f * best[:, None]).sum(0)
    return out, p99
def orders(z, X):
    nr, p99 = near_multi(X, z["L"]); o = {f"near{int(f * 100)}": np.lexsort((-z["mean"], -v)) for f, v in nr.items()}
    po = np.argsort(-p99); o["p99"] = po
    a, b = o["near97"], po; inter = np.empty(2 * len(a), a.dtype); inter[0::2] = a; inter[1::2] = b
    _, first = np.unique(inter, return_index=True); o["50/50 near97+p99"] = inter[np.sort(first)]
    return o

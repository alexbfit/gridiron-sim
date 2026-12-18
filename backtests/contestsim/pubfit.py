import pickle, numpy as np
A, pos = pickle.load(open("players.pkl", "rb"))   # W, sal, f100, blend, ss, realown, trained, hasprops
def design(A):
    hp = A[:, 7] == 1; base = np.where(hp, (A[:, 3] - .55 * A[:, 2]) / .45, A[:, 2])
    return np.column_stack([np.ones(len(A)), A[:, 2], base, A[:, 1] / 1000]), base
def fit(exclude_week=None):
    X, _ = design(A); ok = ~np.isnan(A[:, 4]) & (A[:, 0] != (exclude_week or -1)); out = {}
    for q in ("QB", "RB", "WR", "TE", "DST"):
        m = ok & (pos == q)
        if q == "DST": b = np.r_[np.linalg.lstsq(X[m][:, [0, 1, 3]], A[m, 4], rcond=None)[0]]; b = np.array([b[0], b[1], 0, b[2]])
        else: b = np.linalg.lstsq(X[m], A[m, 4], rcond=None)[0]
        out[q] = (b, float((A[m, 4] - X[m] @ b).std()))
    return out
if __name__ == "__main__":
    f = fit()
    for q, (b, sd) in f.items(): print(q, np.round(b, 3), "resid sd %.2f" % sd)
    for w in (3, 8, 13): print(w, {q: np.round(b, 2).tolist() for q, (b, sd) in fit(w).items()})

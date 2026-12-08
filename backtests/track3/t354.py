"""T3-54 (Q98, classic): DST tails in the 2026 classic matrices. PIT of actual DST points in the seed-7 marginal (share
under p10 / over p90), weeks 3-12. Then widen the DST lower tail around the sim median (x' = med - k (med - x) for x < med,
k 1.3 / 1.6) and also both tails, re-rank the live 400 by k3, 35% cap, n 150 / 50 / 20, seeds 7/11/13, paired vs as-is."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
lo = hi = n = 0; los = his = ns = 0
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    try: b, P, M = week(W)
    except Exception: continue
    for i in M:
        if P[i]["act"] is None: continue
        m = np.asarray(M[i], float)
        if P[i]["pos"] == "DST": lo += P[i]["act"] < np.percentile(m, 10); hi += P[i]["act"] > np.percentile(m, 90); n += 1
        elif P[i]["proj"] >= 5: los += P[i]["act"] < np.percentile(m, 10); his += P[i]["act"] > np.percentile(m, 90); ns += 1
print(f"DST n {n}: under p10 {lo/n:.3f} over p90 {hi/n:.3f} | skill (proj>=5) n {ns}: under p10 {los/ns:.3f} over p90 {his/ns:.3f}", flush=True)
def widen(M, P, k, both=False):
    M2 = dict(M)
    for i in M:
        if P[i]["pos"] != "DST": continue
        m = np.asarray(M[i], float); md = np.median(m); m2 = m.copy(); m2[m < md] = md - k * (md - m[m < md])
        if both: m2[m > md] = md + k * (m[m > md] - md)
        M2[i] = m2
    return M2
VS = ("base", "lo1.3", "lo1.6", "both1.3"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); Ms = {"base": M, "lo1.3": widen(M, P, 1.3), "lo1.6": widen(M, P, 1.6), "both1.3": widen(M, P, 1.3, True)}
    for s in SEEDS:
        L = live(W, s, M); A = act(L, P)
        for V in VS:
            T = tot(L, Ms[V]); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
    print(W, flush=True)
pickle.dump(out, open(f"{C}/t354.pkl", "wb")); summary(out, VS, Ns=(150, 50, 20))

"""T3-09 (queue Q19 + Q13). (a) k3 stability: k3 from draws 0-999 vs 1000-1999 for the live 400; overlap of the two
150s and their grades. Pooled-draw k3 is the full 2000 (only one matrix exists). (b) Metric noise: for several fixed rules
(c35, cap 25% / 50%, k2, k4, mean) per week-seed, metrics: gap to 1st, log10 rank of best-of-n in the real field, count in
the top 1%, top-0.1%. Paired differences vs c35 across 24 week-seeds -> mean / sd / t, to see which metric separates
rules with the least noise."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from lib import field_lineups
rows = []; stab = []
for W in TUNE + HOLD:
    b, P, M = week(W); fp = np.sort([x[1] for x in field_lineups(W, P)]); nF = len(fp); t1 = BARS[W]["top1"]; t01 = BARS[W]["top01"]
    rk = lambda v: 1 + nF - np.searchsorted(fp, v + .005, side="right")
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); A = act(L, P); m, sd = T.mean(0), T.std(0)
        ha, hb = T[:1000], T[1000:]; ka = ha.mean(0) + 3 * ha.std(0); kb = hb.mean(0) + 3 * hb.std(0)
        for N in (150, 50):
            sa, sb = select(L, ka, N), select(L, kb, N); stab.append((W, s, N, len(set(sa) & set(sb)) / N, A[sa].max() - A[sb].max()))
            for V, (sc, cap) in dict(c35=(m + 3 * sd, .35), cap25=(m + 3 * sd, .25), cap50=(m + 3 * sd, .50), k2=(m + 2 * sd, .35), k4=(m + 4 * sd, .35), mean=(m, .35)).items():
                a = A[select(L, sc, N, cap)]
                rows.append(dict(W=W, s=s, N=N, V=V, gap=a.max() - BARS[W]["first"], lrank=-np.log10(rk(a.max())), top1=int((a >= t1).sum()), top01=int((a >= t01).sum()), avg=a.mean()))
    print(W, flush=True)
pickle.dump(dict(rows=rows, stab=stab), open(f"{C}/t309.pkl", "wb"))
st = np.array([(x[2], x[3], x[4]) for x in stab])
for N in (150, 50):
    k = st[:, 0] == N; print(f"n {N} half-draw k3: mean overlap {st[k, 1].mean():.2f}, best-lineup diff sd {st[k, 2].std():.1f}")
import pandas as pd
d = pd.DataFrame(rows)
for N in (150, 50):
    base = d[(d.N == N) & (d.V == "c35")].set_index(["W", "s"])
    for V in ("cap25", "cap50", "k2", "k4", "mean"):
        x = d[(d.N == N) & (d.V == V)].set_index(["W", "s"]); r = []
        for met in ("gap", "lrank", "top1", "top01", "avg"):
            df = (x[met] - base[met]); r.append(f"{met} {df.mean():+.2f} t {df.mean() / (df.std(ddof=1) / np.sqrt(len(df)) + 1e-9):+.1f}")
        print(f"n {N} {V:6} " + " | ".join(r))

"""T3-20 (queue Q38): the 20-entry plan. From the live 400 (k3 + 35% cap): top20 = first 20 of the n-50 set; odd20 = #1,3..39
of it (the live plan); cap20 = k3 + 35% at n 20 directly; top20of150 = first 20 of the n-150 set (same as cap at 150).
Graded on Play-Action (gap to 1st, top-0.1%) and paired per week-seed vs odd20."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
out = {}
for W in TUNE + HOLD:
    b, P, M = week(W)
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        s50 = select(L, k3, 50); s20 = select(L, k3, 20); s150 = select(L, k3, 150)
        for V, kept in dict(odd20=s50[0:40:2], top20=s50[:20], cap20=s20, top20of150=s150[:20]).items():
            out[(W, s, 20, V)] = grade(W, A[kept]) + (float(A[kept].mean()),)
pickle.dump(out, open(f"{C}/t320.pkl", "wb")); summary(out, ("odd20", "top20", "cap20", "top20of150"), Ns=(20,))
for V in ("top20", "cap20", "top20of150"):
    for lab, ws in (("tune", TUNE), ("hold", HOLD)):
        d = np.array([[out[(W, s, 20, V)][m] - out[(W, s, 20, "odd20")][m] for m in (0, 1, 3)] for W in ws for s in SEEDS])
        print(V, lab, "gap %+.2f t %+.1f | top01 %+.2f | avg pts %+.2f t %+.1f" % (d[:, 0].mean(), d[:, 0].mean() / (d[:, 0].std(ddof=1) / np.sqrt(len(d)) + 1e-9), d[:, 1].mean(), d[:, 2].mean(), d[:, 2].mean() / (d[:, 2].std(ddof=1) / np.sqrt(len(d)) + 1e-9)))

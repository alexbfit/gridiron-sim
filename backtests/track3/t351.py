"""T3-51: rank the live 400 by the sim's chance of beating a winning bar instead of k3. Bar = quantile q of the sim's
per-draw slate optimum (T3-50, DK rules, 300 draws; the real 1st lands near q 0.1-0.15). Score = mean over 2000 draws of a
soft exceedance sigmoid((total - bar) / 4); k3 tie-break. Variants bar q 0.05 / 0.10 / 0.25 and bar-25 (top-0.1%-ish).
35% cap, n 150 / 50 / entered 20, seeds 7/11/13, 2026 real fields."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
VS = ("k3", "q05", "q10", "q25", "q10m25"); out = {}
for W in TUNE + HOLD:
    b, P, M = week(W); so = pickle.load(open(f"{C}/t350_{W}.pkl", "rb"))["dk"]["sim"]
    bars = {"q05": np.quantile(so, .05), "q10": np.quantile(so, .10), "q25": np.quantile(so, .25), "q10m25": np.quantile(so, .10) - 25}
    for s in SEEDS:
        L = live(W, s, M); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P)
        sc = {"k3": k3}
        for V, bb in bars.items(): sc[V] = (1 / (1 + np.exp(-(T - bb) / 4))).mean(0) + 1e-6 * k3 / k3.max()
        for V in VS:
            for N in (150, 50):
                kept = select(L, sc[V], N); out[(W, s, N, V)] = grade(W, A[kept])
                if N == 50: out[(W, s, 20, V)] = grade(W, A[kept[0:40:2]])
    print(W, {V: round(np.mean([out[(W, s, 150, V)][0] for s in SEEDS]), 1) for V in VS}, flush=True)
pickle.dump(out, open(f"{C}/t351.pkl", "wb")); summary(out, VS, Ns=(150, 50, 20))

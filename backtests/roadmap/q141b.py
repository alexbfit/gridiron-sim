"""Q141b: re-grade the RM38 generation arms (w80, w40, p95, blk50; 8 weeks x 5 seeds) and gf15/gf22 (3 seeds) with smoother metrics
(Q141): top-1% hits, top-10% hits, top-5 graded mean and best gap, paired by week-seed vs the live base. n 150 / 50 / 20 (kept[0:40:2])."""
import os, sys, pickle, json, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rmlib import select
C = paths.cache("weekly"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen"; bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
TUNE = {3, 4, 5, 6}; R = []
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b["players"], b["matrix"]; B = bars[W]
    for s in (7, 11, 13, 17, 19):
        for v in ("", "_w80", "_w40", "_p95", "_blk50", "_gf15", "_gf22"):
            f = f"{G}/gen_{W}_{s}_400{v}.pkl"
            if not os.path.exists(f): continue
            L = [tuple(c) for c in pickle.load(open(f, "rb"))["cands"]]
            S = np.stack([np.sum([np.asarray(M[i], np.float32) for i in c], 0) for c in L], 1); A = np.array([sum(P[i]["act"] or 0 for i in c) for c in L])
            for N in (150, 50):
                kept = select(L, S.mean(0) + 3 * S.std(0), N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n, a in sets.items():
                    R.append(dict(W=W, s=s, arm=v or "base", n=n, part="tune" if W in TUNE else "hold", gap=a.max() - B["first"], top5=np.sort(a)[-5:].mean() - B["first"],
                                  t1=int((a >= B["top1"]).sum()), t10=int((a >= B["top10"]).sum()), t01=int((a >= B["top01"]).sum())))
    print("wk", W, flush=True)
d = pd.DataFrame(R); d.to_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "q141b.pkl"))
base = d[d.arm == "base"].set_index(["W", "s", "n"])
for arm in ("_w80", "_w40", "_p95", "_blk50", "_gf15", "_gf22"):
    x = d[d.arm == arm].set_index(["W", "s", "n"]); j = x.join(base, rsuffix="_b", how="inner")
    for n in (150, 50, 20):
        for part in ("tune", "hold"):
            y = j[(j.index.get_level_values(2) == n) & (j.part == part)]
            if not len(y): continue
            out = []
            for m in ("gap", "top5", "t1", "t10"):
                dd = y[m] - y[m + "_b"]; t = dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)) + 1e-9)
                out.append(f"{m} {dd.mean():+.2f} (t {t:+.1f})")
            print(f"{arm:7} n{n:3} {part} (k {len(y)}): " + "  ".join(out), flush=True)

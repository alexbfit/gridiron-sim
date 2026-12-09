"""RM40 (Q126): entry structure for the Sunday classic. The pool's kept list (k3 + 35%, n 50) per week-seed, graded on real points.
Contest bars: each week's main Play-Action field (bars.json) stands in for both contests (two large GPPs of similar size; the
real second fields exist only for weeks 12-13, checked separately). Arms (entries):
 a  50 distinct in one contest (50)       b  the same 20 (kept[0:40:2]) in two contests (40, live)
 c  25 distinct in each of two, kept[0:50] split alternately (50)       d  40 in one: kept[0:40] (40)
Per arm: top-0.1% hits, top-1% hits, weeks with any top-0.1% hit, and hits per entry. Seeds 7/11/13, weeks 3-6, 8, 10-12."""
import os, sys, json, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
R = {a: dict(t01=0, t1=0, wk=0, n=0, first=0) for a in "abcd"}
for W in sorted(bars):
    for s in (7, 11, 13):
        b = pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb")); P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
        cands = [tuple(c) for c in b["cands"] if len(c) == 9]; kept = b["kept"]
        kc = [tuple(cands[j]) if isinstance(j, (int, np.integer)) else tuple(j) for j in kept][:50]
        pts = np.array([sum(P[i]["act"] or 0 for i in c) for c in kc]); B = bars[W]
        arms = {"a": [pts[:50]], "b": [pts[0:40:2], pts[0:40:2]], "c": [pts[0:50:2], pts[1:50:2]], "d": [pts[:40]]}
        for a, L in arms.items():
            h = sum(int((x >= B["top01"]).sum()) for x in L); R[a]["t01"] += h; R[a]["t1"] += sum(int((x >= B["top1"]).sum()) for x in L)
            R[a]["wk"] += h > 0; R[a]["n"] += sum(len(x) for x in L); R[a]["first"] += sum(int((x >= B["third"]).sum()) for x in L)
print(f"week-seeds {len(bars) * 3}")
for a, r in R.items():
    print(f"arm {a}: entries/week {r['n'] / (len(bars) * 3):.0f}  top-0.1% hits {r['t01']:3d} ({1000 * r['t01'] / r['n']:.2f} per 1K entries)  top-1% {r['t1']:4d} ({100 * r['t1'] / r['n']:.2f}%)  "
          f"week-seeds with a top-0.1% hit {r['wk']}  top-3 lines {r['first']}")

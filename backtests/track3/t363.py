"""T3-63 (Q122): contest choice for classic top-3s. Our entered 20 (kept-50 every other, k3 + 35%, seeds 7/11/13) and our best
single k3 lineup graded against every real classic field on disk (wk 10-13 Play-Action, wk 12 Pocket Cup, wk 13 Front Four /
First Down / freeroll). Per contest: field size, our best place, top-3 / top-10 / top-0.1% / top-1% hits per 20 and per $100
of fees (fee when known), and the sim-free cash rate."""
import os, sys, glob, csv, gzip, io, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
FD = os.path.join(os.path.dirname(C), "..", "fields"); FEE = {"playaction": 3, "frontfour": 4, "firstdown": 1, "tmobilefreeroll": 0, "pocketcup": None}
G = os.path.dirname(os.path.abspath(__file__)) + "/gen"
def pts(f):
    r = csv.reader(io.TextIOWrapper(gzip.open(f), encoding="utf-8-sig")); h = next(r); k = h.index("Points"); out = []
    for row in r:
        if len(row) > k and row[k] and row[1]: out.append(float(row[k]))
    return np.sort(np.array(out))[::-1]
print(f"{'contest':38} {'size':>7} {'fee':>4} | 20-set: best place med, top3 / top10 / top0.1% / top1% / cash20% per 20 | single k3: place med")
for f in sorted(glob.glob(f"{FD}/DK-2026-1[0-3]-main_*standings*.csv.gz")):
    W = int(re.search(r"2026-(\d+)-main", f).group(1)); typ = re.search(r"main_([a-z]+)_", os.path.basename(f)).group(1)
    F = pts(f); n = len(F); b, P, M = week(W); res = []; sing = []
    for s in SEEDS:
        try: L = live(W, s, M)
        except FileNotFoundError: L = [tuple(c) for c in pickle.load(open(f"{G}/genens_{W}_{s}_400_blend.pkl", "rb"))["cands"] if all(i in M for i in c)]
        T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); A = act(L, P); kept = select(L, k3, 50); e = A[kept[0:40:2]]
        place = np.array([1 + (F > x).sum() for x in e]); res.append(place); sing.append(1 + (F > A[kept[0]]).sum())
    pl = np.concatenate(res)
    print(f"wk{W} {typ:33} {n:7} {str(FEE.get(typ)):>4} | {np.median([r.min() for r in res]):8.0f}  {(pl <= 3).sum()/3:.2f} / {(pl <= 10).sum()/3:.2f} / {(pl <= max(1, n * .001)).sum()/3:.2f} / {(pl <= n * .01).sum()/3:.2f} / {(pl <= n * .2).sum()/3:.1f} | {np.median(sing):.0f}")

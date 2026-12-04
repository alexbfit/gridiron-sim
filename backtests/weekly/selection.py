"""Selection tests on the saved candidates (2026-12-04). Nothing is rebuilt; only which candidates are kept changes.
  A  sim precision: k3 ranked on 250 / 500 / 1,000 of the 2,000 stored draws
  B  candidate-pool size: first 100 / 200 of the 400, and the three seeds pooled (about 1,200)
  C  shapes pooled: live candidates + two-bring-back + QB+3 candidates, ranked together by k3
  D  spread of the 20 entered: at most 2 / 3 / 4 / 6 lineups per quarterback
-> cache/weekly/selection.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, collections, math
import numpy as np
from lib import *
import testbed

def select(cands, key, n=50, cap=None, qb_cap=None, qb=None):
    order = np.argsort(-key, kind='mergesort'); c = cap or math.ceil(0.35 * n)
    while True:
        used, kept, qn = collections.Counter(), [], collections.Counter()
        for k in order:
            if len(kept) >= n: break
            if qb_cap and qn[qb[k]] >= qb_cap: continue
            if all(used[i] < c for i in cands[k]):
                kept.append(int(k)); used.update(cands[k])
                if qb is not None: qn[qb[k]] += 1
        if len(kept) >= n or c > n: return kept
        c += 1

rows = []
for W in testbed.WEEKS:
    base, pools, P, M, S, draws = load_week(W); has_field = W in BARS
    if has_field: apply_real_points(W, P); b = BARS[W]
    act = lambda c: sum(P[i]['act'] or 0 for i in c); qb_of = lambda c: next(i for i in c if P[i]['pos'] == 'QB')
    def grade(arm, seed, lineups, sub):
        p = np.array([act(c) for c in lineups]); r = dict(week=W, seed=seed, arm=arm, sub=sub, avg=float(p.mean()), best=float(p.max()), qbs=len({qb_of(c) for c in lineups}))
        if has_field: r.update(gap3=float(p.max() - b['third']), n_top1=int((p >= b['top1']).sum()), n_top01=int((p >= b['top01']).sum()))
        rows.append(r)
    def both(arm, seed, cands, key):
        kept = select(cands, key, 50, 18); L = [cands[k] for k in kept]; grade(arm, seed, L, "all50"); grade(arm, seed, L[0:40:2], "every_other"); return L
    rng = np.random.default_rng(W); allc, seen = [], set()
    for seed, pl in sorted(pools.items()):
        cands = pl['cands']; T = totals(cands, draws, S); k3 = T.mean(1) + 3 * T.std(1)
        both("live", seed, cands, k3)
        for nd in (250, 500, 1000):           # A: fewer draws, 6 random subsets each, results averaged by the report
            for rep in range(6):
                sub = rng.choice(S, nd, replace=False); Ts = T[:, sub]; both(f"draws{nd}", seed, cands, Ts.mean(1) + 3 * Ts.std(1))
        for nc in (100, 200): both(f"cands{nc}", seed, cands[:nc], k3[:nc])                       # B
        for c in cands:
            if tuple(c) not in seen: seen.add(tuple(c)); allc.append(c)
        # C: shapes pooled
        ext, tags = list(cands), 0
        for tag in ('bb2', 's3'):
            try: v = pickle.load(open(f'{OUT}/var_{tag}_{W}_{seed}.pkl', 'rb')); ext += [c for c in v['cands'] if c not in ext]; tags += 1
            except FileNotFoundError: pass
        if tags == 2:
            Te = totals(ext, draws, S); L = both("shapes_pooled", seed, ext, Te.mean(1) + 3 * Te.std(1)); grade("live_same_seeds", seed, [cands[k] for k in select(cands, k3, 50, 18)], "all50")
            grade("live_same_seeds", seed, [cands[k] for k in select(cands, k3, 50, 18)][0:40:2], "every_other")
            rows[-1]['from_var'] = None
        # D: spread of the entered 20
        qb = [qb_of(c) for c in cands]
        for q in (2, 3, 4, 6, 20):
            kept = select(cands, k3, 20, 7, qb_cap=q, qb=qb); grade(f"qbcap{q}", seed, [cands[k] for k in kept], "entered20")
        live50 = [cands[k] for k in select(cands, k3, 50, 18)]; grade("eo20", seed, live50[0:40:2], "entered20"); grade("top20", seed, live50[:20], "entered20")
    Ta = totals(allc, draws, S); both("seeds_pooled", 0, allc, Ta.mean(1) + 3 * Ta.std(1))                # B: all seeds' candidates together
json.dump(rows, open(f'{OUT}/selection.json', 'w'))

def wk(arm, sub, f):
    d = collections.defaultdict(list)
    for r in rows:
        if r['arm'] == arm and r['sub'] == sub and f in r: d[r['week']].append(r[f])
    return {w: float(np.mean(v)) for w, v in d.items()}
def line(arm, sub, ref):
    out = f"{arm:16}"
    for f in ('avg', 'best', 'gap3', 'n_top1', 'n_top01'):
        a, r0 = wk(arm, sub, f), wk(ref, sub, f); ws = sorted(set(a) & set(r0))
        if not ws: out += f" {'n/a':>20}"; continue
        dd = np.array([a[w] - r0[w] for w in ws]); out += f" {dd.mean():+6.2f} ± {dd.std(ddof=1) / len(dd) ** .5:4.2f} ({(dd > 1e-9).sum()}/{len(dd)})"
    return out + f"   QBs {np.mean(list(wk(arm, sub, 'qbs').values())):.1f}"
hdr = f"{'':16} {'avg pts':>20} {'best lineup':>20} {'best vs 3rd':>20} {'top-1% per wk':>20} {'top-0.1% per wk':>20}"
for sub in ("all50", "every_other"):
    print(f"\n== {sub}: difference vs live (k3, 400 candidates, 2,000 draws); ± = SE across weeks (weeks better)"); print(hdr)
    for arm in ("draws250", "draws500", "draws1000", "cands100", "cands200", "seeds_pooled"): print(line(arm, sub, "live"))
    print(line("shapes_pooled", sub, "live_same_seeds") + "   (vs live on the same seeds)")
print("\n== the 20 entered: difference vs every other of the 50 (live)"); print(hdr)
for arm in ("top20", "qbcap20", "qbcap6", "qbcap4", "qbcap3", "qbcap2"): print(line(arm, "entered20", "eo20"))
print("live every-other: avg %.1f best %.1f gap3 %.1f top1 %.2f QBs %.1f" % tuple(np.mean(list(wk("eo20", "entered20", f).values())) for f in ('avg', 'best', 'gap3', 'n_top1', 'qbs')))

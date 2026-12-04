import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, sys, collections, numpy as np
from scipy.stats import poisson
R = json.load(open(f'{OUT}/' + (sys.argv[1] if len(sys.argv) > 1 else 'score.json')))
def wk_mean(rows, f):
    """mean over seeds within week -> list per week"""
    d = collections.defaultdict(list)
    for r in rows:
        if f in r: d[r['week']].append(r[f])
    return {w: float(np.mean(v)) for w, v in d.items()}
def ms(x):
    x = np.array(list(x), dtype=float); return (x.mean(), x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else float('nan'))
print("weeks:", {w: (v['seeds'], v.get('native_match')) for w, v in R['weeks'].items()})
print("\nbar and what was reachable (field weeks):")
for w, v in R['weeks'].items():
    if v['has_field']: print(f"  wk{w}: entries {v['entries']:,} | 1st {v['first']:.1f} 3rd {v['third']:.1f} top0.1% {v['top01']:.1f} top1% {v['top1']:.1f} | best of our candidates (per seed) {[round(x,1) for x in v['pool_best']]} | perfect lineup under our rules {v['hindsight_rules']:.1f}, any {v['hindsight_free']:.1f}")
for sub in ("all50", "every_other", "top20"):
    base = [r for r in R['arms']['p90'] if r['sub'] == sub]
    print(f"\n== {sub}  (diff vs p90, mean ± se over weeks; field metrics on weeks with standings)")
    print(f"{'arm':9} {'avg':>6} {'d_avg':>12} {'best':>6} {'d_best':>12} {'top1%/wk':>8} {'d':>12} {'top.1%/wk':>9} {'d':>12} {'top10%/wk':>9} {'gap3':>7} {'d_gap3':>12} {'wk+':>5} {'proj':>6} {'sd':>5} {'own':>5}")
    for arm, rows in R['arms'].items():
        rows = [r for r in rows if r['sub'] == sub]
        line = f"{arm:9}"
        for f, wid in (("avg", 6), ("best", 6), ("n_top1", 8), ("n_top01", 9)):
            a, b = wk_mean(rows, f), wk_mean(base, f); d = [a[w] - b[w] for w in a]
            m, s = ms(d); line += f" {np.mean(list(a.values())):{wid}.2f} {m:+6.2f}±{s:4.2f} "
        a = wk_mean(rows, 'n_top10'); line += f" {np.mean(list(a.values())):8.2f}"
        a, b = wk_mean(rows, 'gap3'), wk_mean(base, 'gap3'); d = [a[w] - b[w] for w in a]; m, s = ms(d)
        line += f" {np.mean(list(a.values())):7.1f} {m:+6.1f}±{s:4.1f} {sum(1 for x in d if x > 0):2d}/{len(d)}"
        line += f" {np.mean([r['proj'] for r in rows]):6.1f} {np.mean([r['sd'] for r in rows]):5.1f} {np.mean([r['own'] for r in rows]):5.0f}"
        print(line)
print("\ncandidate level: does the key sort the candidates by what they really scored? (rho = rank correlation within a week's 400 candidates; top40 = the 40 the key likes most)")
by = collections.defaultdict(list)
for c in R['cand']: by[c['key']].append(c)
for k, v in by.items():
    rho = wk_mean(v, 'rho'); ta = wk_mean(v, 'top_avg'); aa = wk_mean(v, 'all_avg'); n1 = wk_mean(v, 'top_n1'); a1 = wk_mean(v, 'all_n1'); n01 = wk_mean(v, 'top_n01'); a01 = wk_mean(v, 'all_n01')
    m, s = ms(rho.values()); d = [ta[w] - aa[w] for w in ta]; m2, s2 = ms(d)
    print(f"  {k:9} rho {m:+.3f}±{s:.3f} (>0 in {sum(1 for x in rho.values() if x > 0)}/{len(rho)}) | top40 minus all: {m2:+5.1f}±{s2:.1f} pts | top-1% hits in top40 {np.mean(list(n1.values())):.2f}/wk of {np.mean(list(a1.values())):.2f} in all 400 ({np.sum(list(n1.values()))/max(1e-9,np.sum(list(a1.values()))):.0%}; chance 10%) | top-0.1%: {np.sum(list(n01.values())):.1f} of {np.sum(list(a01.values())):.1f}")
print("\nsim honesty at the top (real entries; share whose real score beat their own sim percentile). ideal: 50% / 10% / 2% / 1%")
for c in R['cal']:
    print(f"  wk{c['week']}: >p50 {c['over50']:.1%}  >p90 {c['over90']:.1%}  >p98 {c['over98']:.2%}  >p99 {c['over99']:.2%}  >max of 2000 {c['over_max']:.3%} | z mean {c['z_mean']:+.2f} sd {c['z_sd']:.2f} | sim sd {c['sim_sd']:.1f} | field mean real {c['real_mean']:.1f} vs sim {c['sim_mean']:.1f}, real spread {c['real_sd']:.1f}")
if R['cal']:
    print("  avg:", {k: round(float(np.mean([c[k] for c in R['cal']])), 4) for k in ('over50', 'over90', 'over98', 'over99', 'over_max', 'z_mean', 'z_sd')})
print("\ntop-3 chance by contest size, from where our best lineup really finished (live ranking, all 50; assumes a field as strong as the Play-Action)")
rows = [r for r in R['arms']['p90'] if r['sub'] == 'every_other' and 'q_best' in r]
for n in (200000, 50000, 20000, 5000, 2000, 500, 100):
    p = [poisson.cdf(2, r['q_best'] * n) for r in rows]; byw = collections.defaultdict(list)
    for r, x in zip(rows, p): byw[r['week']].append(x)
    print(f"  field {n:>7,}: top-3 chance per week {np.mean([np.mean(v) for v in byw.values()]):6.1%}   by week: " + " ".join(f"{w}:{np.mean(v):.0%}" for w, v in sorted(byw.items())))
print("  best finish of the 20 (every other), by week/seed:", sorted((r['week'], r['seed'], r['best_rank']) for r in rows))

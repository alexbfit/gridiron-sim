"""Who booms more than the sim says? (2026-12-04) For every player-week with sim draws: where the real score fell in his
own simulated distribution, by position, salary, projection, projected ownership, and his team's implied total.
A well-calibrated sim puts 10% of players above their p90 and 10% below their p10 in every group.
-> cache/weekly/ceiling.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, collections
import numpy as np, pandas as pd
from lib import *
import testbed
rows = []
for W in testbed.WEEKS:
    base, pools, P, M, S, draws = load_week(W)
    if W in BARS: apply_real_points(W, P)
    G = base.get('games') or {}
    for i, x in M.items():
        p = P[i]
        if p['act'] is None or p['proj'] < 5 or p['status'] in ('OUT', 'IR', 'O', 'D', 'PUP', 'SUS'): continue
        if p['pos'] != 'DST' and p['act'] <= 0: continue          # did not play
        x = np.asarray(x, dtype=np.float64); g = G.get(p['game']) or {}
        tot, spr, home = g.get('total_line'), g.get('spread_line'), g.get('home_team')
        imp = None
        if tot is not None and spr is not None and home: imp = tot / 2 + (spr / 2 if p['team'] == home else -spr / 2)
        rows.append(dict(week=W, name=p['name'], pos=p['pos'], sal=p['salary'], proj=p['proj'], own=p['own'], act=p['act'], pit=float((x < p['act']).mean()), p90=float(np.percentile(x, 90)), p99=float(np.percentile(x, 99)),
                         sim_mean=float(x.mean()), sd=float(x.std()), imp=imp, total=tot, fav=(None if spr is None or not home else bool((spr > 0) == (p['team'] == home)))))
d = pd.DataFrame(rows); d.to_json(f'{OUT}/ceiling.json', orient='records')
print(len(d), "player-weeks; games info:", d.imp.notna().mean().round(2), "| game keys:", list((base.get('games') or {'x': {}}).values())[0].keys() if base.get('games') else None)
d['hi'] = d.pit >= .90; d['vhi'] = d.pit >= .97; d['lo'] = d.pit <= .10; d['res'] = d.act - d.proj
def tab(col, bins=None, labels=None):
    k = pd.cut(d[col], bins=bins, labels=labels) if bins else d[col]
    print(f"\n-- by {col}")
    for g, x in d.groupby(k, observed=True):
        wk = x.groupby('week').hi.mean(); wv = x.groupby('week').vhi.mean()
        print(f"  {str(g):14} n {len(x):4}  above p90 {x.hi.mean():6.1%} ± {wk.std() / len(wk) ** .5:5.1%} (wks >10%: {(wk > .10).sum()}/{len(wk)})  above p97 {x.vhi.mean():5.1%} (ideal 3%)  below p10 {x.lo.mean():6.1%}  actual-proj {x.res.mean():+5.2f} ± {x.res.std() / len(x) ** .5:4.2f}  sd/proj {(x.sd / x.proj).mean():.2f}")
print(f"all: above p90 {d.hi.mean():.1%}, above p97 {d.vhi.mean():.1%}, below p10 {d.lo.mean():.1%}, actual-proj {d.res.mean():+.2f}")
tab('pos'); tab('sal', [0, 4500, 6000, 7500, 20000], ['<=4.5K', '4.5-6K', '6-7.5K', '7.5K+']); tab('proj', [5, 8, 12, 16, 60], ['5-8', '8-12', '12-16', '16+'])
tab('own', [-1, 3, 8, 15, 100], ['<3%', '3-8%', '8-15%', '15%+']); 
if d.imp.notna().any(): tab('imp', [0, 19, 22, 25, 60], ['<19', '19-22', '22-25', '25+']); tab('total', [0, 42, 45.5, 49, 80], ['<42', '42-45.5', '45.5-49', '49+']); tab('fav')   # the saved weeks carry no game lines, so these are skipped for them
print("\n-- position x salary: above p90 (n)")
d['st'] = pd.cut(d.sal, [0, 4500, 6000, 7500, 20000], labels=['<=4.5K', '4.5-6K', '6-7.5K', '7.5K+'])
print(d.pivot_table(index='pos', columns='st', values='hi', aggfunc=lambda v: f"{v.mean():.0%} ({len(v)})", observed=True).to_string())
print("\n-- position x ownership: above p90 (n)")
d['ot'] = pd.cut(d.own, [-1, 3, 8, 15, 100], labels=['<3%', '3-8%', '8-15%', '15%+'])
print(d.pivot_table(index='pos', columns='ot', values='hi', aggfunc=lambda v: f"{v.mean():.0%} ({len(v)})", observed=True).to_string())

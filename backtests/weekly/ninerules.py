"""The nine build rules of an outside lineup checker ("SPYder Web"), checked on the real fields (2026-12-05).

For every real entry of the 8 Play-Action fields on file: does it keep each rule, and how much more often do
rule-keepers show up in the top 1% / top 0.1% than in the field (lift; 1.0 = no effect).
Ownership is taken two ways: `real` (the contest's own %Drafted, only known afterwards) and `proj` (ours, before lock;
the checker also uses a projection). Their "avoided offense" list is not published; the stand-in is a QB whose team's
implied total is under 21.
-> cache/weekly/ninerules.json
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json
import numpy as np, pandas as pd
from lib import *

rows = []
for W in FIELD_WEEKS:
    base, pools, P, M, S, draws = load_week(W)
    real, _ = real_table(W, P); G = base.get('games') or {}
    def implied(p):
        g = G.get(p['game']) or {}; tot, spr, home = g.get('total_line'), g.get('spread_line'), g.get('home_team')
        return None if (tot is None or spr is None or not home) else tot / 2 + (spr / 2 if p['team'] == home else -spr / 2)
    F = field_lineups(W, P); n = len(F)
    for ids, pts, rk in F:
        ps = [P[i] for i in ids]; qb = next(p for p in ps if p['pos'] == 'QB'); dst = next(p for p in ps if p['pos'] == 'DST')
        qid = next(i for i in ids if P[i]['pos'] == 'QB')
        stack_ids = {i for i in ids if P[i]['team'] == qb['team'] and P[i]['pos'] in ('WR', 'TE')} | {qid}
        r = dict(week=W, top1=rk <= 0.01 * n, top01=rk <= 0.001 * n, sal=sum(p['salary'] for p in ps),
                 stk=len(stack_ids) - 1, back=sum(1 for p in ps if p['team'] == qb['opp'] and p['pos'] in ('RB', 'WR', 'TE')),
                 qb_rb=sum(1 for p in ps if p['pos'] == 'RB' and p['team'] == qb['team']), dst_vs_qb=dst['opp'] == qb['team'],
                 dst_vs_any=sum(1 for p in ps if p['pos'] != 'DST' and p['team'] == dst['opp']), qb_imp=implied(qb))
        for tag, own in (('real', lambda i: real.get(i, 0.0)), ('proj', lambda i: P[i]['own'])):
            o = {i: own(i) for i in ids}
            r[f'qb_own_{tag}'] = o[qid]; r[f'sum_{tag}'] = sum(o.values())
            r[f'long3_{tag}'] = sum(1 for i in ids if i not in stack_ids and o[i] < 3); r[f'long5_{tag}'] = sum(1 for i in ids if i not in stack_ids and o[i] < 5)
        rows.append(r)
    print(W, n, flush=True)
d = pd.DataFrame(rows)

def lift(mask, label):
    out = dict(rule=label, field=float(mask.mean()))
    for k in ('top1', 'top01'):
        per = []
        for W, x in d.groupby('week'):
            m = mask.loc[x.index]; f = m.mean(); t = m[x[k]].mean() if x[k].any() else np.nan
            per.append(t / f if f > 0 else np.nan)
        tot = mask[d[k]].mean() / mask.mean() if mask.mean() > 0 else np.nan
        out[k] = float(tot); out[k + '_weeks'] = f"{int(np.nansum(np.array(per) > 1))}/{int(np.sum(~np.isnan(per)))}"
    return out

res = []
for tag in ('real', 'proj'):
    q = d[f'qb_own_{tag}']
    res += [lift(q < 10, f'1 QB under 10% owned ({tag})'), lift(q < 3, f'  QB under 3% ({tag})'), lift((q >= 3) & (q < 10), f'  QB 3-10% ({tag})'),
            lift((q >= 10) & (q < 20), f'  QB 10-20% ({tag})'), lift(q >= 20, f'  QB 20%+ ({tag})')]
res += [lift(d.stk >= 2, '2 QB + two teammates'), lift(d.qb_rb == 0, '3 No QB with his own RB'), lift(d.back >= 1, '4 A bring-back')]
for tag in ('real', 'proj'):
    res += [lift(d[f'long3_{tag}'] <= 1, f'5 At most one player under 3% outside the stack ({tag})'), lift(d[f'long5_{tag}'] <= 1, f'  ... under 5% ({tag})'),
            lift(d[f'long3_{tag}'] == 0, f'  none under 3% outside the stack ({tag})'), lift(d[f'long3_{tag}'] >= 2, f'  two or more under 3% ({tag})')]
    s = d[f'sum_{tag}']
    res += [lift(s >= 100, f'6 Total ownership 100%+ ({tag})'), lift(s < 100, f'  under 100% ({tag})'), lift((s >= 100) & (s < 140), f'  100-140% ({tag})'), lift(s >= 140, f'  140%+ ({tag})')]
imp = d.qb_imp
res += [lift(imp.fillna(99) >= 21, '7 QB team implied total 21+ (stand-in for "not an avoided offense")'), lift(imp.fillna(99) < 21, '  QB team implied under 21'),
        lift(~d.dst_vs_qb, '8 No defense against his own QB'), lift(d.dst_vs_any == 0, '  no defense against ANY of our players (our rule)'),
        lift(d.sal > 49000, '9 Under $1,000 unspent'), lift(d.sal <= 49000, '  $1,000 or more unspent')]
for tag in ('real', 'proj'):
    allk = (d[f'qb_own_{tag}'] < 10) & (d.stk >= 2) & (d.qb_rb == 0) & (d.back >= 1) & (d[f'long3_{tag}'] <= 1) & (d[f'sum_{tag}'] >= 100) & (imp.fillna(99) >= 21) & (~d.dst_vs_qb) & (d.sal > 49000)
    no_qb = (d.stk >= 2) & (d.qb_rb == 0) & (d.back >= 1) & (d[f'long3_{tag}'] <= 1) & (d[f'sum_{tag}'] >= 100) & (imp.fillna(99) >= 21) & (~d.dst_vs_qb) & (d.sal > 49000)
    res += [lift(allk, f'ALL NINE ({tag})'), lift(no_qb, f'all but the QB-ownership rule ({tag})'), lift(no_qb & (d[f'qb_own_{tag}'] >= 10), f'  the other eight, QB 10%+ ({tag})')]
ours = (d.stk >= 2) & (d.back >= 1) & (d.qb_rb == 0) & (d.dst_vs_any == 0) & (d.sal > 49200)
res.append(lift(ours, 'OUR BUILD RULES (QB+2, bring-back, no QB+RB, no DST vs own, <$800 left)'))
json.dump(res, open(f'{OUT}/ninerules.json', 'w'), indent=0)
print(f"\n{len(d):,} entries, {int(d.top1.sum()):,} in the top 1%\n{'rule':78s} {'field':>6s} {'top1% lift':>10s} {'wks>1':>6s} {'top0.1%':>8s} {'wks>1':>6s}")
for r in res: print(f"{r['rule']:78s} {100 * r['field']:5.1f}% {r['top1']:10.2f} {r['top1_weeks']:>6s} {r['top01']:8.2f} {r['top01_weeks']:>6s}")

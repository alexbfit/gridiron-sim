import gzip, json, glob, os, collections, pickle, numpy as np, pandas as pd
D = '/mnt/project-files/data/sabersim/scrape-2026-12-15'
I = pd.read_csv(f'{D}/contests_index_nfl_2026-12-07_to_12-20.csv', dtype={'contest_id': str}); I = I[(I.game_type != 'Classic') & I.is_final]
want = set(I.slate_id); slates = {}
for f in sorted(glob.glob(f'{D}/ss_pack_*.jsonl.gz')):
    for line in gzip.open(f, 'rt'):
        d = json.loads(line); s = d.get('slate') or {}
        if s.get('id') not in want: continue
        has = bool(d.get('projections')) and bool(d.get('actuals'))
        if s['id'] not in slates or (has and not slates[s['id']][1]): slates[s['id']] = (d, has)
out = {}
for sid, (d, _) in slates.items():
    proj = {}
    for v in (d.get('projections') or {}).values():
        for p in v.get('projections', []): proj[p['pid']] = p
    act = {}
    for v in (d.get('actuals') or {}).values():
        for pid, a in (v.get('players') or {}).items(): act[pid] = a.get('dk_actual')
    rows = {}
    for p in d['slatePlayers']['players']:
        r = rows.setdefault(p['pid'], dict(pid=p['pid'], name=p['name'], team=p['team'], pos=p.get('position')))
        if p['pos'] == ['CPT']: r['csal'] = p['price']
        else: r['sal'] = p['price']
    g = pd.DataFrame(rows.values()).dropna(subset=['sal', 'csal'])
    pr = lambda pid, k: (proj.get(pid) or {}).get(k)
    g['proj'] = [pr(x, 'dk_points') for x in g.pid]
    for q in (25, 50, 75, 85, 95, 99): g[f'p{q}'] = [pr(x, f'dk_{q}_percentile') for x in g.pid]
    g['act'] = [act.get(x) for x in g.pid]
    g['pos'] = g.pos.replace({'D': 'DST', 'DEF': 'DST'})
    out[sid] = dict(name=d['slate']['name'], g=g)
print({v['name']: (int(v['g'].proj.notna().sum()), sorted(v['g'].pos.dropna().unique())) for v in out.values()})
recs = []; bad = []
for r in I.itertuples():
    if r.slate_id not in out: continue
    R = pickle.load(open(f'lb/{r.contest_id}.pkl', 'rb'))
    if not R['pts']: continue
    g = out[r.slate_id]['g']; A = dict(zip(g.pid, g.act.fillna(0)))
    pts = np.array(R['pts'], float); pay = np.array(R['pay'], float)
    rec = np.array([1.5 * A.get(l[0], np.nan) + sum(A.get(p, np.nan) for p in l[1:]) if len(l) == 6 else np.nan for l in R['lu']])
    err = np.nanmax(np.abs(rec - pts))
    if not err < 0.05: bad.append((r.slate_name, len(pts), err))
    o = np.argsort(-pts)
    recs.append(dict(cid=r.contest_id, slate=r.slate_id, game=r.slate_name, date=r.date, N=len(pts), mpu=r.max_per_user, fee=r.entry_fee, pool=r.prize_pool,
                     name=r.name, pts=pts[o], pay=pay[o], keys=collections.Counter((l[0],) + tuple(sorted(l[1:])) for l in R['lu'] if len(l) == 6)))
print('contests', len(recs), 'bad', len(bad), bad[:5])
pickle.dump(dict(slates=out, recs=recs), open('sd26.pkl', 'wb'))

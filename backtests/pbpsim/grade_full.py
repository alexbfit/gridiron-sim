import pandas as pd, numpy as np, sys
st = pd.concat([pd.read_csv(f'/root/nfl/stats_{y}.csv.gz', low_memory=False) for y in (2025, 2026)]); st = st[st.season_type == 'REG']
f = lambda c: st[c].fillna(0)
st['dk'] = (f('passing_yards') * .04 + f('passing_tds') * 4 - f('passing_interceptions') + 3 * (f('passing_yards') >= 300) + f('rushing_yards') * .1 + f('rushing_tds') * 6 + 3 * (f('rushing_yards') >= 100)
            + f('receptions') + f('receiving_yards') * .1 + f('receiving_tds') * 6 + 3 * (f('receiving_yards') >= 100) - f('rushing_fumbles_lost') - f('receiving_fumbles_lost') - f('sack_fumbles_lost'))
act = st.set_index(['season', 'week', 'player_id']).dk
base = None
for suf in sys.argv[1:]:
    b = pd.read_csv(f'/mnt/project-files/research/projections/pbp_raw_means{suf}.csv'); b = b[b.pos != 'DST']
    b['act'] = [act.get((s, w, g), np.nan) for s, w, g in zip(b.season, b.week, b.gsis_id)]; b = b.dropna(subset=['act'])
    b = b[(b.season == 2025) | (b.week >= 4)]
    if base is None: base = set(zip(b.season, b.week, b.gsis_id))
    c = b[[k in base for k in zip(b.season, b.week, b.gsis_id)]]   # common players with the first file
    r = lambda x: np.corrcoef(x.act, x['mean'])[0, 1]
    print(f'{suf or "raw":8} n {len(b):5} r {r(b):.3f} | common n {len(c)} r {r(c):.3f} | ' + ' '.join(f'{yr}-{p} {r(c[(c.season == yr) & (c.pos == p)]):.3f}' for yr in (2025, 2026) for p in ('QB', 'RB', 'WR', 'TE')))

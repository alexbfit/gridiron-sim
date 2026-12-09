"""Q441: SaberSim ladder shape, Early-Only vs Main on the same date (same players). Which ladder is better calibrated to
nflverse DK actuals, and do the labs' SS draws carry different same-team correlation? Players with SS proj >= 5, skill positions."""
import pandas as pd, numpy as np, glob, os, re, pickle, itertools
D = '/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players'
def key(s): return s.str.lower().str.replace(r'[^a-z]', '', regex=True).str.replace(r'(jr|sr|ii|iii|iv)$', '', regex=True)
# nflverse DK actuals (same formula as q416)
S = []
for yr, f in ((2024, 's2024.csv.gz'), (2025, 's2025.csv.gz'), (2026, 's26.csv.gz')):
    s = pd.read_csv('/home/user/nfv/' + f, low_memory=False); s = s[s.season_type == 'REG']
    s = s.fillna({c: 0 for c in s.columns if s[c].dtype != object}).copy()
    s['dk'] = (s.passing_yards * .04 + s.passing_tds * 4 - s.passing_interceptions + s.rushing_yards * .1 + s.rushing_tds * 6 + s.receptions
               + s.receiving_yards * .1 + s.receiving_tds * 6 - s.rushing_fumbles_lost - s.receiving_fumbles_lost - s.sack_fumbles_lost
               + 2 * (s.passing_2pt_conversions + s.rushing_2pt_conversions + s.receiving_2pt_conversions)
               + 3 * (s.passing_yards >= 300) + 3 * (s.rushing_yards >= 100) + 3 * (s.receiving_yards >= 100))
    S.append(s[['player_display_name', 'season', 'week', 'dk']].assign(season=yr))
S = pd.concat(S); S['key'] = key(S.player_display_name)
G = pd.read_csv('/home/user/nfv/games.csv'); G['gameday'] = pd.to_datetime(G.gameday)
wk = G[(G.weekday == 'Sunday') & (G.game_type == 'REG')].groupby(['season', 'week']).gameday.min().reset_index()
wk = {d.strftime('%Y-%m-%d'): (s, w) for s, w, d in wk.itertuples(index=False)}
Q = ['proj', 'proj_std', 'p25', 'p50', 'p75', 'p85', 'p95', 'p99']
rows = []
for fe in sorted(glob.glob(f'{D}/*Early-Only*.csv.gz')):
    dt = os.path.basename(fe)[:10]; fm = glob.glob(f'{D}/{dt}_dk_*-Main_*.csv.gz')
    if not fm or dt not in wk: continue
    e = pd.read_csv(fe); m = pd.read_csv(fm[0])
    for x in (e, m): x['key'] = key(x.name.astype(str))
    e = e[e.proj.notna() & (e.proj >= 5) & ~e.pos.astype(str).str.contains('DST')]; m = m[m.proj.notna()]
    j = e.merge(m[['key', 'team'] + Q], on=['key', 'team'], suffixes=('_e', '_m'))
    s, w = wk[dt]; j = j.merge(S[(S.season == s) & (S.week == w)][['key', 'dk']], on='key', how='left'); j['dk'] = j.dk.fillna(0.0)
    j['date'] = dt; j['season'] = s; rows.append(j)
J = pd.concat(rows); J['P'] = J.pos.astype(str).str.split('/').str[0]
print(f'common Early/Main players: {len(J)} over {J.date.nunique()} dates')
print('\nShape, Early / Main (median ratio of quantile/proj):')
for q in ('proj_std', 'p75', 'p85', 'p95', 'p99'):
    r = (J[q + '_e'] / J.proj_e) / (J[q + '_m'] / J.proj_m)
    print(f'  {q:8s} median ratio {r.median():.3f}  (Early {np.median(J[q+"_e"]/J.proj_e):.3f} vs Main {np.median(J[q+"_m"]/J.proj_m):.3f})')
print(f'  proj    Early/Main median {np.median(J.proj_e / J.proj_m):.3f}, mean abs diff {np.mean(abs(J.proj_e - J.proj_m)):.2f}')
J['skew_e'] = (J.p95_e - J.p50_e) / (J.p50_e - J.p25_e).clip(lower=.1); J['skew_m'] = (J.p95_m - J.p50_m) / (J.p50_m - J.p25_m).clip(lower=.1)
print(f'  skew (p95-p50)/(p50-p25): Early {J.skew_e.median():.2f} vs Main {J.skew_m.median():.2f}')
print('\nCalibration on the same outcomes, share of actual >= quantile (nominal p75 .25, p85 .15, p95 .05, p99 .01):')
for lab, d in (('all', J), ('2024', J[J.season == 2024]), ('2025', J[J.season == 2025]), ('2026', J[J.season == 2026])):
    out = []
    for q, nom in (('p50', .5), ('p75', .25), ('p85', .15), ('p95', .05), ('p99', .01)):
        out.append(f"{q} {(d.dk >= d[q+'_e']).mean():.3f}/{(d.dk >= d[q+'_m']).mean():.3f}")
    print(f'  {lab:4s} (n {len(d)}) E/M: ' + '  '.join(out))
for p in ('QB', 'RB', 'WR', 'TE'):
    d = J[J.P == p]
    print(f'  {p} (n {len(d)}) E/M: ' + '  '.join(f"{q} {(d.dk >= d[q+'_e']).mean():.3f}/{(d.dk >= d[q+'_m']).mean():.3f}" for q in ('p85', 'p95', 'p99'))
      + f"  sd ratio {np.median(d.proj_std_e/d.proj_std_m):.3f}")
# pinball (quantile) loss: which ladder scores the outcomes better
def pin(y, qv, t): u = y - qv; return np.mean(np.maximum(t * u, (t - 1) * u))
print('\nPinball loss E vs M (lower better):', '  '.join(f"{q} {pin(J.dk, J[q+'_e'], t):.3f}/{pin(J.dk, J[q+'_m'], t):.3f}" for q, t in (('p50', .5), ('p75', .75), ('p85', .85), ('p95', .95), ('p99', .99))))
J.to_pickle('/home/user/q441.pkl')
# same-team correlation of the labs' SS draws: Early labs (labx) vs main labs (t375labs) on the same date
def loadlabs(d, kind=None):
    L = {}
    for f in glob.glob(f'{d}/lab_*.pkl'):
        l = pickle.load(open(f, 'rb'))
        if kind and kind not in (l.get('kind') or ''): continue
        L.setdefault(str(l['date'])[:10], l)
    return L
E = loadlabs('/home/user/labx', 'Early'); Mn = loadlabs('/home/user/t375labs')
ce, cm, roles = [], [], []
for dt in sorted(set(E) & set(Mn)):
    e, m = E[dt], Mn[dt]
    mk = {(p['name'], p['team']): i for i, p in m['P'].items()}
    common = [(i, mk[(p['name'], p['team'])]) for i, p in e['P'].items() if (p['name'], p['team']) in mk and p['pos'] in ('QB', 'RB', 'WR', 'TE', 'DST') and p.get('proj', 0) >= 5]
    byteam = {}
    for i, j in common: byteam.setdefault(e['P'][i]['team'], []).append((i, j))
    for t, lst in byteam.items():
        for (a, a2), (b, b2) in itertools.combinations(lst, 2):
            xe = np.corrcoef(e['X'][a]['ss'], e['X'][b]['ss'])[0, 1]; xm = np.corrcoef(m['X'][a2]['ss'], m['X'][b2]['ss'])[0, 1]
            ce.append(xe); cm.append(xm); roles.append('-'.join(sorted((e['P'][a]['pos'], e['P'][b]['pos']))))
ce, cm, roles = np.array(ce), np.array(cm), np.array(roles)
print(f'\nSame-team pair corr of lab SS draws, Early vs Main, {len(ce)} pairs on {len(set(E) & set(Mn))} dates: mean {np.nanmean(ce):+.3f} vs {np.nanmean(cm):+.3f}')
for r in ('QB-WR', 'QB-TE', 'QB-RB', 'RB-WR', 'WR-WR', 'DST-QB', 'DST-RB'):
    k = roles == r
    if k.sum() > 10: print(f'  {r:7s} n {k.sum():4d}: {np.nanmean(ce[k]):+.3f} vs {np.nanmean(cm[k]):+.3f}')
# are the Early and Main draws the same realizations, or independent re-draws of the same law?
same, opp_e, opp_m = [], [], []
for dt in sorted(set(E) & set(Mn)):
    e, m = E[dt], Mn[dt]; mk = {(p['name'], p['team']): i for i, p in m['P'].items()}
    cm_ = [(i, mk[(p['name'], p['team'])]) for i, p in e['P'].items() if (p['name'], p['team']) in mk and p.get('proj', 0) >= 5]
    for i, j in cm_: same.append(np.corrcoef(e['X'][i]['ss'], m['X'][j]['ss'])[0, 1])
    qb = [(i, j) for i, j in cm_ if e['P'][i]['pos'] == 'QB']
    for (i, j) in qb:
        for (a, b) in cm_:
            if e['P'][a]['team'] == e['P'][i]['opp'] and e['P'][a]['pos'] in ('WR', 'QB'):
                opp_e.append(np.corrcoef(e['X'][i]['ss'], e['X'][a]['ss'])[0, 1]); opp_m.append(np.corrcoef(m['X'][j]['ss'], m['X'][b]['ss'])[0, 1])
print(f'\nDraw-by-draw corr of the same player, Early lab vs Main lab: median {np.nanmedian(same):+.3f} (1 = identical draws, 0 = independent re-draws), n {len(same)}')
print(f'QB vs opposing QB/WR corr: Early {np.nanmean(opp_e):+.3f} vs Main {np.nanmean(opp_m):+.3f} (n {len(opp_e)})')

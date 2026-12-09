# Q411 momentum (Alex 12/9): does recent team / player form predict next week beyond the market?
# Team: nflverse closing lines 2024-26. Player: SaberSim main-slate projection as the market, nflverse DK actuals.
# Fit 2024, hold 2025-26. Only prior weeks enter features.
import pandas as pd, numpy as np, glob, os, re
G = pd.read_csv('/home/user/nfv/games.csv'); G = G[(G.season >= 2023) & (G.game_type == 'REG') & G.home_score.notna()]
rows = []
for _, g in G.iterrows():
    for side, opp, sgn in (('home', 'away', 1), ('away', 'home', -1)):
        imp = (g.total_line + sgn * g.spread_line) / 2
        rows.append(dict(season=g.season, week=g.week, team=g[side + '_team'], pts=g[side + '_score'], opp_pts=g[opp + '_score'],
                         imp=imp, cover=(sgn * (g.home_score - g.away_score) - sgn * g.spread_line) > 0))
T = pd.DataFrame(rows).sort_values(['team', 'season', 'week'])
T['res'] = T.pts - T.imp; T['pd'] = T.pts - T.opp_pts; T['win'] = (T.pd > 0).astype(int)
g = T.groupby(['team', 'season'])
for k in (1, 3):
    T[f'res{k}'] = g.res.transform(lambda s: s.shift(1).rolling(k, min_periods=k).mean())
    T[f'pd{k}'] = g.pd.transform(lambda s: s.shift(1).rolling(k, min_periods=k).mean())
T['resS'] = g.res.transform(lambda s: s.shift(1).expanding().mean())
T['streak'] = g.win.transform(lambda s: s.shift(1).groupby((s.shift(1) != 1).cumsum()).cumsum().fillna(0))
def corr(df, f, y='res'):
    d = df[[f, y]].dropna(); return d[f].corr(d[y]), len(d)
print('TEAM: corr(feature, next pts - implied)  [2024 | 2025 | 2026]')
for f in ('res1', 'res3', 'resS', 'pd3', 'streak'):
    out = [f'{corr(T[T.season == s], f)[0]:+.3f} (n {corr(T[T.season == s], f)[1]})' for s in (2024, 2025, 2026)]
    print(f'  {f:7s}', ' | '.join(out))
for s in (2024, 2025, 2026):
    d = T[(T.season == s)].dropna(subset=['res3'])
    hot = d[d.res3 >= 5]; cold = d[d.res3 <= -5]
    print(f'  {s}: beat implied by 5+/g over last 3: next res {hot.res.mean():+.2f} (n {len(hot)}), cover {hot.cover.mean():.3f}; '
          f'missed by 5+: {cold.res.mean():+.2f} (n {len(cold)}), cover {cold.cover.mean():.3f}; all {d.res.mean():+.2f}')
d = T[T.season == 2024].dropna(subset=['res3']); b = np.polyfit(d.res3, d.res, 1)[0]
for s in (2025, 2026):
    h = T[T.season == s].dropna(subset=['res3']); r0 = h.res - h.res.mean(); r1 = r0 - b * (h.res3 - h.res3.mean())
    print(f'  fit-2024 slope on res3 {b:+.3f}; hold {s}: residual MSE {np.mean(r0**2):.2f} -> {np.mean(r1**2):.2f}')

# ---------- player level ----------
def dk(s):
    p = (s.passing_yards * .04 + s.passing_tds * 4 - s.passing_interceptions + s.rushing_yards * .1 + s.rushing_tds * 6
         + s.receptions + s.receiving_yards * .1 + s.receiving_tds * 6
         - s.rushing_fumbles_lost.fillna(0) - s.receiving_fumbles_lost.fillna(0) - s.sack_fumbles_lost.fillna(0)
         + 2 * (s.passing_2pt_conversions.fillna(0) + s.rushing_2pt_conversions.fillna(0) + s.receiving_2pt_conversions.fillna(0))
         + 3 * (s.passing_yards >= 300) + 3 * (s.rushing_yards >= 100) + 3 * (s.receiving_yards >= 100))
    return p
S = []
for yr, f in ((2024, 's2024.csv.gz'), (2025, 's2025.csv.gz'), (2026, 's26.csv.gz')):
    s = pd.read_csv('/home/user/nfv/' + f, low_memory=False); s = s[s.season_type == 'REG'].fillna({c: 0 for c in s.columns if s[c].dtype != object})
    s['dk'] = dk(s); s['season'] = yr; S.append(s[['player_display_name', 'team', 'season', 'week', 'position', 'dk']])
S = pd.concat(S); S['key'] = S.player_display_name.str.lower().str.replace(r'[^a-z]', '', regex=True).str.replace(r'(jr|sr|ii|iii|iv)$', '', regex=True)
P = []
for f in sorted(glob.glob('/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players/*Main*.csv.gz')):
    dt = os.path.basename(f)[:10]; p = pd.read_csv(f); p = p[p.proj.notna() & (p.proj >= 5)]
    p['date'] = pd.Timestamp(dt); P.append(p[['name', 'team', 'pos', 'salary', 'proj', 'date']])
P = pd.concat(P); P = P[~P.pos.isin(['DST', 'D'])]
P['key'] = P.name.str.lower().str.replace(r'[^a-z]', '', regex=True).str.replace(r'(jr|sr|ii|iii|iv)$', '', regex=True)
# map slate date -> season/week via games.csv sunday dates
G['gameday'] = pd.to_datetime(G.gameday)
wk = G[G.weekday == 'Sunday'].groupby(['season', 'week']).gameday.min().reset_index().rename(columns={'gameday': 'date'})
P = P.merge(wk, on='date', how='inner')
M = P.merge(S[['key', 'season', 'week', 'dk']], on=['key', 'season', 'week'], how='left')
M['dk'] = M.dk.fillna(0.0)  # inactive / no stats = 0 (pre-lock SS projection stands)
M['res'] = M.dk - M.proj
M = M.sort_values(['key', 'season', 'week'])
gp = M.groupby(['key', 'season'])
M['res3'] = gp.res.transform(lambda s: s.shift(1).rolling(3, min_periods=2).mean())
M['dk3'] = gp.dk.transform(lambda s: s.shift(1).rolling(3, min_periods=2).mean())
M['dkS'] = gp.dk.transform(lambda s: s.shift(1).expanding(min_periods=3).mean())
M['hot'] = M.dk3 - M.dkS          # last 3 vs season-to-date form
M['ratio'] = M.res / M.proj
print('\nPLAYER (SaberSim main-slate proj >= 5): corr(feature, next actual - SS proj)  [2024 | 2025 | 2026]')
for f in ('res3', 'hot'):
    out = []
    for s in (2024, 2025, 2026):
        d = M[M.season == s].dropna(subset=[f]); out.append(f'{d[f].corr(d.res):+.3f} (n {len(d)})')
    print(f'  {f:5s}', ' | '.join(out))
for s in (2024, 2025, 2026):
    d = M[M.season == s].dropna(subset=['hot']); q = d.hot.quantile([.1, .9])
    hi = d[d.hot >= q.iloc[1]]; lo = d[d.hot <= q.iloc[0]]
    print(f'  {s}: hottest 10% (last3 - season {q.iloc[1]:+.1f}+): next vs SS {hi.res.mean():+.2f}, ceiling rate(>=1.5x proj) {(hi.ratio >= .5).mean():.3f}; '
          f'coldest 10%: {lo.res.mean():+.2f}, {(lo.ratio >= .5).mean():.3f}; all {d.res.mean():+.2f}, {(d.ratio >= .5).mean():.3f}')
    for pos in ('QB', 'RB', 'WR', 'TE'):
        e = d[d.pos.astype(str).str.contains(pos)]
        if len(e) > 50: print(f'     {pos}: corr(hot, res) {e.hot.corr(e.res):+.3f}  corr(res3, res) {e.res3.corr(e.res):+.3f}  n {len(e)}')
M.to_pickle('/home/user/q411_players.pkl'); T.to_pickle('/home/user/q411_teams.pkl')

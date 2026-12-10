"""Q546: P(play) by official injury-report status and hours before tip (reports 2021-22 fit, 2022-23 hold) joined to ESPN box."""
import re, unicodedata, numpy as np, pandas as pd
R = pd.read_csv('/root/ext/NBA-injury-reports/0-data/reports/raw_injury_reports.csv', low_memory=False)
R = R[R.file.str.contains('/202[23]/')].copy()
for c in ('game_date', 'game_time', 'matchup', 'team'): R[c] = R.groupby('file')[c].ffill()
R = R[R.player_name.notna() & R.current_status.isin(['Out', 'Questionable', 'Probable', 'Doubtful', 'Available'])]
R['rep'] = pd.to_datetime(R.head_info.str.extract(r'(\d+/\d+/\d+ \d+:\d+ [AP]M)')[0], format='%m/%d/%y %I:%M %p')
R['tip'] = pd.to_datetime(R.game_date + ' ' + R.game_time.str.extract(r'(\d+:\d+)')[0] + ' PM', format='%m/%d/%Y %I:%M %p', errors='coerce')
R['hrs'] = (R.tip - R.rep).dt.total_seconds() / 3600
R = R[(R.hrs > -0.5) & R.hrs.notna()]
def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    if ',' in s: a, b = s.split(',', 1); s = b + ' ' + a
    s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s); return re.sub(r'[^a-z]', '', s)
R['nm'] = R.player_name.map(norm); R['date'] = pd.to_datetime(R.game_date).dt.strftime('%Y-%m-%d')
B = pd.concat([pd.read_parquet(f'/root/nbapbp/raw/player_box_{y}.parquet') for y in (2022, 2023)])
B['nm'] = B.athlete_display_name.map(norm); B['date'] = pd.to_datetime(B.game_date).dt.strftime('%Y-%m-%d')
B['played'] = (~B.did_not_play.astype(bool)) & (B.minutes.fillna(0) > 0)
B['team'] = B.team_display_name
J = R.merge(B[['nm', 'date', 'team', 'played', 'minutes', 'season']], on=['nm', 'date', 'team'], how='left')
print('rows', len(J), 'matched', J.played.notna().mean().round(3))
J = J[J.played.notna()]
# not in box at all => inactive/not with team: treat unmatched separately (dropped)
J['hb'] = pd.cut(J.hrs, [-1, 1, 3, 6, 12, 48], labels=['<1h', '1-3h', '3-6h', '6-12h', '12h+'])
# latest report per player-game within each horizon: P(play | status at horizon)
out = []
for h in (0.5, 2, 5, 9):
    x = J[J.hrs >= h].sort_values('rep').groupby(['nm', 'date']).tail(1)
    out.append(x.groupby(['season', 'current_status']).played.agg(['mean', 'size']).rename(columns={'mean': f'p@{h}h', 'size': f'n@{h}h'}))
T = pd.concat(out, axis=1); print(T.round(3).to_string())
# changes: Q at ~9h -> final status
x9 = J[J.hrs >= 9].sort_values('rep').groupby(['nm', 'date']).tail(1)[['nm', 'date', 'current_status']].rename(columns={'current_status': 's9'})
xf = J.sort_values('rep').groupby(['nm', 'date']).tail(1)[['nm', 'date', 'current_status', 'played', 'season']]
M = x9.merge(xf, on=['nm', 'date'])
print(pd.crosstab(M.s9, M.current_status, normalize='index').round(3))
# Brier on 2023 (hold) of status-at-9h table fit on 2022 vs const
fit = M[M.season == 2022].groupby('s9').played.mean(); te = M[M.season == 2023]
p = te.s9.map(fit).fillna(M[M.season == 2022].played.mean())
print('Brier hold 2023: status@9h table %.4f  constant %.4f' % (((p - te.played) ** 2).mean(), ((M[M.season == 2022].played.mean() - te.played) ** 2).mean()))
J.to_parquet('/root/nbapbp/q546.parquet')

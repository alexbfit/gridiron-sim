"""Pull historical pre-kickoff player props (The Odds API) for NIGHT / non-Sunday-day NFL games (Q481, Alex OK'd 12/10 00:02Z:
"Pull 2024-25 night games", ~8,500 credits). Games: REG TNF (Thursday 19:00+ ET), SNF (Sunday 19:00+) and
MNF (every Monday game), from nflverse games.csv: 56 a season. 6 core markets x 10 credits ~ 60/game, ~6,800 for 2024-25. Snapshot per game: kickoff - 2h (pre-lock, honest for backtests).
usage: ODDS_API_KEY=... python pull_night_props.py 2024 [2025 ...]  -> props_<season>_night_core.csv.gz (same columns as the 7am files
+ snapshot, slot). Stops when credits left < MIN_LEFT (default 2500)."""
import sys, os, json, csv, gzip, time, datetime as dt, urllib.request, urllib.parse, io, zoneinfo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'jobs'))
from props import NAME_TO_ABBR
KEY = os.environ['ODDS_API_KEY']
API = 'https://api.the-odds-api.com/v4/historical/sports/americanfootball_nfl'
MARKETS = os.environ.get('MARKETS', 'player_pass_yds,player_pass_tds,player_rush_yds,player_reception_yds,player_receptions,player_anytime_td')   # lines/totals come from nflverse games.csv
MIN_LEFT = int(os.environ.get('MIN_LEFT', 2500)); ET = zoneinfo.ZoneInfo('America/New_York')
ABBR = dict(NAME_TO_ABBR); ABBR['Los Angeles Rams'] = 'LA'; ABBR['Los Angeles Chargers'] = 'LAC'
FIX = {'LAR': 'LA'}
def get(path, params):
    params = dict(params, apiKey=KEY)
    for t in range(5):
        try:
            with urllib.request.urlopen(f'{API}/{path}?{urllib.parse.urlencode(params)}', timeout=60) as r:
                return json.load(r), int(r.headers.get('x-requests-remaining', -1)), int(r.headers.get('x-requests-last', 0))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503): time.sleep(5 * (t + 1)); continue
            raise
    raise SystemExit('too many retries')
games = list(csv.DictReader(io.StringIO(urllib.request.urlopen('https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv', timeout=60).read().decode())))
spent = 0
for season in [int(s) for s in sys.argv[1:]]:
    G = [g for g in games if int(g['season']) == season and g['game_type'] == 'REG' and g['gametime']
         and ((g['weekday'] in ('Thursday', 'Sunday') and g['gametime'] >= '19:00') or g['weekday'] == 'Monday')]
    print(f'{season}: {len(G)} night / non-Sunday-day games', flush=True)
    rows, evcache = [], {}
    for g in G:
        ko = dt.datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=ET)
        snap = (ko - dt.timedelta(hours=2)).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        slot = 'TNF' if g['weekday'] == 'Thursday' and g['gametime'] >= '19:00' else 'MNF' if g['weekday'] == 'Monday' else 'SNF' if g['weekday'] == 'Sunday' else g['weekday'][:3].upper() + g['gametime'][:2]
        if snap not in evcache:
            evcache[snap], left, last = get('events', {'date': snap}); spent += last
        want = {FIX.get(g['home_team'], g['home_team']), FIX.get(g['away_team'], g['away_team'])}
        ev = [e for e in evcache[snap].get('data', []) if {ABBR.get(e['home_team'], e['home_team']), ABBR.get(e['away_team'], e['away_team'])} == want]
        if not ev:
            print(f'  wk {g["week"]} {g["away_team"]}@{g["home_team"]}: no event at {snap}', flush=True); continue
        e = ev[0]
        x, left, last = get(f'events/{e["id"]}/odds', {'date': snap, 'regions': 'us', 'oddsFormat': 'american', 'markets': MARKETS}); spent += last
        d = x.get('data') or {}
        n0 = len(rows)
        for b in d.get('bookmakers', []):
            for m in b['markets']:
                for o in m['outcomes']:
                    rows.append([int(g['week']), d.get('id'), d.get('commence_time'), d.get('home_team'), d.get('away_team'), b['title'], m['key'], o['name'], o.get('description', ''), o.get('price', ''), o.get('point', ''), snap, slot])
        print(f'  wk {g["week"]} {slot} {g["away_team"]}@{g["home_team"]} snap {snap}: {len(rows) - n0} rows, {last} credits, {left} left (spent {spent})', flush=True)
        if left < MIN_LEFT:
            print(f'stopping: {left} credits left'); break
        time.sleep(0.3)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f'props_{season}_night_core.csv.gz')
    with gzip.open(out, 'wt', newline='') as fh:
        w = csv.writer(fh); w.writerow(['week', 'game_id', 'commence_time', 'home_team', 'away_team', 'bookmaker', 'market', 'label', 'player', 'price', 'point', 'snapshot', 'slot']); w.writerows(rows)
    print('wrote', out, len(rows), 'rows', flush=True)
    if left < MIN_LEFT: break
print('credits spent', spent)

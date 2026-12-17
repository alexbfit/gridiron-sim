"""Probe 2: historical coverage of Pinnacle/Circa props at our build times. Prints counts only."""
import os, json, urllib.request, urllib.parse, collections
KEY = os.environ["ODDS_API_KEY"]; B = "https://api.the-odds-api.com/v4"
BOOKS = "pinnacle,circasports,fanduel,betonlineag,draftkings,betmgm,williamhill_us,betrivers,fanatics,bovada"
def get(path, q):
    q = dict(q, apiKey=KEY); url = f"{B}/{path}?{urllib.parse.urlencode(q)}"
    try:
        r = urllib.request.urlopen(url, timeout=30); h = r.headers; d = json.load(r)
        print(f"  cost={h.get('x-requests-last')} used={h.get('x-requests-used')} remaining={h.get('x-requests-remaining')}"); return d
    except urllib.error.HTTPError as e:
        print(f"  ERROR {e.code}: {e.read()[:200]}"); return None
def show(d, label):
    out = []
    for b in (d or {}).get("bookmakers", []):
        n = sum(len(m["outcomes"]) for m in b["markets"]) // 2
        out.append(f"{b['key']}:{n}")
    print(f"{label}: {' '.join(out) or 'NONE'}")
for sport, date, mk, n in [("americanfootball_nfl", "2025-11-30T12:00:00Z", "player_reception_yds", 4),
                           ("americanfootball_nfl", "2025-10-19T12:00:00Z", "player_reception_yds", 3),
                           ("basketball_nba", "2025-11-19T20:00:00Z", "player_points", 3),
                           ("basketball_nba", "2026-01-14T20:00:00Z", "player_points", 3),
                           ("basketball_nba", "2026-12-12T20:00:00Z", "player_points", 3)]:
    h = get(f"historical/sports/{sport}/events", {"date": date})
    evs = [e for e in (h or {}).get("data", []) if e["commence_time"] > date][:n]
    for ev in evs:
        d = get(f"historical/sports/{sport}/events/{ev['id']}/odds", {"date": date, "bookmakers": BOOKS, "markets": mk, "oddsFormat": "american"})
        show((d or {}).get("data"), f"{sport} {date} {ev['away_team']}@{ev['home_team']} ko {ev['commence_time']}")

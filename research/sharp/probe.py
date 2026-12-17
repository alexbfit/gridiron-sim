"""Probe which 'sharp' books The Odds API returns for us, and at what credit cost. Prints only counts."""
import os, json, urllib.request, urllib.parse, collections, sys
KEY = os.environ["ODDS_API_KEY"]; B = "https://api.the-odds-api.com/v4"
SHARP = "pinnacle,circasports,bookmakereu,betonlineag,lowvig,kalshi,fanduel,novig,prophetx,betcris"
def get(path, q):
    q = dict(q, apiKey=KEY); url = f"{B}/{path}?{urllib.parse.urlencode(q)}"
    try:
        r = urllib.request.urlopen(url, timeout=30); h = r.headers
        d = json.load(r); print(f"  [{path.split('/')[-1]} {q.get('markets','')}] used={h.get('x-requests-last')} remaining={h.get('x-requests-remaining')}")
        return d
    except urllib.error.HTTPError as e:
        print(f"  ERROR {e.code} {path} {q.get('markets')}: {e.read()[:300]}"); return None
def books(evs, label):
    evs = evs if isinstance(evs, list) else [evs]
    c = collections.Counter(); mk = collections.defaultdict(set)
    for ev in evs:
        if not ev: continue
        for b in ev.get("bookmakers", []):
            c[b["key"]] += 1
            for m in b.get("markets", []): mk[b["key"]].add(m["key"])
    print(f"{label}: " + (", ".join(f"{k}({c[k]}; {sorted(mk[k])})" for k in c) or "NONE"))
for sport, props in [("basketball_nba", "player_points,player_rebounds,player_assists"),
                     ("americanfootball_nfl", "player_reception_yds,player_rush_yds,player_pass_yds")]:
    print(f"=== {sport}")
    # main lines, by named bookmakers (counts as 1 region per 10 books)
    d = get(f"sports/{sport}/odds", {"bookmakers": SHARP, "markets": "spreads,totals", "oddsFormat": "american"})
    books(d or [], "main lines (current)")
    for region in ["us_ex", "eu"]:
        d = get(f"sports/{sport}/odds", {"regions": region, "markets": "totals", "oddsFormat": "american"})
        books(d or [], f"totals region={region}")
    evs = get(f"sports/{sport}/events", {}) or []
    for ev in evs[:2]:
        d = get(f"sports/{sport}/events/{ev['id']}/odds", {"bookmakers": SHARP, "markets": props, "oddsFormat": "american"})
        books(d, f"props {ev['away_team']}@{ev['home_team']} {ev['commence_time']}")
# historical: one past game each, props from named sharp books (10 credits x markets)
for sport, date, mk in [("americanfootball_nfl", "2025-11-16T16:00:00Z", "player_reception_yds"),
                        ("basketball_nba", "2025-12-10T22:00:00Z", "player_points")]:
    h = get(f"historical/sports/{sport}/events", {"date": date})
    if h and h.get("data"):
        ev = h["data"][0]
        d = get(f"historical/sports/{sport}/events/{ev['id']}/odds", {"date": date, "bookmakers": SHARP, "markets": mk, "oddsFormat": "american"})
        books((d or {}).get("data"), f"HIST {sport} {date} {ev['away_team']}@{ev['home_team']} {mk}")
    h = get(f"historical/sports/{sport}/odds", {"date": date, "bookmakers": SHARP, "markets": "spreads,totals", "oddsFormat": "american"})
    books((h or {}).get("data", []), f"HIST {sport} {date} main lines")

"""Historical Pinnacle/exchange lines for the sharp-blend test (Alex's OK: ~2,000 credits after the Jan 1 reset).
1) spreads+totals, all games, 7 AM ET each 2025 Sunday (20 credits a week); 2) receiving + rushing yards for the archived
2025 main-slate games, odd weeks first (20 credits a game). Hard cap CAP; refuses to start if credits have not reset."""
import csv, datetime as dt, gzip, json, os, time, urllib.error, urllib.parse, urllib.request
KEY = os.environ["ODDS_API_KEY"]; B = "https://api.the-odds-api.com/v4"; S = "americanfootball_nfl"
BOOKS = "pinnacle,circasports,novig,prophetx,kalshi,fanduel,draftkings,betonlineag,williamhill_us,betmgm"
CAP, MIN_START = 2000, 15000
spent = 0
def get(path, **q):
    global spent
    url = f"{B}/{path}?{urllib.parse.urlencode(dict(q, apiKey=KEY))}"
    for t in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                spent += int(r.headers.get("x-requests-last") or 0)
                return json.load(r), int(float(r.headers.get("x-requests-remaining") or -1))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503): time.sleep(5 * (t + 1)); continue
            print("  HTTP", e.code, path); return None, None      # never print the url: it holds the key
    return None, None
_, left = get(f"sports/{S}/events")
print("credits remaining at start:", left)
if left is None or left < MIN_START: raise SystemExit("credits have not reset - nothing pulled")
games = {}
with gzip.open("data/props_hist/props_2025_7am_core.csv.gz", "rt") as fh:
    for r in csv.DictReader(fh): games.setdefault(int(r["week"]), {})[r["game_id"]] = (r["commence_time"], r["home_team"], r["away_team"])
def snap(w):
    d = min(c[0] for c in games[w].values())[:10]
    return f"{d}T{11 if d < '2025-11-02' else 12}:00:00Z"
rows = []
def add(w, g):
    for b in g.get("bookmakers", []):
        for m in b["markets"]:
            for o in m["outcomes"]:
                rows.append([w, g["id"], g["commence_time"], g["home_team"], g["away_team"], b["key"], m["key"], o["name"], o.get("description", ""), o.get("price", ""), o.get("point", "")])
for w in sorted(games):
    d, left = get(f"historical/sports/{S}/odds", date=snap(w), bookmakers=BOOKS, markets="spreads,totals", oddsFormat="american")
    for g in (d or {}).get("data", []): add(w, g)
print("main lines done; spent", spent)
n = 0
for w in [x for x in sorted(games) if x % 2] + [x for x in sorted(games) if x % 2 == 0]:
    if spent + 20 * len(games[w]) > CAP: break                 # whole weeks only, so no game is picked by hand
    for gid in games[w]:
        d, left = get(f"historical/sports/{S}/events/{gid}/odds", date=snap(w), bookmakers=BOOKS, markets="player_reception_yds,player_rush_yds", oddsFormat="american")
        if d and d.get("data"): add(w, d["data"]); n += 1
        time.sleep(0.3)
    print(f"wk {w} {snap(w)}: {len(games[w])} games; spent {spent}, left {left}", flush=True)
with gzip.open("data/props_hist/props_2025_7am_sharp.csv.gz", "wt", newline="") as fh:
    x = csv.writer(fh); x.writerow("week,game_id,commence_time,home_team,away_team,bookmaker,market,label,player,price,point".split(",")); x.writerows(rows)
print("rows", len(rows), "prop games", n, "spent", spent, "left", left)

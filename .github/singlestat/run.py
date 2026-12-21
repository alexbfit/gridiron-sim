"""One-off thread build: DK "Single Stat" Total Yards contest, NE @ KC (12/21). Reads only: no database writes.
1. Runs the live sim (10,000 draws) for this one game and keeps each player's rushing + receiving yards per draw.
2. Pulls the current yardage props and alternate ladders from the Odds API.
Everything is printed to the log (OUT ... lines) for the thread to analyse."""
import base64, gzip, json, os, sys, urllib.parse, urllib.request
sys.path.insert(0, "jobs")
import numpy as np
import types

src = open("jobs/simulate.py", encoding="utf-8").read()
mark = "                touches = recs[:, i] + cars[:, j]\n"
assert src.count(mark) == 1
src = src.replace(mark, mark + "                YARDS[s['player_name']] = (s['team'], s['position'], np.round(ryds[:, i]), np.round(cyds[:, j]))\n")
sim = types.ModuleType("sim_yards"); sim.__file__ = "jobs/simulate.py"; sim.YARDS = {}
exec(compile(src, "jobs/simulate.py", "exec"), sim.__dict__)

client = sim.get_client(need_write=False)
slate, sal = sim.load_slate(client, "DK-2026-15-sunmon", False)
sal = [s for s in sal if s["team"] in ("NE", "KC") and s["player_name"] != "TreVeyon Henderson"]   # ruled out 12/20
ctx = sim.load_context(client, slate["season"], slate["week"], [s["player_id"] for s in sal if s["player_id"] and not s["player_id"].startswith("DST_")])
slate["game_ids"] = ["2026_15_NE_KC"]
sim.simulate(slate, sal, ctx, 10000, seed=1221)
g = next(x for x in ctx["games"] if x["game_id"] == "2026_15_NE_KC")
print("OUT game", g["spread_line"], g["total_line"], g["forecast_wind"], g["forecast_gust"], "qb", {t: sim.DIAG[t]["qb"] for t in ("NE", "KC")})
for s in sal:
    if s["player_name"] in sim.YARDS and s["site_player_id"] in sim.PLAY_USED:
        print("OUT playprob", s["player_name"], s["status"], sim.PLAY_USED[s["site_player_id"]])
names = sorted(sim.YARDS, key=lambda n: -(sim.YARDS[n][2] + sim.YARDS[n][3]).mean())[:24]
for n in names:
    t, p, r, c = sim.YARDS[n]; y = r + c
    print("OUT sim", n, t, p, "rec", round(r.mean(), 1), "rush", round(c.mean(), 1), "tot", round(y.mean(), 1), "p10/50/90/99", np.percentile(y, [10, 50, 90, 99]))
M = np.stack([sim.YARDS[n][2] + sim.YARDS[n][3] for n in names]).astype("<i2")
b = base64.b64encode(gzip.compress(json.dumps(names).encode() + b"\n" + M.tobytes())).decode()
for i in range(0, len(b), 6000):
    print("MAT", b[i:i + 6000])

KEY = os.environ["ODDS_API_KEY"]
def get(path, **q):
    q["apiKey"] = KEY
    with urllib.request.urlopen("https://api.the-odds-api.com/v4/sports/americanfootball_nfl/" + path + "?" + urllib.parse.urlencode(q), timeout=40) as r:
        return json.load(r), r.headers.get("x-requests-remaining")
ev = next(e for e in get("events")[0] if e["home_team"] == "Kansas City Chiefs" and e["away_team"] == "New England Patriots")
base = ["player_rush_yds", "player_reception_yds", "player_rush_reception_yds"]
for mk in base + [m + "_alternate" for m in base]:
    try:
        d, rem = get(f"events/{ev['id']}/odds", regions="us,us2", markets=mk, oddsFormat="decimal")
    except Exception as e:
        print("OUT market failed", mk, getattr(e, "code", type(e).__name__)); continue
    print("OUT credits left", rem)
    for bk in d["bookmakers"]:
        for m in bk["markets"]:
            for o in m["outcomes"]:
                print("ODD", mk, bk["key"], o.get("description"), o["name"], o.get("point"), o["price"], sep="|")

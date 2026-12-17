import json, urllib.request
def g(u): return json.loads(urllib.request.urlopen(u, timeout=30).read())
sb = g("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261216")
print("@@LIVE")
for e in sb["events"]:
    print("GAME|%s|%s" % (e["shortName"], e["status"]["type"]["shortDetail"]))
    try:
        s = g("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=" + e["id"])
    except Exception as x:
        print("FAIL", x); continue
    for t in s.get("boxscore", {}).get("players", []):
        for st in t.get("statistics", []):
            keys = st.get("keys") or st.get("labels")
            for a in st.get("athletes", []):
                print("P|%s|%s|%s" % (a["athlete"]["displayName"], json.dumps(keys), json.dumps(a.get("stats"))))
print("@@END")

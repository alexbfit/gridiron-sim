import urllib.request, json, re
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
def get(u, ua=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA if ua else {}), timeout=60) as r:
        return r.read().decode("utf8", "replace")
def sect(t): print("\n=====", t)
sect("sleeper")
d = json.loads(get("https://api.sleeper.app/v1/players/nfl"))
inj = [p for p in d.values() if p.get("injury_status") and p.get("team")]
print(len(d), "players,", len(inj), "with injury_status")
for p in inj[:3]:
    print({k: v for k, v in p.items() if k not in ("fantasy_positions", "metadata", "competitions")})
print("practice keys:", [k for k in inj[0] if "practice" in k or "news" in k or "injury" in k])
pp = [p for p in inj if p.get("practice_participation")]
print("with practice_participation:", len(pp), [ (p["full_name"], p.get("practice_participation"), p.get("practice_description")) for p in pp[:5]])
sect("espn injuries")
d = json.loads(get("https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"))
t = d["injuries"][0]
print(json.dumps(t["injuries"][0])[:2500])
print("teams", len(d["injuries"]), "rows", sum(len(x["injuries"]) for x in d["injuries"]))
sect("espn news")
d = json.loads(get("https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit=3"))
print(json.dumps(d["articles"][0])[:1500])
sect("nfl.com")
h = get("https://www.nfl.com/injuries/league/2026/reg15")
i = h.find("<table")
print(re.sub(r"\s+", " ", h[i:i+3000]))
print("tables:", h.count("<table"), "captions:", re.findall(r"d3-o-section-sub-title[^>]*>([^<]+)", h)[:5])
print(re.sub(r"\s+", " ", h[h.find("nfl-o-injury"):h.find("nfl-o-injury")+1500]) if "nfl-o-injury" in h else "no nfl-o-injury")
sect("rotowire rss")
print(get("https://www.rotowire.com/rss/news.php?sport=NFL", True)[:3000])
sect("rotoworld player-news")
h = get("https://www.nbcsports.com/fantasy/football/player-news")
for k in ("PlayerNewsPost", "player-news", "__NEXT_DATA__", "application/ld+json", "api/"):
    j = h.find(k); print(k, j, re.sub(r"\s+", " ", h[j:j+800]) if j >= 0 else "")
sect("fantasypros news")
h = get("https://www.fantasypros.com/nfl/news/")
j = h.find("player-news-item"); print(j, re.sub(r"\s+", " ", h[j:j+2000]))
sect("cbs fantasy news")
h = get("https://www.cbssports.com/fantasy/football/news/")
j = h.find("player-news"); print(j, re.sub(r"\s+", " ", h[j:j+2000]))

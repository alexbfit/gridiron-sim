import urllib.request, sys
URLS = [
 "https://api.sleeper.app/v1/players/nfl",
 "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit=50",
 "https://site.api.espn.com/apis/fantasy/v2/games/ffl/news/players?limit=50",
 "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries",
 "https://www.nfl.com/injuries/league/2026/reg15",
 "https://www.nfl.com/injuries/",
 "https://www.rotowire.com/rss/news.php?sport=NFL",
 "https://www.rotowire.com/football/news.php",
 "https://www.cbssports.com/rss/headlines/nfl/",
 "https://www.cbssports.com/fantasy/football/news/",
 "https://profootballtalk.nbcsports.com/feed/",
 "https://www.nbcsports.com/fantasy/football/player-news",
 "https://www.nbcsports.com/nfl/jahmyr-gibbs/8469/news",
 "https://www.fantasypros.com/nfl/news/",
 "https://www.fantasypros.com/nfl/rss/news.xml",
 "https://sports.yahoo.com/nfl/rss/",
 "https://public.api.bsky.app/xrpc/app.bsky.actor.searchActors?q=beat%20writer%20lions&limit=5",
 "https://www.espn.com/espn/rss/nfl/news",
]
for u in URLS:
    for ua in (None, "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": ua} if ua else {})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read()
            print(f"OK {r.status} ua={'browser' if ua else 'default'} {len(b)}B {u}")
            print("   ", b[:600].decode("utf8", "replace").replace("\n", " ")[:600])
            break
        except Exception as e:
            print(f"FAIL ua={'browser' if ua else 'default'} {u}: {e}")

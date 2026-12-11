import urllib.request, os
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
S = {
 "rotowire_rss.xml": "https://www.rotowire.com/rss/news.php?sport=NFL",
 "rotowire_news.html": "https://www.rotowire.com/football/news.php",
 "fantasypros.html": "https://www.fantasypros.com/nfl/news/",
 "fantasypros_p2.html": "https://www.fantasypros.com/nfl/news/?page=2",
 "rotoworld.html": "https://www.nbcsports.com/fantasy/football/player-news",
 "nflcom.html": "https://www.nfl.com/injuries/",
 "pft.xml": "https://profootballtalk.nbcsports.com/feed/",
 "espn_news.json": "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit=100",
}
os.makedirs("_samples", exist_ok=True)
for f, u in S.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
            open("_samples/" + f, "wb").write(r.read())
        print("ok", f)
    except Exception as e:
        print("fail", f, e)

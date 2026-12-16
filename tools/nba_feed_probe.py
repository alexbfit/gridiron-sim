"""One-off probe (Q657): which free NBA lineup / minutes sources answer a plain GitHub Actions request. Saves status,
size and the first 4 KB of each response (robots/terms in full) to data/sports/nba/feed_probe/."""
import datetime as dt, json, pathlib, urllib.request, re
OUT = pathlib.Path("data/sports/nba/feed_probe"); OUT.mkdir(parents=True, exist_ok=True)
d = (dt.datetime.utcnow() - dt.timedelta(hours=11)).date()
ymd, iso = d.strftime("%Y%m%d"), d.isoformat()
NBA_H = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com", "Accept": "application/json"}
U = {
 "fa_own_wk13": ("https://www.fantasyalarm.com/articles/nfl/dfs-ownership-breakdown/nfl-dfs-ownership-leverage-week-13-2026-best-chalk-contrarian-plays/199645", {}),
 "fa_own_list": ("https://www.fantasyalarm.com/articles/nfl/dfs-ownership-breakdown", {}),
 "robots_fa": ("https://www.fantasyalarm.com/robots.txt", {}),
}
res = {}
def get(url, h):
    r = urllib.request.Request(url, headers={"User-Agent": "Python-urllib/3.11", **h})
    with urllib.request.urlopen(r, timeout=30) as f:
        return f.status, f.read()
for k, (url, h) in U.items():
    try:
        st, b = get(url, h)
        res[k] = {"url": url, "status": st, "bytes": len(b)}
        txt = b.decode("utf-8", "replace")
        if k.startswith(("robots", "terms")):
            txt = re.sub(r"<script.*?</script>|<style.*?</style>", " ", txt, flags=re.S)
            txt = re.sub(r"<[^>]+>", " ", txt); txt = re.sub(r"\s+", " ", txt)
            (OUT / f"{k}.txt").write_text(txt[:60000])
        else:
            (OUT / f"{k}.head").write_bytes(b if k.startswith("fa_") or k in ("dff_proj", "bbm_lineups", "fantasypros_lineups") or k.startswith("lineups_") else b[:4096])
            if k in ("nba_daily_lineups", "espn_scoreboard", "nba_cdn_scoreboard"):
                (OUT / f"{k}.json").write_bytes(b)
    except Exception as e:
        res[k] = {"url": url, "error": repr(e)[:300]}
# ESPN game summary for the first game (pre-tip: does it list starters / projected lineups?)
try:
    sb = json.loads((OUT / "espn_scoreboard.json").read_text())
    eid = sb["events"][0]["id"]
    st, b = get(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={eid}", {})
    (OUT / "espn_summary.json").write_bytes(b); res["espn_summary"] = {"status": st, "bytes": len(b), "event": eid}
except Exception as e:
    res["espn_summary"] = {"error": repr(e)[:300]}
(OUT / "probe.json").write_text(json.dumps({"at": dt.datetime.utcnow().isoformat(), "day": iso, "res": res}, indent=1))
print(json.dumps(res, indent=1))

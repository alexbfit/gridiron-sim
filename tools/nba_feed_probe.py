"""One-off probe (Q657): which free NBA lineup / minutes sources answer a plain GitHub Actions request. Saves status,
size and the first 4 KB of each response (robots/terms in full) to data/sports/nba/feed_probe/."""
import datetime as dt, json, pathlib, urllib.request, re
OUT = pathlib.Path("data/sports/nba/feed_probe"); OUT.mkdir(parents=True, exist_ok=True)
d = (dt.datetime.utcnow() - dt.timedelta(hours=11)).date()
ymd, iso = d.strftime("%Y%m%d"), d.isoformat()
NBA_H = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com", "Accept": "application/json"}
U = {
 "lineups_hist_20251216": ("https://stats.nba.com/js/data/leaders/00_daily_lineups_20251216.json", NBA_H),
 "lineups_hist_20250301": ("https://stats.nba.com/js/data/leaders/00_daily_lineups_20250301.json", NBA_H),
 "lineups_hist_20261201": ("https://stats.nba.com/js/data/leaders/00_daily_lineups_20261201.json", NBA_H),
 "lineups_today": ("https://stats.nba.com/js/data/leaders/00_daily_lineups_"+(dt.datetime.utcnow()-dt.timedelta(hours=5)).strftime("%Y%m%d")+".json", NBA_H),
 "terms_dff2": ("https://www.dailyfantasyfuel.com/terms-of-use", {}),
 "terms_dff3": ("https://www.dailyfantasyfuel.com/legal", {}),
 "terms_bbm2": ("https://basketballmonster.com/terms.aspx", {}),
 "terms_bbm3": ("https://basketballmonster.com/termsofuse.aspx", {}),
 "terms_fp2": ("https://www.fantasypros.com/about/terms-of-service/", {}),
 "terms_fp3": ("https://www.fantasypros.com/terms/", {}),
 "nba_daily_lineups": (f"https://stats.nba.com/js/data/leaders/00_daily_lineups_{ymd}.json", NBA_H),
 "nba_cdn_scoreboard": ("https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json", NBA_H),
 "nba_cdn_schedule": ("https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json", NBA_H),
 "nba_injury_index": ("https://official.nba.com/nba-injury-report-2026-27-season/", {}),
 "nba_injury_pdf": (f"https://ak-static.cms.nba.com/referee/injury/Injury-Report_{iso}_05PM.pdf", {}),
 "espn_scoreboard": (f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={ymd}", {}),
 "robots_stats_nba": ("https://stats.nba.com/robots.txt", {}),
 "robots_cdn_nba": ("https://cdn.nba.com/robots.txt", {}),
 "robots_espn_api": ("https://site.api.espn.com/robots.txt", {}),
 "robots_rotowire": ("https://www.rotowire.com/robots.txt", {}),
 "robots_dff": ("https://www.dailyfantasyfuel.com/robots.txt", {}),
 "robots_bbm": ("https://basketballmonster.com/robots.txt", {}),
 "robots_fantasypros": ("https://www.fantasypros.com/robots.txt", {}),
 "robots_fanduel_research": ("https://www.fanduel.com/robots.txt", {}),
 "robots_linestar": ("https://www.linestarapp.com/robots.txt", {}),
 "robots_rotogrinders": ("https://rotogrinders.com/robots.txt", {}),
 "robots_fantasylabs": ("https://www.fantasylabs.com/robots.txt", {}),
 "rotowire_lineups": ("https://www.rotowire.com/basketball/nba-lineups.php", {}),
 "dff_proj": ("https://www.dailyfantasyfuel.com/nba/projections/draftkings", {}),
 "bbm_lineups": ("https://basketballmonster.com/nbalineups.aspx", {}),
 "fantasypros_lineups": ("https://www.fantasypros.com/nba/lineups/", {}),
 "terms_rotowire": ("https://www.rotowire.com/terms.php", {}),
 "terms_dff": ("https://www.dailyfantasyfuel.com/terms", {}),
 "terms_bbm": ("https://basketballmonster.com/termsofservice.aspx", {}),
 "terms_fantasypros": ("https://www.fantasypros.com/about/terms/", {}),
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
            (OUT / f"{k}.head").write_bytes(b if k in ("dff_proj", "bbm_lineups", "fantasypros_lineups") or k.startswith("lineups_") else b[:4096])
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

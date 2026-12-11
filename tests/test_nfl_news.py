import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import nfl_news as N  # noqa: E402

ROTOWORLD = """<div class="PlayerNewsPost" style="x"><span class="PlayerNewsPost-firstName">Tyler</span> <span class="PlayerNewsPost-lastName">Shough</span>
<span class="PlayerNewsPost-team-abbr">NO</span> <span class="PlayerNewsPost-position">Quarterback</span>
<button data-share-url="https://www.nbcsports.com/fantasy/football/player-news/2026-12-11/tyler-shough-out"></button>
<h3 class="PlayerNewsPost-headline"> Saints ruled out Tyler Shough (shoulder). </h3>
<div class="PlayerNewsPost-analysis"> Rattler starts. <div class="PlayerNewsPost-author">-&nbsp;<a href="x">Mark Garcia</a></div> </div>
<div class="PlayerNewsPost-type">Injury</div><div class="PlayerNewsPost-date" data-time-ago-full data-timestamp data-date="2026-12-11T19:32:43.508Z"></div>"""

ROTOWIRE = """<div class="news-update is-injured"> <div class="news-update__top"> <img class="news-update__logo" src="x" alt="DET">
<div class="news-update__playerhead"><a class="news-update__player-link" href="/football/player/jahmyr-gibbs-16808">Jahmyr Gibbs</a>
<a target="_blank" class="news-update__headline" href="/football/headlines/jahmyr-gibbs-injury-feeling-good-652623">Feeling 'good'</a></div> </div>
<div class="news-update__meta"><div><b class="news-update__pos">RB</b>Detroit Lions</div><div class="news-update__inj">Ankle</div></div>
<div class="news-update__main"> <div class="news-update__timestamp">December 11, 2026</div>
<div class="news-update__news">Gibbs (ankle) was "full speed" Friday, <a href="https://x.com/e_woodyard/status/1">Eric Woodyard of ESPN.com</a> reports.</div> </div> </div>
<div class="news-update"> <div class="news-update__top"><div class="news-update__playerhead"><a class="news-update__player-link" href="/p">Zachariah Branch</a>
<a target="_blank" class="news-update__headline" href="/football/headlines/zachariah-branch-good-652622">Good to go</a></div></div>
<div class="news-update__meta"><div><b class="news-update__pos">WR</b>Atlanta Falcons</div></div>
<div class="news-update__main"><div class="news-update__timestamp">December 11, 2026</div>
<div class="news-update__news">Branch <a href="https://www.atlantafalcons.com/news/r">doesn't have an injury designation</a> for Sunday.</div></div></div>"""

RSS = """<item><guid>nfl652623</guid><pubDate>Fri, 11 Dec 2026 11:37:00 AM PST</pubDate></item>"""

FP = """<div class="player-news-item"> <div class="clearfix"> <div class="two columns player-news-image"><a href="/nfl/players/kyler-gordon.php"><img src="i.png" alt="Kyler Gordon" style="width: 100%;"></a><p style='text-align: center; font-size:11px; margin-bottom: 0;'>CB - CHI</p></div>
<div class="ten columns"> <div class="player-news-header clearfix"><div class="ten columns"><span><a href="/nfl/news/625866/kyler-gordon-off.php" target="_blank">Kyler Gordon off injury report</a></span><br /><p>Fri, Dec 11th 2:44pm EST<br> By <a href="c">Ari</a></p></div></div><p>Gordon is off the report. (Source: <a href="https://x.com/BearsPR/status/2" target="_blank" rel="noopener">Bears Communications on Twitter</a>)</p><p><b><em>Fantasy Impact:</em></b> Full go. </p><span class="pull-left"><p>Category: <a href="/nfl/injury-news.php">Injury Updates</a></p></span></div></div></div>"""

NFLCOM = """<title>Official Latest NFL Injury Report for Players - Week 14 of the 2026 Season | NFL.com</title>
<h2 class="d3-o-section-title">SUNDAY, DECEMBER 13TH</h2>
<div class="d3-o-section-sub-title"><span>Lions</span></div><table><thead></thead><tbody>
<tr><td scope="row"><a href="/players/jahmyr-gibbs/"> Jahmyr Gibbs </a></td><td>RB</td><td>Ankle</td><td>Limited Participation in Practice</td><td></td></tr>
</tbody></table>
<div class="d3-o-section-sub-title"><span>Titans</span></div><table><tbody>
<tr><td scope="row"><a> Calvin Ridley </a></td><td>WR</td><td>Knee</td><td>Did Not Participate In Practice</td><td>Out</td></tr>
</tbody></table>"""

ESPN_INJ = json.dumps({"injuries": [{"displayName": "Detroit Lions", "injuries": [{
    "status": "Questionable", "date": "2026-12-11T18:00Z", "shortComment": "Gibbs limited.", "longComment": "Long.",
    "athlete": {"displayName": "Jahmyr Gibbs", "position": {"abbreviation": "RB"},
                "links": [{"rel": ["playercard"], "href": "https://www.espn.com/nfl/player/_/id/4429795/jahmyr-gibbs"}]}}]}]})

PLAYERS = [dict(gsis_id="00-0039139", display_name="Jahmyr Gibbs", latest_team="DET", espn_id="4429795", last_season="2026"),
           dict(gsis_id="00-0001", display_name="Calvin Ridley", latest_team="TEN", espn_id="1", last_season="2026"),
           dict(gsis_id="00-0040743", display_name="Tyler Shough", latest_team="NO", espn_id="2", last_season="2026")]


def test_parsers():
    r = N.parse_rotoworld(ROTOWORLD)[0]
    assert (r["player"], r["team"], r["reporter"], r["published_at"]) == ("Tyler Shough", "NO", "Mark Garcia", "2026-12-11T19:32:43Z")
    w = N.parse_rotowire(ROTOWIRE)
    assert [x["id"] for x in w] == ["652623", "652622"]
    assert w[0]["reporter"] == "Eric Woodyard of ESPN.com" and w[0]["source_url"].startswith("https://x.com/")
    assert w[1]["reporter"] is None and w[1]["team"] == "ATL"            # a cited page link is not a reporter
    assert N.parse_rotowire_rss(RSS) == {"652623": "2026-12-11T19:37:00Z"}
    f = N.parse_fantasypros(FP)[0]
    assert (f["id"], f["player"], f["team"], f["pos"]) == ("625866", "Kyler Gordon", "CHI", "CB")
    assert f["reporter"] == "Bears Communications on Twitter" and "Impact: Full go." in f["text"]
    e = N.parse_espn_injuries(ESPN_INJ)[0]
    assert (e["espn_id"], e["team"], e["published_at"]) == ("4429795", "DET", "2026-12-11T18:00:00Z")
    season, week, rows = N.parse_nflcom(NFLCOM)
    assert (season, week, len(rows)) == (2026, 14, 2)
    assert rows[1] == dict(game_day="Sunday, December 13th", team="TEN", player="Calvin Ridley", pos="WR", injury="Knee",
                           practice_status="Did Not Participate In Practice", game_status="Out")


def test_idmap():
    ids = N.IdMap(PLAYERS, 2026)
    assert ids.match("Jahmyr Gibbs", "DET") == "00-0039139"
    assert ids.match(None, None, "4429795") == "00-0039139"
    assert ids.find_in("Titans rule out Calvin Ridley for Sunday") == "calvin ridley"


def test_sleeper_changes():
    p = {"1": dict(position="RB", active=True, team="DET", injury_status=None, full_name="Jahmyr Gibbs", news_updated=1797000000000),
         "2": dict(position="LB", active=True, team="DET", injury_status="Out")}
    rows, st = N.sleeper_changes(p, {})
    assert rows == [] and list(st) == ["1"]                                # first run = baseline only
    p["1"]["injury_status"] = "Questionable"
    rows, st2 = N.sleeper_changes(p, st)
    assert len(rows) == 1 and "status: - -> Questionable" in rows[0]["headline"]
    assert N.sleeper_changes(p, st2)[0] == []


def test_collect_dedupes_and_saves(tmp_path):
    pages = {N.URLS["rotowire"]: ROTOWIRE, N.URLS["rotowire_rss"]: RSS, N.URLS["nflcom"]: NFLCOM,
             N.URLS["rotoworld"]: ROTOWORLD, N.URLS["espn_inj"]: ESPN_INJ}
    fetch = lambda u, browser=True: pages[u]
    ids = N.IdMap(PLAYERS, 2026)
    now = dt.datetime(2026, 12, 11, 20, 0, tzinfo=dt.timezone.utc)
    rep = N.collect(tmp_path, ["rotowire", "rotoworld", "espn_inj", "nflcom"], now=now, fetcher=fetch, ids=ids)
    assert rep["rotowire"] == "2 items, 2 new" and "2 team tables changed" in rep["nflcom"]
    rows = N.load_news(tmp_path)
    assert len(rows) == 4 and all(r["seen_at"] == "2026-12-11T20:00:00Z" for r in rows)
    gibbs = [r for r in rows if r["source"] == "rotowire" and r["player"] == "Jahmyr Gibbs"][0]
    assert gibbs["gsis_id"] == "00-0039139" and gibbs["published_at"] == "2026-12-11T19:37:00Z"
    later = now + dt.timedelta(minutes=15)
    rep = N.collect(tmp_path, ["rotowire", "rotoworld", "espn_inj", "nflcom"], now=later, fetcher=fetch, ids=ids)
    assert rep["rotowire"] == "2 items, 0 new" and "0 team tables changed" in rep["nflcom"]
    assert len(N.load_news(tmp_path)) == 4
    assert N.load_news(tmp_path, until="2026-12-11T19:59:59Z") == []      # leak-free cut on seen_at
    pages[N.URLS["nflcom"]] = NFLCOM.replace("Limited Participation", "Full Participation")
    rep = N.collect(tmp_path, ["nflcom"], now=later, fetcher=fetch, ids=ids)
    assert "1 team tables changed" in rep["nflcom"]
    lines = (tmp_path / "2026" / "practice" / "wk14.csv").read_text().strip().splitlines()
    assert len(lines) == 1 + 2 + 1 and "Full Participation" in lines[-1]

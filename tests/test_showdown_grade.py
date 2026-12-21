"""jobs/showdown_grade.py on a made-up ESPN summary, contest and leaderboard (no network)."""
import json

import showdown_grade as sg

SUMMARY = {
    "header": {"competitions": [{"competitors": [{"team": {"abbreviation": "SEA"}, "score": "27"},
                                                 {"team": {"abbreviation": "DAL"}, "score": "20"}]}]},
    "boxscore": {"players": [
        {"team": {"abbreviation": "SEA", "name": "Seahawks"}, "statistics": [
            {"name": "passing", "keys": ["completions/passingAttempts", "passingYards", "passingTouchdowns", "interceptions"],
             "athletes": [{"athlete": {"displayName": "Sam Darnold"}, "stats": ["22/30", "310", "2", "1"]}]},
            {"name": "receiving", "keys": ["receptions", "receivingYards", "receivingTouchdowns"],
             "athletes": [{"athlete": {"displayName": "Jaxon Smith-Njigba"}, "stats": ["9", "120", "1"]}]},
            {"name": "kicking", "keys": ["fieldGoalsMade/fieldGoalAttempts", "extraPointsMade/extraPointAttempts"],
             "athletes": [{"athlete": {"displayName": "Jason Myers"}, "stats": ["2/2", "3/3"]}]},
            {"name": "defensive", "keys": ["sacks"], "athletes": [{"athlete": {"displayName": "Def Guy"}, "stats": ["3"]}]}]},
        {"team": {"abbreviation": "DAL", "name": "Cowboys"}, "statistics": [
            {"name": "rushing", "keys": ["rushingAttempts", "rushingYards", "rushingTouchdowns"],
             "athletes": [{"athlete": {"displayName": "Javonte Williams"}, "stats": ["18", "80", "1"]}]},
            {"name": "fumbles", "keys": ["fumbles", "fumblesLost"],
             "athletes": [{"athlete": {"displayName": "Javonte Williams"}, "stats": ["1", "1"]}]}]}]},
    "scoringPlays": [{"text": "Jason Myers 52 Yd Field Goal"}, {"text": "Jason Myers 33 Yd Field Goal"}],
}


def test_points():
    p = sg.dk_points_from_summary(SUMMARY)
    assert abs(p["sam darnold"] - (12.4 + 8 - 1 + 3)) < 1e-6
    assert abs(p["jaxon smith njigba"] - (9 + 12 + 6 + 3)) < 1e-6
    assert abs(p["jason myers"] - (3 + 5 + 3)) < 1e-6
    assert abs(p["javonte williams"] - (8 + 6 - 1)) < 1e-6
    assert p["seahawks"] == 1 + 3 + 2          # allowed 20 (14-20 = 1), 3 sacks, 1 fumble recovered
    assert p["cowboys"] == 0                   # allowed 27 -> 0


def test_a_pick_six_counts_once():
    summ = json.loads(json.dumps(SUMMARY))
    summ["boxscore"]["players"][0]["statistics"][3:] = [
        {"name": "defensive", "keys": ["sacks", "defensiveTouchdowns"],
         "athletes": [{"athlete": {"displayName": "Def Guy"}, "stats": ["3", "1"]}, {"athlete": {"displayName": "Edge Guy"}, "stats": ["0", "1"]}]},
        {"name": "interceptions", "keys": ["interceptions", "interceptionYards", "interceptionTouchdowns"],
         "athletes": [{"athlete": {"displayName": "Def Guy"}, "stats": ["1", "40", "1"]}]}]
    # allowed 20 = 1, 3 sacks, 1 INT, 1 fumble recovered, the pick-six and Edge Guy's fumble return
    assert sg.dk_points_from_summary(summ)["seahawks"] == 1 + 3 + 2 + 2 + 12


def test_grade(tmp_path, monkeypatch):
    build = {"date": "2026-12-07", "line": {"home": "SEA", "spread": 6, "total": 51},
             "lineups": [{"rank": 1, "cpt": "Jaxon Smith-Njigba", "flex": ["Sam Darnold", "Jason Myers", "Javonte Williams", "Seahawks", "Nobody"]},
                         {"rank": 2, "cpt": "Javonte Williams", "flex": ["Sam Darnold", "Jason Myers", "Cowboys", "Seahawks", "Nobody"]}]}
    f = tmp_path / "build.json"; f.write_text(json.dumps(build))

    def fake(url, timeout=60):
        if "scoreboard" in url:
            return {"events": [{"id": "1", "name": "DAL at SEA", "competitions": [{"competitors": [{"team": {"abbreviation": "SEA"}}, {"team": {"abbreviation": "DAL"}}], "status": {"type": {"completed": True, "description": "Final"}}}]}]}
        if "summary" in url:
            return SUMMARY
        if "contests/v1" in url:
            return {"contestDetail": {"name": "T", "entries": 5, "entryFee": 20,
                                      "payoutSummary": [{"minPosition": 1, "maxPosition": 1, "payoutDescriptions": [{"value": 50}]},
                                                        {"minPosition": 2, "maxPosition": 2, "payoutDescriptions": [{"value": 30}]}]}}
        return {"leaderBoard": [{"fantasyPoints": x} for x in (200, 150, 100, 80, 60)]}
    monkeypatch.setattr(sg, "get_json", fake)
    res = sg.main(["--build", str(f), "--contest", "1", "--played", "Sam Darnold|Jaxon Smith-Njigba|Jason Myers|Seahawks|Cowboys|Nobody"])
    assert res[0]["points"] == 97.4 and res[0]["place"] == 4 and res[0]["prize"] == 0   # 45 + 22.4 + 11 + 13 + 6
    assert (tmp_path / "grade.md").exists()


def test_grade_without_dk(tmp_path, monkeypatch):
    """DraftKings refusing both APIs still gives every lineup's points."""
    import urllib.error
    build = {"date": "2026-12-07", "line": {"home": "SEA"},
             "lineups": [{"rank": 1, "cpt": "Sam Darnold", "flex": ["Jaxon Smith-Njigba", "Jason Myers", "Javonte Williams", "Seahawks", "Cowboys"]}]}
    f = tmp_path / "build.json"; f.write_text(json.dumps(build))

    def fake(url, timeout=60):
        if "draftkings" in url:
            raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        if "scoreboard" in url:
            return {"events": [{"id": "1", "name": "DAL at SEA", "competitions": [{"competitors": [{"team": {"abbreviation": "SEA"}}, {"team": {"abbreviation": "DAL"}}], "status": {"type": {"completed": True}}}]}]}
        return SUMMARY
    monkeypatch.setattr(sg, "get_json", fake)
    res = sg.main(["--build", str(f), "--contest", "1"])
    assert res[0]["points"] == round(1.5 * 22.4 + 30 + 11 + 13 + 6 + 0, 2) and res[0]["place"] is None


def test_draftkings_calls_use_the_403_retry(monkeypatch):
    """The grader sent only the browser User-Agent, which DraftKings has refused from Actions since 12/15."""
    import fetch_dk_salaries
    seen = []
    monkeypatch.setattr(fetch_dk_salaries, "fetch", lambda url, timeout=60: seen.append(url) or b'{"contestDetail": {"name": "x"}}')
    assert sg.get_json(sg.DK_CONTEST.format(cid=1))["contestDetail"]["name"] == "x" and len(seen) == 1

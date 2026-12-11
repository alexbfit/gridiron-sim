"""jobs/sports/nba_showdown.py on a made-up NBA Showdown file with offline props (no network)."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
from sports import nba_showdown as NS  # noqa: E402

# name, pos, team, salary, points line, rebounds line, assists line
PL = [("Star A", "PG", "AAA", 11800, 29.5, 6.5, 8.5), ("Wing A", "SF", "AAA", 8400, 19.5, 5.5, 3.5),
      ("Big A", "C", "AAA", 7600, 14.5, 10.5, 2.5), ("Guard A", "SG", "AAA", 5200, 12.5, 3.5, 2.5),
      ("Fwd A", "PF", "AAA", 3800, 8.5, 4.5, 1.5), ("Bench A", "SG", "AAA", 2000, 5.5, 1.5, 1.5),
      ("Star B", "SF", "BBB", 11200, 27.5, 7.5, 5.5), ("Guard B", "PG", "BBB", 9000, 21.5, 4.5, 7.5),
      ("Big B", "C", "BBB", 6800, 13.5, 9.5, 1.5), ("Wing B", "SG", "BBB", 4600, 11.5, 3.5, 2.5),
      ("Fwd B", "PF", "BBB", 3200, 7.5, 5.5, 1.5), ("Bench B", "PG", "BBB", 1600, 4.5, 1.5, 2.5),
      ("Out B", "C", "BBB", 3000, None, None, None)]


def _files(tmp_path):
    sal = tmp_path / "sd.csv"
    outcomes, i = [], 1000
    with open(sal, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Position", "Name + ID", "Name", "ID", "Roster Position", "Salary", "Game Info", "TeamAbbrev", "AvgPointsPerGame", "Status"])
        for n, p, t, s, pts, reb, ast in PL:
            for rp, m in (("CPT", 1.5), ("UTIL", 1)):
                i += 1
                w.writerow([p, f"{n} ({i})", n, i, rp, int(s * m), "AAA@BBB 12/12/2026 07:30PM ET", t, "20.0",
                            {"Bench A": "O", "Big B": "Q"}.get(n, "")])
            if pts:
                for mk, v in (("player_points", pts), ("player_rebounds", reb), ("player_assists", ast)):
                    outcomes += [(n, mk, "Over", -110, v, "dk"), (n, mk, "Under", -110, v, "dk")]
    (tmp_path / "props.json").write_text(json.dumps({"outcomes": outcomes}))
    return str(sal), str(tmp_path / "props.json")


def test_build_is_legal(tmp_path):
    sal, props = _files(tmp_path)
    out = tmp_path / "o"
    done = NS.main(["--sal-file", sal, "--props-json", props, "--date", "2026-12-12", "--n", "6", "--sims", "2000",
                    "--field", "300", "--out-dir", str(out)])
    assert done and done[0]["lineups"] == 6 and done[0]["game"] == "AAA@BBB"
    rows = list(csv.DictReader(open(sal)))
    sal_of = {(r["Roster Position"], r["ID"]): int(r["Salary"]) for r in rows}
    team_of = {r["ID"]: r["TeamAbbrev"] for r in rows}
    up = list(csv.reader(open(out / "dk_upload.csv")))
    assert up[0] == ["CPT", "UTIL", "UTIL", "UTIL", "UTIL", "UTIL"] and len(up) == 7
    b = json.load(open(out / "build.json"))
    seen = set()
    for lu in b["lineups"]:
        ids = lu["ids"]
        assert sal_of[("CPT", ids[0])] + sum(sal_of[("UTIL", x)] for x in ids[1:]) == lu["salary"] <= 50000
        assert len(set([lu["cpt"]] + lu["util"])) == 6
        assert "Out B" not in [lu["cpt"]] + lu["util"] and "Bench A" not in [lu["cpt"]] + lu["util"]     # no props / DK Out
        assert len({team_of[x] for x in ids}) == 2
        key = (lu["cpt"], frozenset(lu["util"]))
        assert key not in seen; seen.add(key)
    # default rank = mean: lineups come in non-increasing projected mean
    means = [lu["mean"] for lu in b["lineups"]]
    assert means == sorted(means, reverse=True)
    md = (out / "lineups.md").read_text()
    assert md.startswith("# NBA Showdown AAA @ BBB") and "Injury tags at build time:** Big B (Q)" in md


def test_near_rank_and_exclude(tmp_path):
    sal, props = _files(tmp_path)
    done = NS.main(["--sal-file", sal, "--props-json", props, "--date", "2026-12-12", "--n", "4", "--sims", "1500",
                    "--field", "200", "--rank", "near", "--exclude", "Star A", "--max-cpt", "1", "--out-dir", str(tmp_path / "n")])
    b = json.load(open(tmp_path / "n" / "build.json"))
    assert done[0]["lineups"] == 4
    assert all("Star A" not in [lu["cpt"]] + lu["util"] for lu in b["lineups"])
    assert len({lu["cpt"] for lu in b["lineups"]}) == 4          # max one lineup per captain


def test_find_groups_picks_single_game_showdowns():
    import datetime as dt
    data = {"GameTypes": [{"GameTypeId": 70, "Name": "Classic"}, {"GameTypeId": 81, "Name": "Showdown Captain Mode"}],
            "DraftGroups": [
                {"DraftGroupId": 1, "ContestTypeId": 70, "StartDateEst": "2026-12-12T19:00:00.0000000", "GameCount": 8},
                {"DraftGroupId": 2, "ContestTypeId": 81, "StartDateEst": "2026-12-12T19:30:00.0000000", "GameCount": 1},
                {"DraftGroupId": 3, "ContestTypeId": 81, "StartDateEst": "2026-12-12T22:00:00.0000000", "GameCount": 1},
                {"DraftGroupId": 4, "ContestTypeId": 81, "StartDateEst": "2026-12-13T19:00:00.0000000", "GameCount": 1}]}
    assert NS.showdown_type_id(data) == 81
    assert [g["id"] for g in NS.find_groups(dt.date(2026, 12, 12), data)] == [2, 3]


def test_dk_games_uses_odds_api_abbreviations():
    """DK writes SAS/GSW/NOP/NYK/PHX; The Odds API names map to SA/GS/NO/NY/PHO. Without the alias those games got no book props."""
    from sports.props_nba import dk_games
    g = dk_games([{"Game Info": "SAS@BOS 12/11/2026 08:00PM ET"}, {"Game Info": "GSW@NYK 12/11/2026 07:30PM ET"}])
    assert frozenset(("SA", "BOS")) in g and frozenset(("GS", "NY")) in g

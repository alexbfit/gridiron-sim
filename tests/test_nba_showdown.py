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
    # trained copies (info only): a column in lineups.md and a number per lineup in build.json
    assert "Copies (trained)" in md
    assert all(lu["copies_trained"] is not None and lu["copies_trained"] >= 0 for lu in b["lineups"])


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


def test_recheck_rebuilds_when_a_player_goes_out(tmp_path):
    import datetime as dt
    sal, props = _files(tmp_path)
    base = tmp_path / "showdown"
    NS.main(["--sal-file", sal, "--props-json", props, "--date", "2026-12-12", "--n", "5", "--sims", "1500",
             "--field", "200", "--out-dir", str(base / "AAA-BBB")])
    first = json.load(open(base / "AAA-BBB" / "build.json"))
    assert any("Star A" in [lu["cpt"]] + lu["util"] for lu in first["lineups"])
    rows = list(csv.DictReader(open(sal)))
    a = NS.parser().parse_args(["--props-json", props])
    before_lock = dt.datetime(2026, 12, 12, 18, 0, tzinfo=NS.ET)
    # no status change -> nothing happens
    assert NS.recheck("2026-12-12", a, lambda *x: None, fetch_rows={7: rows}, now=before_lock, base=base) == []
    out_rows = [dict(r, Status="O") if r["Name"] == "Star A" else r for r in rows]
    # after lock: nothing (lineups can't change)
    after = dt.datetime(2026, 12, 12, 19, 45, tzinfo=NS.ET)
    assert NS.recheck("2026-12-12", a, lambda *x: None, fetch_rows={7: out_rows}, now=after, base=base) == []
    assert not (base / "AAA-BBB" / "news.md").exists()
    # before lock: rebuilt without him, same settings (n 5)
    assert NS.recheck("2026-12-12", a, lambda *x: None, fetch_rows={7: out_rows}, now=before_lock, base=base) == ["AAA@BBB"]
    b = json.load(open(base / "AAA-BBB" / "build.json"))
    assert len(b["lineups"]) == 5 and all("Star A" not in [lu["cpt"]] + lu["util"] for lu in b["lineups"])
    assert "REBUILT" in (base / "AAA-BBB" / "news.md").read_text()


def test_out_player_minutes_go_to_teammates_on_fallback(tmp_path):
    """A fallback-projected teammate gets the Out player's minutes; props-projected ones keep the market number."""
    proj = tmp_path / "p.csv"
    with open(proj, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["name", "proj", "p25", "p50", "p75", "p85", "p95", "p99", "source", "minutes"])
        w.writerow(["Star", 0, "", "", "", "", "", "", "props_nba", 34]); w.writerow(["Mate", 20, 12, 19, 26, 30, 36, 44, "props_nba", 30])
        w.writerow(["Bench", 10, "", "", "", "", "", "", "fallback", 14]); w.writerow(["Opp", 30, "", "", "", "", "", "", "props_nba", 34])
        w.writerow(["Deep", 2, "", "", "", "", "", "", "fallback", 3])
    rows = []
    for i, (n, t, st) in enumerate([("Star", "AAA", "O"), ("Mate", "AAA", ""), ("Bench", "AAA", ""), ("Opp", "BBB", ""), ("Deep", "AAA", "")]):
        for rp in ("CPT", "UTIL"):
            rows.append({"Name": n, "ID": f"{i}{rp}", "Roster Position": rp, "Salary": "5000", "TeamAbbrev": t, "Position": "SF", "Status": st})
    P = NS.players_from(rows, proj, {}, set(), log=lambda *x: None)
    assert "Star" not in P and 10 < P["Bench"]["proj"] <= 13.5 and P["Opp"]["proj"] == 30
    assert P["Deep"]["proj"] == 2          # a 3-minute player gets no bump (it doubled a $1,000 player on 12/11)
    assert P["Mate"]["proj"] == 20          # Star had no live prop (proj 0 = books pulled it): market already re-priced


def test_nba_field_model_probabilities():
    import itertools
    import numpy as np
    import field_model
    pl = [dict(pos=p, team=t, sal=s, proj=pts * 1.6, mins=10 + pts, p99=pts * 2.8) for n, p, t, s, pts, _, _ in PL if pts]
    L = np.array([(c,) + f for c in range(len(pl)) for f in itertools.combinations([i for i in range(len(pl)) if i != c], 5)])
    sals = np.array([pl[r[0]]["sal"] * 1.5 + sum(pl[i]["sal"] for i in r[1:]) for r in L])
    keep = sals <= 50000; L, sals = L[keep], sals[keep]
    means = np.array([1.5 * pl[r[0]]["proj"] + sum(pl[i]["proj"] for i in r[1:]) for r in L])
    pf = field_model.nba_lineup_pf(pl, L, means, sals, field=5000, max_entries=150)
    assert pf.shape == (len(L),) and abs(pf.sum() - 1) < 1e-9 and (pf > 0).all()
    oc, of = field_model.nba_player_own(pl, 5000, 150)
    assert abs(oc.sum() - 1) < 1e-9 and abs(of.sum() - 5) < 1e-9
    assert oc.argmax() == 0 or oc.argmax() == 6        # a star is the most-owned captain

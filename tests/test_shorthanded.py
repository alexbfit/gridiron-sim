"""Short-handed receiver rules: who counts as a missing starter, who gets points, and no effect when the data is missing."""
import csv

import ext_projections as xp
import shorthanded as sh


def snaps(pid, team, pct, weeks, n=50):
    return [{"player_id": pid, "team": team, "week": w, "offense_snaps": n, "offense_pct": pct} for w in weeks]


def out(pid, team, pos="WR", status="Out", practice="Did Not Participate In Practice"):
    return {"player_id": pid, "team": team, "position": pos, "report_status": status, "practice_status": practice}


def test_first_missed_game_and_later_weeks():
    s = snaps("a", "KC", .9, range(1, 8)) + snaps("b", "SF", .9, range(1, 6)) + snaps("c", "SF", .3, range(1, 8))
    first, any_ = sh.missing_starters(s, [out("a", "KC"), out("b", "SF"), out("c", "SF")], 8)
    assert first == {"KC"} and any_ == {"KC", "SF"}


def test_bye_before_the_game_still_counts_as_first():
    first, _ = sh.missing_starters(snaps("a", "KC", .9, range(1, 7)), [out("a", "KC")], 8)
    assert first == {"KC"}


def test_who_is_not_a_missing_starter():
    s = snaps("a", "KC", .59, range(1, 8)) + snaps("b", "SF", .9, [7]) + snaps("c", "LA", .9, range(1, 8)) + snaps("d", "GB", .9, range(1, 8))
    s += snaps("e", "NE", .9, range(1, 8))
    reports = [out("a", "KC"), out("b", "SF"), out("c", "LA", status="Questionable"), out("d", "GB", practice=None), out("e", "NE", pos="RB")]
    assert sh.missing_starters(s, reports, 8) == (set(), set())


def test_later_weeks_and_zero_snap_games_are_ignored():
    s = snaps("a", "KC", .9, range(1, 7)) + snaps("a", "KC", 0, [7], n=0) + snaps("x", "KC", .5, [7]) + snaps("a", "KC", .9, [8, 9])
    first, any_ = sh.missing_starters(s, [out("a", "KC")], 8)
    assert first == set() and any_ == {"KC"}


def test_tight_end_counts_for_the_opposing_qb_only():
    assert sh.missing_starters(snaps("a", "KC", .8, range(1, 8)), [out("a", "KC", pos="TE")], 8) == (set(), {"KC"})


def test_points_limits():
    p = lambda pos, team, opp, sal, proj: sh.points(pos, team, opp, sal, proj, {"KC"}, {"KC"})
    assert p("WR", "KC", "SF", 4500, 3.0) == sh.FILL_ADD
    assert p("WR", "KC", "SF", 4600, 9) == p("WR", "KC", "SF", 4000, 2.9) == p("WR", "SF", "KC", 4000, 9) == p("TE", "KC", "SF", 3000, 6) == 0
    assert p("WR", "KC", "SF", None, 9) == 0
    assert p("QB", "SF", "KC", 6000, 12.0) == sh.QB_ADD
    assert p("QB", "SF", "KC", 6000, 11.9) == p("QB", "KC", "SF", 6000, 20) == p("QB", "KC", None, 6000, 20) == 0


def test_high_total_raises_the_qb_more_and_his_top_wr():
    p = lambda pos, implied, proj=15.0, **k: sh.points(pos, "SF", "KC", 7000, proj, set(), {"KC"}, implied, **k)
    assert p("QB", 25.0) == sh.QB_ADD_HIGH and p("QB", 24.9) == p("QB", None) == sh.QB_ADD
    assert p("WR", 25.0, top_wr=True) == sh.TOP_WR_ADD
    assert p("WR", 25.0) == p("WR", 24.9, top_wr=True) == p("WR", None, top_wr=True) == p("WR", 25.0, 4.9, top_wr=True) == 0
    assert sh.points("QB", "SF", "LA", 7000, 20, set(), {"KC"}, 28.0) == 0


def test_write_props_adds_points_and_lists_them(tmp_path):
    board = {i: {"player_name": n, "team": t, "position": p, "salary": s} for i, n, t, p, s in
             (("1", "Fill", "LAR", "WR", 3500), ("2", "Star", "LAR", "WR", 7000), ("3", "Opp QB", "ARI", "QB", 6000), ("4", "Own QB", "LAR", "QB", 6000))}
    props = [{"site_player_id": i, "mean": m} for i, m in (("1", 6), ("2", 15), ("3", 18), ("4", 18))]
    f, raised = tmp_path / "p.csv", []
    opp = xp.opponents([{"home_team": "LA", "away_team": "ARI"}])
    xp.write_props(board, props, {}, f, None, opp, ({"LA"}, {"LA"}), raised)
    assert {r["Name"]: float(r["Proj"]) for r in csv.DictReader(open(f))} == {"Fill": 6.6, "Star": 15, "Opp QB": 18.4, "Own QB": 18}
    assert raised == ["Fill +0.6", "Opp QB +0.4"]


def test_write_props_high_total(tmp_path):
    board = {i: {"player_name": n, "team": t, "position": p, "salary": s} for i, n, t, p, s in
             (("1", "WR1", "ARI", "WR", 7000), ("2", "WR2", "ARI", "WR", 5000), ("3", "QB", "ARI", "QB", 6000), ("4", "Their WR1", "LAR", "WR", 7000))}
    props = [{"site_player_id": i, "mean": m} for i, m in (("2", 11), ("1", 15), ("3", 18), ("4", 16))]
    f, raised = tmp_path / "p.csv", []
    opp = xp.opponents([{"home_team": "LA", "away_team": "ARI"}])
    xp.write_props(board, props, {"ARI": 25.5, "LA": 26}, f, None, opp, (set(), {"LA"}), raised)
    assert {r["Name"]: float(r["Proj"]) for r in csv.DictReader(open(f))} == {"WR1": 16, "WR2": 11, "QB": 20, "Their WR1": 16}
    assert raised == ["WR1 +1", "QB +2"]


def test_database_error_changes_nothing():
    class Down:
        def get(self, *a, **k):
            raise OSError("down")
    assert xp.missing_starters(Down(), 2026, 16) == (set(), set())


def test_fetch_reads_every_page():
    rows = snaps("a", "KC", .9, range(1, 8)) + snaps("z", "KC", .1, range(1, 8)) * 200

    class Fake:
        def get(self, table, params):
            if table == "injury_reports":
                return [out("a", "KC")]
            i = int(params["offset"])
            return rows[i:i + int(params["limit"])]
    assert sh.fetch(Fake(), 2026, 8) == ({"KC"}, {"KC"})

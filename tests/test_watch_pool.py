"""Watch pool (jobs/watch_pool.py): 1,000 extra lineups a week in a mix of shapes, kept only to see what ends up in it.

What must hold: the pool never touches the Sunday build or the board it was built from; every lineup is a valid
DraftKings lineup labelled with the shape it really has; it is only ever built before kickoff; and the grade adds up.
"""
import datetime as dt
import json
import shlex
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from conftest import run_main
from test_sunday import BASE_GPP, board, check_lineup, ext_flags

ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parent.parent
KEY = "DK-2026-03-main"


def test_sunday_flags_are_the_build_command():
    import watch_pool as wp
    flags = shlex.split(wp.SUNDAY_FLAGS)
    assert flags[:len(BASE_GPP)] == BASE_GPP and flags[len(BASE_GPP):] == ["--rank", "k3"]
    assert abs(sum(share for *_, share in wp.MIX) - 1.0) < 1e-9
    assert wp.arm_sizes(1000) == [300, 200, 100, 100, 100, 100, 100] and sum(wp.arm_sizes(42)) == 42


def test_build_pool_is_a_mix_of_valid_lineups_and_leaves_the_board_alone(db, monkeypatch, tmp_path):
    import build_lineups as bl
    import watch_pool as wp
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    base = bl.parse_args(shlex.split(wp.SUNDAY_FLAGS) + ["--slate-key", KEY] + ss)
    slate, rows, ext, own_model, matrix = bl.load_board(bl.get_client(), KEY)
    means = {r["site_player_id"]: r["mean"] for r in rows}
    one = next(iter(matrix))
    draws = np.array(matrix[one], copy=True)

    lineups, players, arms = wp.build_pool(base, slate, rows, ext, own_model, matrix, n=42)

    assert len(lineups) == 42 and sum(a["got"] for a in arms) >= 42
    assert len({tuple(sorted(L["ids"])) for L in lineups}) == 42                      # no lineup twice
    b = {str(k): v for k, v in board(db).items()}
    for L in lineups:
        check_lineup(L["ids"], b, stack=0, bringback=False, max_te=1)
        assert (L["stack"], L["back"]) == wp.shape_of(L["ids"], b)                   # labelled by what it really is
        assert all(i in players for i in L["ids"]) and L["k3"] is not None
    by_arm = {}
    for L in lineups:
        by_arm.setdefault(L["arm"], []).append(L)
    assert all(L["stack"] >= 2 and L["back"] >= 1 for L in by_arm["qb2_bb1"])
    assert all(L["stack"] >= 1 and L["back"] >= 1 for L in by_arm["qb1_bb1"])
    assert all(L["stack"] >= 2 and L["back"] >= 2 for L in by_arm["qb2_bb2"])
    assert all(L["stack"] >= 3 and L["back"] >= 1 for L in by_arm["qb3_bb1"])
    assert len({(min(L["stack"], 3), min(L["back"], 2)) for L in lineups}) >= 4        # really a mix
    # ranked 1..n by the Sunday key
    assert sorted(L["rank"] for L in lineups) == list(range(1, 43))
    ranked = sorted(lineups, key=lambda L: L["rank"])
    assert [L["k3"] for L in ranked] == sorted((L["k3"] for L in lineups), reverse=True)
    # the builder blends projections into the rows and draws it is given: the pool must hand it copies,
    # or the second arm would blend twice and the caller's board would be changed
    assert {r["site_player_id"]: r["mean"] for r in rows} == means
    assert np.array_equal(np.asarray(matrix[one]), draws)


def test_is_due_only_in_the_run_up_to_kickoff():
    import watch_pool as wp
    ko = dt.datetime(2026, 12, 6, 13, 0, tzinfo=ET)
    at = lambda h, m: dt.datetime(2026, 12, 6, h, m, tzinfo=ET).astimezone(dt.timezone.utc)
    assert not wp.is_due(at(9, 30), ko)[0]                       # the 7:00 / 10:00 refreshes: too early
    assert wp.is_due(at(11, 36), ko)[0] and wp.is_due(at(12, 5), ko)[0]
    assert wp.is_due(at(12, 5), ko, existing_built_at=at(11, 40))[0]      # the later refresh replaces the earlier pool
    assert not wp.is_due(at(12, 5), ko, existing_built_at=at(12, 0))[0]   # not twice in a few minutes
    assert not wp.is_due(at(13, 0), ko)[0] and not wp.is_due(at(15, 20), ko)[0]   # never after kickoff
    assert not wp.is_due(at(12, 5), None)[0]


def _doc():
    players = {str(i): {"name": f"P{i}", "pos": "WR", "team": "AAA", "opp": "BBB", "salary": 5000, "proj": 10.0, "own": 5.0} for i in range(1, 13)}
    mk = lambda ids, arm, st, bk, rank, k3: {"arm": arm, "ids": [str(i) for i in ids], "salary": 45000, "proj": 90.0, "own": 45, "p90": 120.0, "k3": k3, "stack": st, "back": bk, "rank": rank}
    lineups = [mk(range(1, 10), "qb2_bb1", 2, 1, 1, 180.0), mk(range(2, 11), "qb1_bb0", 1, 0, 2, 170.0), mk(range(4, 13), "qb3_bb1", 3, 1, 3, 160.0)]
    return {"slate_key": KEY, "built_at": "2026-09-27T16:05:00+00:00", "built_before_kickoff": True, "setup": "props", "n": 3, "players": players, "lineups": lineups, "graded": None}


def test_grade_adds_up_and_places_lineups_in_the_field():
    import watch_pool as wp
    actual = {str(i): float(i) for i in range(1, 13)}             # player i scored i points
    scores = np.sort(np.concatenate([np.linspace(20, 60, 997), [70.0, 80.0, 90.0]]))   # 1,000 entries; 3rd place = 70
    doc = wp.grade_pool(_doc(), actual, scores, fpts={"P12": 30.0}, entered=[[str(i) for i in range(1, 10)]], source="x.csv")
    pts = [L["pts"] for L in doc["lineups"]]
    assert pts == [45.0, 54.0, 72.0 + 18.0]                       # third lineup: 4..12 = 72, P12 graded 30 by DraftKings instead of 12
    g = doc["graded"]
    assert g["field"]["entries"] == 1000 and g["field"]["third"] == 70.0 and g["field"]["first"] == 90.0
    assert g["all"] == {"n": 3, "avg": 63.0, "best": 90.0, "top10": 1, "top1": 1, "top01": 1, "top3": 1}
    assert doc["lineups"][2]["field_rank"] == 1 and doc["lineups"][0]["field_rank"] > 100
    assert g["by_shape"]["QB+3, 1 bring-back"]["top3"] == 1 and g["by_shape"]["QB+1, no bring-back"]["top3"] == 0
    assert g["top"][0]["pts"] == 90.0 and g["top"][0]["rank_in_pool"] == 3 and g["top"][0]["players"][-1] == "P12"
    assert g["sunday_50"]["best"] == 45.0 and g["sunday_50"]["pool_lineups_above_best"] == 2
    assert g["points_from"] == "DraftKings standings"
    # without a standings file: points only, no field claims
    plain = wp.grade_pool(_doc(), actual)["graded"]
    assert plain["field"] is None and "top3" not in plain["all"] and plain["all"]["best"] == 72.0
    text = wp.report(doc)
    assert "3rd 70.0" in text and "pool rank    3" in text


def test_cli_builds_a_file_and_grades_it_once_results_are_in(db, monkeypatch, tmp_path):
    import watch_pool as wp
    monkeypatch.setattr(wp, "find_standings", lambda *a, **k: None)      # the repo holds week 3's real standings; keep the test on made-up results
    out = tmp_path / "pools"
    assert run_main("watch_pool", ["build", "--slate-key", KEY, "--n", "14", "--out-dir", str(out)], monkeypatch) == 0
    doc = json.load(open(out / f"{KEY}.json"))
    assert doc["n"] == 14 and doc["graded"] is None and doc["rank_key"] == "k3" and doc["setup"] in ("sabersim", "props")
    assert set(doc["players"]) == {i for L in doc["lineups"] for i in L["ids"]}
    # the fixture's "now" is long after kickoff: --if-due must refuse and leave the file as it is
    before = (out / f"{KEY}.json").read_bytes()
    assert run_main("watch_pool", ["build", "--slate-key", KEY, "--n", "14", "--if-due", "--out-dir", str(out)], monkeypatch) == 0
    assert (out / f"{KEY}.json").read_bytes() == before
    # no results yet -> nothing graded; then results arrive
    assert run_main("watch_pool", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
    assert json.load(open(out / f"{KEY}.json"))["graded"] is None
    sid = db.rows("slates")[0]["slate_id"]
    db.tables["slate_results"] = [{"slate_id": sid, "site_player_id": i, "actual": 10.0} for i in doc["players"]]
    assert run_main("watch_pool", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
    graded = json.load(open(out / f"{KEY}.json"))
    assert all(L["pts"] == 90.0 for L in graded["lineups"]) and graded["graded"]["all"]["best"] == 90.0
    assert graded["graded"]["sunday_50"]["n"] >= 1                 # the saved Sunday lineups are read for comparison only
    assert not any(w for w in db.writes if "slate_lineups" in str(w))   # and never written
    # new points only count when results.py wrote them after this grade (a slate scored again), not on every nightly run
    for stamp, want in (("2020-01-01T00:00:00+00:00", 90.0), ("2099-01-01T00:00:00+00:00", 180.0)):
        db.tables["slate_results"] = [{"slate_id": sid, "site_player_id": i, "actual": 20.0, "computed_at": stamp} for i in doc["players"]]
        assert run_main("watch_pool", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
        assert json.load(open(out / f"{KEY}.json"))["graded"]["all"]["best"] == want


def test_workflows_build_before_kickoff_and_grade_at_night():
    refresh = (ROOT / ".github" / "workflows" / "gameday-refresh.yml").read_text()
    nightly = (ROOT / ".github" / "workflows" / "nightly-ingest.yml").read_text()
    assert "watch_pool.py build --latest --if-due" in refresh and "data/pools" in refresh
    assert "watch_pool.py grade --pending" in nightly and "data/pools" in nightly
    # a slow or failed pool must never fail the refresh
    line = next(l for l in refresh.splitlines() if "watch_pool.py build" in l)
    assert "timeout" in line and "||" in line

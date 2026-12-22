"""Shadow build (jobs/shadow_build.py) and the full-draws matrix it compares against.

What must hold: the sim's stored file is unchanged and the full file is extra; the builder only reads the full file when
asked; the shadow build writes one file and no lineup rows; it only builds just before kickoff; the grade adds up."""
import datetime as dt
import gzip
import json
import shlex
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from conftest import run_main
from test_sunday import board, check_lineup, ext_flags, recorded

import pytest

ET = ZoneInfo("America/New_York")


@pytest.fixture(autouse=True)
def fewer_candidates(monkeypatch):
    """The shadow build runs the Sunday flags up to three times. The tests keep every flag but build 100 candidates, not 400."""
    import watch_pool as wp
    monkeypatch.setattr(wp, "SUNDAY_FLAGS", wp.SUNDAY_FLAGS.replace("--candidates 8", "--candidates 2"))
ROOT = Path(__file__).resolve().parent.parent
KEY = "DK-2026-03-main"


def test_matrix_blob_full_file_is_the_stored_file_plus_more_draws():
    import simulate as sim
    rng = np.random.default_rng(1)
    scores = {"p2": rng.gamma(2, 5, 500), "p1": rng.gamma(3, 4, 500)}
    stored = json.loads(gzip.decompress(sim.matrix_blob({"slate_key": KEY}, scores, 100)))
    full = json.loads(gzip.decompress(sim.matrix_blob({"slate_key": KEY}, scores, 500)))
    assert stored["n"] == 100 and full["n"] == 500 and stored["players"] == full["players"] == ["p1", "p2"]
    assert [row[:100] for row in full["scores"]] == stored["scores"]            # the first columns are the browser's file


def test_a_run_near_kickoff_is_kept_under_its_own_name():
    import simulate as sim
    utc = dt.timezone.utc
    games = [{"gameday": "2026-12-03", "gametime": "20:15", "home_score": 24},       # Thursday game, already played
             {"gameday": "2026-12-06", "gametime": "13:00", "home_score": None}, {"gameday": "2026-12-06", "gametime": "16:25", "home_score": None}]
    at = lambda d, h, m: dt.datetime(2026, 12, d, h, m, tzinfo=ET).astimezone(utc)
    assert not sim.keep_run(games, at(4, 5, 0))                                       # Friday morning: too early
    assert sim.keep_run(games, at(5, 18, 30)) and sim.keep_run(games, at(6, 7, 0)) and sim.keep_run(games, at(6, 12, 5))
    assert not sim.keep_run(games, at(6, 13, 0)) and not sim.keep_run(games, at(6, 15, 20))     # never once the slate has started
    assert not sim.keep_run([], at(6, 7, 0)) and not sim.keep_run([{"gameday": "2026-12-06", "gametime": "13:00", "home_score": 20}], at(6, 7, 0))
    a, b = sim.run_path("DK-2026-13-main", "2026-12-06T12:00:41.5+00:00"), sim.run_path("DK-2026-13-main", "2026-12-06T17:05:02Z")
    assert a == "runs/DK-2026-13-main/20261206T1200Z.json.gz" and b.endswith("20261206T1705Z.json.gz") and a != b
    assert sim.run_path("X", "2026-12-06T07:00:00-05:00") == "runs/X/20261206T1200Z.json.gz"      # always UTC
    slate, scores = {"slate_key": "X"}, {"1": np.arange(50.0)}
    plain = json.loads(gzip.decompress(sim.matrix_blob(slate, scores, 10)))
    kept = json.loads(gzip.decompress(sim.matrix_blob(slate, scores, 10, extra={"seed": 5, "means": {"1": 24.5}})))
    assert "seed" not in plain and kept["seed"] == 5 and kept["scores"] == plain["scores"] and kept["means"] == {"1": 24.5}


def test_the_sim_seed_is_recorded_and_can_be_given(monkeypatch):
    import simulate as sim
    seen = []
    monkeypatch.setattr(sim.np.random, "seed", lambda s: seen.append(s))
    class Stop(Exception): pass
    def boom(*a, **k): raise Stop()
    monkeypatch.setattr(sim, "team_params", boom)                                     # stop right after seeding
    for seed in (12345, None):
        try: sim.simulate({"season": 2026, "week": 13, "site": "DK"}, [], {"team": None, "logs": None}, 10, seed=seed)
        except Stop: pass
    assert seen[0] == 12345 and sim.LAST_SEED == seen[1] and 0 <= seen[1] < 2 ** 31   # given seed used; clock seed recorded


def _full_matrix(db, tmp_path, times=3):
    """A 'full' file for the fixture slate: the stored draws repeated with noise, so it has more columns."""
    slate = db.rows("slates")[0]
    raw = open(slate["sim_meta"]["url"].replace("file://", ""), "rb").read()
    d = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    rng = np.random.default_rng(3)
    d["scores"] = [list(np.round(np.concatenate([np.array(s)] + [np.maximum(0, np.array(s) + rng.normal(0, 0.5, len(s))) for _ in range(times - 1)]), 1)) for s in d["scores"]]
    d["n"] = len(d["scores"][0])
    p = tmp_path / "full.json.gz"
    p.write_bytes(gzip.compress(json.dumps(d).encode()))
    slate["sim_meta"]["url_full"] = p.resolve().as_uri(); slate["sim_meta"]["stored_full"] = d["n"]
    return d["n"]


def test_builder_reads_the_full_file_only_when_asked(db, tmp_path):
    import build_lineups as bl
    _s, _r, _e, _o, stored = bl.load_board(bl.get_client(), KEY)
    n0 = len(next(iter(stored.values())))
    _s, _r, _e, _o, same = bl.load_board(bl.get_client(), KEY, full=True)       # no full file yet: falls back to the stored one
    assert len(next(iter(same.values()))) == n0
    n_full = _full_matrix(db, tmp_path)
    _s, _r, _e, _o, again = bl.load_board(bl.get_client(), KEY)
    _s, _r, _e, _o, full = bl.load_board(bl.get_client(), KEY, full=True)
    assert len(next(iter(again.values()))) == n0 and len(next(iter(full.values()))) == n_full == 3 * n0
    assert bl.parse_args(["--matrix", "full"]).matrix == "full" and bl.parse_args([]).matrix == "full" and bl.parse_args(["--matrix", "stored"]).matrix == "stored"


def test_is_due_only_at_the_last_refresh_before_kickoff():
    import shadow_build as sb
    ko = dt.datetime(2026, 12, 6, 13, 0, tzinfo=ET)
    at = lambda h, m: dt.datetime(2026, 12, 6, h, m, tzinfo=ET).astimezone(dt.timezone.utc)
    assert not sb.is_due(at(9, 30), ko)[0] and not sb.is_due(at(11, 36), ko)[0]      # the 11:36 refresh is too early
    assert sb.is_due(at(12, 5), ko)[0] and sb.is_due(at(12, 40), ko)[0]
    assert not sb.is_due(at(12, 30), ko, existing_built_at=at(12, 20))[0]            # not twice in a few minutes
    assert not sb.is_due(at(13, 0), ko)[0] and not sb.is_due(at(15, 20), ko)[0]      # never after kickoff
    assert not sb.is_due(at(12, 5), None)[0]


def test_build_writes_three_arms_and_a_copy_of_the_played_lineups_and_no_lineup_rows(db, monkeypatch, tmp_path):
    import shadow_build as sb
    _full_matrix(db, tmp_path)
    sid = db.rows("slates")[0]["slate_id"]
    b = board(db)
    star = max((r for r in b.values() if r["position"] == "WR" and r.get("mean")), key=lambda r: r["mean"])
    cut = max((r for r in b.values() if r["position"] == "RB" and r.get("mean")), key=lambda r: r["mean"])
    db.tables["news_notes"] = [
        {"id": 1, "slate_id": sid, "run": "sun", "site_player_id": star["site_player_id"], "adjustment": "exclude", "value": None, "confidence": 0.9},
        {"id": 2, "slate_id": sid, "run": "sun", "site_player_id": cut["site_player_id"], "adjustment": "scale", "value": 0.5, "confidence": 0.8},
        {"id": 3, "slate_id": sid, "run": "sun", "site_player_id": cut["site_player_id"], "adjustment": "scale", "value": 1.5, "confidence": 0.4},   # below the bar
        {"id": 4, "slate_id": sid, "run": "sat", "site_player_id": star["site_player_id"], "adjustment": "scale", "value": 2.0, "confidence": 0.9}]  # Saturday run
    writes_before = len(db.writes)
    out = tmp_path / "shadow"
    assert run_main("shadow_build", ["build", "--slate-key", KEY, "--out-dir", str(out)], monkeypatch) == 0
    doc = json.load(open(out / f"{KEY}.json"))
    assert set(doc["arms"]) == {"noon", "noon_full", "noon_news"} and doc["graded"] is None
    bb = {str(k): v for k, v in b.items()}
    for arm, lineups in doc["arms"].items():
        assert len(lineups) == 50 and len({tuple(sorted(L["ids"])) for L in lineups}) == 50
        for L in lineups:
            check_lineup(L["ids"], bb, stack=2, bringback=True, max_te=None)
        assert [L["k3"] for L in lineups] == sorted((L["k3"] for L in lineups), reverse=True)        # ranked by the Sunday key
    used = lambda arm: {i for L in doc["arms"][arm] for i in L["ids"]}
    assert str(star["site_player_id"]) not in used("noon_news")                                    # the exclude was applied
    applied = {a["player"]: a for a in doc["notes"]["news_applied"]}
    assert applied[star["player_name"]]["what"] == "exclude" and applied[cut["player_name"]]["value"] == 0.5 and len(applied) == 2
    assert abs(applied[cut["player_name"]]["to"] - 0.5 * applied[cut["player_name"]]["from"]) < 0.02
    assert doc["notes"]["full_draws"] == 3 * doc["stored_draws"] or doc["notes"]["full_draws"] > 0
    assert [L["ids"] for L in doc["played"]] == [[str(i) for i in L["player_ids"]] for L in recorded(db)] and doc["played_first"] == doc["played"]
    assert set(doc["players"]) >= used("noon") | used("noon_full") | used("noon_news")
    assert len(db.writes) == writes_before and not any(n == "save_lineups" for n, _ in db.rpc_calls)   # nothing written to the database
    # the fixture's clock is long after kickoff: --if-due refuses and leaves the file alone
    before = (out / f"{KEY}.json").read_bytes()
    assert run_main("shadow_build", ["build", "--slate-key", KEY, "--if-due", "--out-dir", str(out)], monkeypatch) == 0
    assert (out / f"{KEY}.json").read_bytes() == before


def test_grade_adds_up_and_the_report_reads_it():
    import shadow_build as sb
    players = {str(i): {"name": f"P{i}", "pos": "WR", "team": "AAA", "salary": 5000} for i in range(1, 13)}
    mk = lambda *sets: [{"ids": [str(i) for i in ids]} for ids in sets]
    doc = {"slate_key": KEY, "players": players, "arms": {"noon": mk(range(1, 10), range(2, 11)), "noon_full": mk(range(4, 13), range(1, 10))},
           "played": mk(range(1, 10), range(3, 12)), "played_first": mk(range(1, 10), range(3, 12)), "graded": None}
    actual = {str(i): float(i) for i in range(1, 13)}                                # player i scored i
    scores = np.sort(np.concatenate([np.linspace(20, 60, 997), [70.0, 80.0, 90.0]]))  # 1,000 entries; 3rd place 70
    sb.grade(doc, actual, scores, fpts={"P12": 30.0}, source="x.csv")
    g = doc["graded"]["sets"]
    assert g["noon"]["all50"] == {"n": 2, "avg": 49.5, "best": 54.0, "best_vs_3rd": -16.0, "top1": 0, "top10": 0, "beat_field": g["noon"]["all50"]["beat_field"]}
    assert g["noon_full"]["all50"]["best"] == 90.0 and g["noon_full"]["all50"]["best_vs_3rd"] == 20.0 and g["noon_full"]["all50"]["top1"] == 1   # 4..12 = 72, P12 graded 30
    assert g["played"]["top20"]["avg"] == (45.0 + 63.0) / 2 and g["played"]["every_other"]["n"] == 1
    assert doc["graded"]["field"]["third"] == 70.0 and doc["graded"]["points_from"] == "DraftKings standings"
    plain = sb.grade(json.loads(json.dumps({**doc, "graded": None})), actual)["graded"]
    assert plain["field"] is None and "top1" not in plain["sets"]["noon"]["all50"] and plain["sets"]["noon_full"]["all50"]["best"] == 72.0
    text = sb.report([doc])
    assert "noon-played" in text and KEY in text and sb.report([{"slate_key": KEY, "graded": None}]) == "no graded shadow builds yet"


def test_cli_grades_once_results_are_in(db, monkeypatch, tmp_path):
    import shadow_build as sb
    import watch_pool as wp
    monkeypatch.setattr(wp, "find_standings", lambda *a, **k: None)
    out = tmp_path / "shadow"
    assert run_main("shadow_build", ["build", "--slate-key", KEY, "--out-dir", str(out)], monkeypatch) == 0
    doc = json.load(open(out / f"{KEY}.json"))
    assert "noon_full" not in doc["arms"] and "full set of draws" in doc["notes"]["noon_full"]     # no full file on this slate: said so, not failed
    assert run_main("shadow_build", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
    assert json.load(open(out / f"{KEY}.json"))["graded"] is None                                  # no results yet
    sid = db.rows("slates")[0]["slate_id"]
    db.tables["slate_results"] = [{"slate_id": sid, "site_player_id": i, "actual": 10.0} for i in doc["players"]]
    assert run_main("shadow_build", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
    g = json.load(open(out / f"{KEY}.json"))["graded"]
    assert g["sets"]["noon"]["all50"]["avg"] == 90.0 and g["sets"]["played"]["top20"]["avg"] == 90.0
    # new points only count when results.py wrote them after this grade (a slate scored again), not on every nightly run
    for stamp, want in (("2020-01-01T00:00:00+00:00", 90.0), ("2099-01-01T00:00:00+00:00", 180.0)):
        db.tables["slate_results"] = [{"slate_id": sid, "site_player_id": i, "actual": 20.0, "computed_at": stamp} for i in doc["players"]]
        assert run_main("shadow_build", ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
        assert json.load(open(out / f"{KEY}.json"))["graded"]["sets"]["noon"]["all50"]["avg"] == want
    assert run_main("shadow_build", ["report", "--out-dir", str(out)], monkeypatch) == 0


def test_workflows_build_before_kickoff_and_grade_at_night():
    refresh = (ROOT / ".github" / "workflows" / "gameday-refresh.yml").read_text()
    nightly = (ROOT / ".github" / "workflows" / "nightly-ingest.yml").read_text()
    line = next(l for l in refresh.splitlines() if "shadow_build.py build" in l)
    assert "--latest --if-due --hold" in line and "timeout" in line and "||" in line               # sealed until kickoff; slow or failed never fails the refresh
    assert refresh.index("shadow_build.py build") < refresh.index("watch_pool.py build") and "data/shadow" in refresh   # the one with a deadline goes first
    assert refresh.index("simulate.py --latest") < refresh.index("shadow_build.py build")           # and after the board is refreshed
    assert "shadow_build.py grade --pending" in nightly and "||" in next(l for l in nightly.splitlines() if "shadow_build.py grade" in l) and "data/shadow" in nightly

import csv
import datetime as dt
import json
from pathlib import Path

from sports import nba_lock_props as lp

NBA_DK = Path(__file__).parent / "fixtures" / "nba" / "DKSalaries_NBA_2026-10-21.csv"


def _slate(tmp_path, monkeypatch, date="2026-10-21"):
    monkeypatch.setattr(lp, "BASE", tmp_path)
    folder = tmp_path / date; folder.mkdir()
    (folder / f"DKSalaries_NBA_{date}.csv").write_text(NBA_DK.read_text(encoding="utf-8-sig"), encoding="utf-8")
    (folder / "projections.csv").write_text("name,proj,source\n" + "".join(f"P{i},{10 + i},props_nba\n" for i in range(10)))
    return folder


def test_snapshot_only_inside_window_once_and_respects_credits(tmp_path, monkeypatch):
    folder = _slate(tmp_path, monkeypatch)
    tip = lp.first_tip(folder / "DKSalaries_NBA_2026-10-21.csv")
    assert tip is not None
    calls = []

    def fake_run(dk, out, date=None, log=print):
        calls.append(out)
        Path(out).write_text("name,proj,source\n" + "".join(f"P{i},{12 + i},props_nba\n" for i in range(10)))
        return {"games": 3}
    quiet = lambda *a: None
    assert lp.snapshot("2026-10-22", now=tip, log=quiet, run=fake_run, credits=lambda: 9999) == "no-slate"
    assert lp.snapshot("2026-10-21", now=tip - dt.timedelta(hours=3), log=quiet, run=fake_run, credits=lambda: 9999) == "outside-window"
    assert lp.snapshot("2026-10-21", now=tip + dt.timedelta(minutes=1), log=quiet, run=fake_run, credits=lambda: 9999) == "outside-window"
    assert lp.snapshot("2026-10-21", now=tip - dt.timedelta(minutes=30), log=quiet, run=fake_run, credits=lambda: 500) == "low-credits"
    assert not calls
    assert lp.snapshot("2026-10-21", now=tip - dt.timedelta(minutes=30), log=quiet, run=fake_run, credits=lambda: 9999) == "saved"
    info = json.load(open(folder / "lock" / "projections_info.json"))
    assert info["min_before_tip"] == 30.0 and len(calls) == 1
    assert (folder / "projections.csv").read_text().startswith("name,proj")           # the 3 PM file is untouched
    assert lp.snapshot("2026-10-21", now=tip - dt.timedelta(minutes=20), log=quiet, run=fake_run, credits=lambda: 9999) == "exists"
    assert len(calls) == 1


def test_grade_compares_both_pulls_to_actuals(tmp_path, monkeypatch):
    folder = _slate(tmp_path, monkeypatch)
    (folder / "lock").mkdir()
    act = [5, 30, 12, 13, 14, 15, 16, 17, 18, 19]                # P0 sat-ish, P1 boomed
    lock = [6, 28, 12, 13, 14, 15, 16, 17, 18, 19]               # near-lock pull caught both
    (folder / "lock" / "projections.csv").write_text("name,proj,source\n" + "".join(f"P{i},{v},props_nba\n" for i, v in enumerate(lock)) + "Late Guy,9,fallback\n")
    (folder / "actuals.csv").write_text("name,dk\n" + "".join(f"P{i},{v}\n" for i, v in enumerate(act) if i != 9))     # P9 not in the box = 0
    rows = lp.grade(log=lambda *a: None)
    r = rows[0]
    assert r["players"] == 10 and r["only_lock"] == 1 and r["only_3pm"] == 0 and r["moved_3plus"] == 2
    assert r["mae_lock"] < r["mae_3pm"] and r["sp_lock"] > r["sp_3pm"]
    out = list(csv.DictReader(open(tmp_path / "lock_grade.csv")))
    assert out[0]["date"] == "2026-10-21" and list(out[0]) == lp.GRADE_HEADER


def test_rebuild_drops_players_out_now_and_reports_changes(tmp_path, monkeypatch):
    folder = _slate(tmp_path, monkeypatch)
    dk = list(csv.DictReader(open(folder / "DKSalaries_NBA_2026-10-21.csv", encoding="utf-8-sig")))
    ids = [r["ID"] for r in dk]
    (folder / "lineups.csv").write_text("PG,SG,SF,PF,C,G,F,UTIL\n" + ",".join(ids[:8]) + "\n" + ",".join(ids[1:9]) + "\n")
    (folder / "lock").mkdir()
    (folder / "lock" / "projections.csv").write_text("name,proj,source\n" + "".join(f"{r['Name']},{20 + i},props_nba\n" for i, r in enumerate(dk)))
    (folder / "lock" / "projections_info.json").write_text(json.dumps({"games": 3, "min_before_tip": 45.0}))
    out1, out2 = dk[0]["Name"], dk[1]["Name"]
    (folder / "news_state.json").write_text(json.dumps({"players": {ids[0]: {"name": out1, "status": "OUT"}, ids[2]: {"name": dk[2]["Name"], "status": "Q"}}}))
    (folder / "feeds_log.csv").write_text("at,source,game,team,player,person_id,lineup_status,roster_status,starter,src_ts\n"
                                         f"x,nba_lineups,g,T,{out2},1,Expected,Inactive,0,x\n")
    seen = {}

    def fake_build(dk_csv, proj, out_dir, a, log, lines=None):
        seen["exclude"], seen["rank"] = a.exclude, a.rank
        (out_dir / "lineups.csv").write_text("PG,SG,SF,PF,C,G,F,UTIL\n" + ",".join(ids[1:9]) + "\n" + ",".join(ids[2:10]) + "\n")
        return out_dir / "lineups.csv", ""
    quiet = lambda *a: None
    assert lp.rebuild("2026-10-21", log=quiet, build=fake_build) == "built"
    assert sorted(seen["exclude"]) == sorted([out1, out2])          # DK OUT + NBA.com inactive; Q stays in
    assert seen["rank"] == "p98"
    readme = (folder / "lock" / "README.md").read_text()
    assert "1 of 2 lineups differ" in readme and f"{out1}: -1" in readme
    assert "NEAR-LOCK REBUILD" in (folder / "news.md").read_text()
    assert (folder / "lineups.csv").read_text().count("\n") == 3                   # 3 PM set untouched
    assert lp.rebuild("2026-10-21", log=quiet, build=fake_build) == "exists"

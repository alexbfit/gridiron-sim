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

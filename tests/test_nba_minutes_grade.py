"""Q632: minutes log appends timestamped rows; grade buckets predicted vs box minutes (missing from the box = 0)."""
import csv
import datetime as dt

from sports import nba_minutes_grade as mg


def _write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def test_log_and_grade(tmp_path, monkeypatch):
    monkeypatch.setattr(mg, "BASE", tmp_path)
    d = tmp_path / "2026-12-20"
    proj = [[f"P{i}", "BOS", 4000, 10.0 + i, 30 - 2 * i if i < 12 else 8.0, "props"] for i in range(16)]
    _write(d / "projections.csv", ["name", "team", "salary", "proj", "minutes", "source"], proj)
    _write(d / "actuals.csv", ["name", "team", "minutes", "dk"], [[f"P{i}", "BOS", 30 - 2 * i, 10] for i in range(15)])  # P15 sat
    t = dt.datetime(2026, 12, 20, 20, 0, tzinfo=dt.timezone.utc)
    assert mg.log_minutes(d, "3pm", now=t) == 16
    assert mg.log_minutes(d, "3pm", now=t + dt.timedelta(hours=1)) == 16
    log = list(csv.DictReader(open(d / "minutes_log.csv")))
    assert len(log) == 32 and log[0]["ts_utc"] == "2026-12-20T20:00:00Z" and log[-1]["ts_utc"] == "2026-12-20T21:00:00Z"
    rows = mg.grade(log=lambda *a: None)
    allr = [r for r in rows if r["bucket"] == "all"][0]
    assert allr["stage"] == "3pm" and allr["n"] == 16 and allr["played"] == round(15 / 16, 3)
    assert (tmp_path / "minutes_grade.csv").exists()
    fringe = [r for r in rows if r["bucket"].startswith("fringe")][0]
    assert fringe["n"] == 6        # P12..P15 at 8.0 and P10/P11 at 10/8 -> under 12


def test_proj_grade(tmp_path, monkeypatch):
    monkeypatch.setattr(mg, "BASE", tmp_path)
    for k, day in enumerate(("2026-12-18", "2026-12-19", "2026-12-20")):
        d = tmp_path / day
        proj = [[f"P{i}", "BOS", 4000, 40 - 2 * i, 30 - i, "props_partial" if i < 8 else "fallback"] for i in range(14)]
        _write(d / "projections.csv", ["name", "team", "salary", "proj", "minutes", "source"], proj)
        # day 3 scrambles the order so its Spearman falls
        acts = [[f"P{i}", "BOS", 30 - i, (40 - 2 * i) if k < 2 else (10 + (i * 7) % 13)] for i in range(13)]   # P13 DNP
        _write(d / "actuals.csv", ["name", "team", "minutes", "dk"], acts)
    rows = mg.grade_proj(log=lambda *a: None)
    head = [r for r in rows if r["stage"] == "3pm" and r["group"] == "all"]
    assert len(head) == 3 and head[0]["spearman"] > 0.9 and head[0]["props_share"] == round(8 / 14, 3)
    assert head[2]["roll7_spearman"] < head[1]["roll7_spearman"]
    assert {r["group"] for r in rows} >= {"props", "no props", "min rotation 24+"}
    assert head[0]["dnp_misses"] == 1          # P13 projected 14 DK, not in the box score

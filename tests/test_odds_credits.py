"""Odds API credit ledger (jobs/odds_credits.py, researcher Q674): one row per caller per run, spent from x-requests-last."""
import csv

import odds_credits as oc


def test_note_sums_cost_and_keeps_the_last_reading(tmp_path, monkeypatch):
    oc._state.clear()
    monkeypatch.setenv("GITHUB_RUN_ID", "42"); monkeypatch.setenv("GITHUB_WORKFLOW", "gameday-refresh")
    oc.note({"x-requests-remaining": "9105", "x-requests-used": "10895", "x-requests-last": "0"}, "props", "events")
    for k in range(3):
        oc.note({"x-requests-remaining": str(9099 - 6 * k), "x-requests-used": "x", "x-requests-last": "6"}, "props", "events/abc/odds")
    oc.note({"x-requests-remaining": "480"}, "odds", "odds")           # no cost header: first reading spends nothing
    oc.note({"x-requests-remaining": "478"}, "odds", "odds")           # falls back to the drop in remaining
    oc.note(None, "odds")
    path = tmp_path / "ledger.csv"
    out = oc.flush(path, log_run=False)
    by = {r["caller"]: r for r in out}
    assert by["props"]["calls"] == 4 and by["props"]["spent"] == 18 and by["props"]["remaining"] == 9087 and by["props"]["used"] == 10895
    assert by["odds"]["spent"] == 2 and by["odds"]["remaining"] == 478 and by["odds"]["run"] == "42-1" and by["odds"]["workflow"] == "gameday-refresh"
    assert not oc._state
    oc.note({"x-requests-remaining": "470", "x-requests-last": "1"}, "odds")
    oc.flush(path, log_run=False)
    rows = list(csv.DictReader(open(path)))
    assert len(rows) == 3 and rows[-1]["remaining"] == "470" and list(rows[0]) == oc.FIELDS


def test_exit_hook_never_writes_under_pytest(tmp_path, monkeypatch):
    oc._state.clear()
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(oc, "LEDGER", tmp_path / "x.csv")
    oc.note({"x-requests-remaining": "100", "x-requests-last": "1"}, "odds")
    oc._at_exit()
    assert not (tmp_path / "x.csv").exists()
    oc._state.clear()

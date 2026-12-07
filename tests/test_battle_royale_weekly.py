"""Weekly Battle Royale update: jobs/battle_royale_weekly.py, and the settings file the engine reads."""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))

import battle_royale_engine as eng       # noqa: E402
import battle_royale_weekly as wk        # noqa: E402

V = [v[0] for v in eng.VARIANTS]


def standings_csv():
    head = ["Rank", "EntryId", "EntryName", "TimeRemaining", "Points", "Lineup", "", "Player", "Roster Position", "%Drafted", "FPTS"]
    rows = [["1", "11", "someuser (1/2)", "0", "177.46", "QB Jordan Love RB ...", "", "Justin Jefferson", "WR", "16.53%", "43.9"],
            ["2", "12", "otheruser (3/9)", "0", "150.10", "QB ...", "", "Jahmyr Gibbs", "RB", "16.47%", "23.5"],
            ["3", "13", "ablakes524 (1/2)", "0", "126.82", "QB Jared Goff ...", "", "Christian Watson", "WR", "0.75%", "23.3"],
            ["", "", "", "", "", "", "", "Jared Goff", "QB", "0.53%", "15.32"]]
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(head)
    w.writerows(rows)
    return "﻿" + out.getvalue()


def test_import_keeps_points_and_draft_rates_but_no_names(tmp_path, monkeypatch):
    monkeypatch.setattr(wk, "STANDINGS", tmp_path / "standings")
    z = tmp_path / "contest-standings-198401073.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("contest-standings-198401073.csv", standings_csv())
    path, st = wk.import_standings(z, "DK-2026-13-main")
    text = path.read_text()
    assert "someuser" not in text and "ablakes524" not in text and "QB Jordan Love" not in text   # the repository is public
    assert st["contest"] == "198401073" and st["entries"] == 3 and st["points"] == [177.46, 150.10, 126.82]
    assert st["drafted"]["Christian Watson"] == pytest.approx(0.0075) and st["fpts"]["Jared Goff"] == pytest.approx(15.32)
    assert wk.pod_from(st["drafted"]) == 6                         # 16.53% drafted = taken in every room of six


def entry(rows, graded=True, real=None):
    return {"graded": graded, "rows": {n: {"a_pts": v, "group": "Pick engine"} for n, v in rows.items()}, **({"real": real} if real else {})}


def test_engine_changes_only_on_a_clear_lead_over_enough_weeks():
    cur, other = V[7], V[5]
    rng = np.random.default_rng(1)
    few = {f"w{k}": entry({cur: 1.0, other: 9.0}) for k in range(wk.MIN_WEEKS - 1)}
    keep, _, why = wk.choose_engine(few, cur)
    assert keep == cur and "need" in why                          # big lead, too few weeks
    noisy = {f"w{k}": entry({cur: 2.0 + d, other: 2.5 - d}) for k, d in enumerate(rng.normal(0, 8, 12))}
    noisy_pick, _, why = wk.choose_engine(noisy, cur)
    if noisy_pick != cur:
        assert "switched" in why
    clear = {f"w{k}": entry({cur: 1.0 + 0.1 * k, other: 6.0 + 0.1 * k}) for k in range(wk.MIN_WEEKS + 2)}
    pick, table, why = wk.choose_engine(clear, cur)
    assert pick == other and "switched" in why and table[0]["variant"] == other
    ungraded = {"w1": entry({other: 50.0}, graded=False)}
    assert wk.choose_engine(ungraded, cur)[0] == cur


def test_field_model_waits_for_enough_standings():
    cur = {"noise": 1.0, "stack_pull": 3.0, "pod": 6}
    one = {"w1": entry({}, real={"pod": 6, "fit": {"noise": 4.0, "stack_pull": 0.0}})}
    out, why = wk.choose_field(one, cur)
    assert out["noise"] == 1.0 and out["pod"] == 6 and "applied once" in why
    two = {**one, "w2": entry({}, real={"pod": 6, "fit": {"noise": 3.0, "stack_pull": 0.0}})}
    out, _ = wk.choose_field(two, cur)
    assert out["noise"] == 3.5 and out["stack_pull"] == 0.0
    pods = {"w1": entry({}, real={"pod": 12})}
    assert wk.choose_field(pods, cur)[0]["pod"] == 12          # room size is observed, applied at once


def test_settings_file_feeds_the_engine(tmp_path):
    assert eng.load_settings(tmp_path / "missing.json") == {k: dict(v) for k, v in eng.DEFAULTS.items()}
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"engine": {"variant": V[4], "share": 0.01, "lean": 0.0, "reach_rounds": 1}, "field": {"noise": 2.5}, "why": {}}))
    s = eng.load_settings(f)
    assert s["engine"]["variant"] == V[4] and s["field"]["noise"] == 2.5 and s["field"]["pod"] == 6 and "why" in s
    f.write_text("not json")
    assert eng.load_settings(f)["engine"] == eng.DEFAULTS["engine"]
    for name, share, lean, rounds in eng.VARIANTS:
        assert eng.variant_params(name) == (share, lean, rounds)


def test_new_settings_writes_a_complete_file():
    led = {f"DK-2026-{k:02d}-main": entry({v: 1.0 for v in V}) for k in range(4, 8)}
    s = wk.new_settings(led, eng.load_settings("/nonexistent"))
    assert set(s["engine"]) == {"variant", "share", "lean", "reach_rounds"} and s["weeks_graded"] == 4
    assert eng.variant_params(s["engine"]["variant"])[0] == s["engine"]["share"]

import csv
import datetime as dt

import numpy as np

from sports import nba_team_minutes as T


def _team(k=20, n=10):
    """Ten players; player 0 (34 minutes) missed games 5-9, when player 9 played 25 instead of 12."""
    M = np.tile(np.array([34, 32, 30, 28, 26, 22, 20, 18, 18, 12], float), (k, 1))
    M[5:10, 0], M[5:10, 9] = 0, 25
    return M, M * 1.0, (M >= 26).astype(float), np.array([0, 0, 1, 1, 2, 0, 1, 2, 0, 0], float)


def test_games_with_the_same_man_out_count_most():
    M, D, S, posg = _team()
    full = {r["j"]: r for r in T.team_features(M, D, S, posg, np.ones(10, bool))}
    av = np.ones(10, bool); av[0] = False
    out = {r["j"]: r for r in T.team_features(M, D, S, posg, av)}
    assert 0 not in out and set(full) == set(range(10))
    assert abs(full[9]["k0"] - 12) < 3 and out[9]["k0"] > full[9]["k0"] + 2
    assert out[1]["vac"] == full[0]["m10"] and full[1]["vac"] == 0
    assert T.team_features(M[:3], D[:3], S[:3], posg, av) == []            # too little history


def test_shipped_models_load_and_predict():
    M, D, S, posg = _team()
    rows = T.team_features(M, D, S, posg, np.ones(10, bool))
    got = T.predict(rows)
    assert len(got) == 10 and all(0 <= m <= 48 and 0 <= p <= 1 for m, p, _ in got)
    assert got[0][0] > got[9][0] + 10                                      # a starter plays more than the last man


def test_log_and_grade(tmp_path, monkeypatch):
    f = tmp_path / "2026-12-22"; f.mkdir()
    (f / "DK.csv").write_text("Name,Status\nBench One,\nBench Two,\nHurt Guy,OUT\nStar,\n")
    (f / "projections.csv").write_text("name,team,salary,proj,source\nBench One,BOS,3000,10,fallback\nBench Two,BOS,3100,8,fallback\n"
                                       "New Guy,BOS,3000,5,fallback\nStar,BOS,9000,45,props_nba\n")
    seen = {}

    def fake(day, ok, log):
        seen["ok"] = ok
        return {"bench one": (20.0, .9, 16.0), "bench two": (10.0, .5, 4.0), "star": (36.0, 1.0, 40.0)}
    monkeypatch.setattr(T, "project", fake)
    before = (f / "projections.csv").read_text()
    assert T.log_shadow(f, dt.date(2026, 12, 22), f / "DK.csv", log=lambda *a: None) == 2        # props and unmatched players are skipped
    assert seen["ok"] == {"bench one", "bench two", "star"} and (f / "projections.csv").read_text() == before
    assert T.grade(tmp_path, log=lambda *a: None) == []                                           # no box scores yet
    (f / "actuals.csv").write_text("name,dk,minutes\nBench One,18,22\n")                        # Bench Two did not play = 0
    rows = {(r["date"], r["version"]): r for r in T.grade(tmp_path, log=lambda *a: None)}
    assert [rows[("2026-12-22", v)]["mae"] for v in T.VERSIONS] == [8.0, 3.0, 5.5]
    assert rows[("ALL", "live")]["played"] == 1
    assert len(list(csv.DictReader(open(tmp_path / "bench_shadow_grade.csv")))) == 6

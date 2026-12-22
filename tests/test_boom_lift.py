"""--boom-lift is a test option on the builder: cheap flex (RB/WR/TE <= $7K, proj >= 3) get their candidate score scaled
by 1 + a*(pct rank of sim value-boom odds - .5). Off (default, and 0) the build is unchanged; on, lineups stay valid."""
import json

import numpy as np

from conftest import run_main
from test_sunday import board, check_lineup, ext_flags

FLAGS = "--contest gpp --n 20 --candidates 3 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7 --rank k3".split()


def _build(monkeypatch, tmp_path, ss, name, extra=()):
    js = tmp_path / f"{name}.json"
    assert run_main("build_lineups", FLAGS + ss + list(extra) + ["--json", str(js)], monkeypatch) == 0
    return [L["ids"] for L in json.load(open(js))["lineups"]]


def test_weights():
    import build_lineups as bl
    pool = [dict(site_player_id=str(k), position=pos, salary=sal, mean=m) for k, (pos, sal, m) in enumerate(
        [("WR", 4000, 8), ("WR", 5000, 9), ("TE", 3000, 6), ("RB", 6500, 12), ("WR", 8000, 20), ("QB", 5000, 18), ("WR", 3000, 2)])]
    rng = np.random.default_rng(1)
    matrix = {p["site_player_id"]: rng.gamma(2, p["mean"] / 2, 2000).astype(np.float32) for p in pool}
    w = bl.boom_lift(pool, lambda p: p["mean"], matrix, 0.2, "DK")
    assert set(w) == {"0", "1", "2", "3"}                  # no $8K WR, no QB, no proj < 3
    assert abs(max(w.values()) - 1.1) < 1e-9 and min(w.values()) > 0.9 - 1e-9
    assert bl.boom_lift(pool, lambda p: p["mean"], matrix, 0.0, "DK") == {}
    assert bl.boom_lift(pool, lambda p: p["mean"], matrix, 0.2, "FD") == {}
    assert bl.boom_lift(pool, lambda p: p["mean"], None, 0.2, "DK") == {}


def test_off_is_unchanged_and_on_is_valid(db, monkeypatch, tmp_path):
    import build_lineups as bl
    assert bl.parse_args([]).boom_lift == 0.0
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    plain = _build(monkeypatch, tmp_path, ss, "plain")
    zero = _build(monkeypatch, tmp_path, ss, "zero", ["--boom-lift", "0"])
    assert plain == zero
    on = _build(monkeypatch, tmp_path, ss, "on", ["--boom-lift", "0.2"])
    assert len(on) == 20
    b = board(db)
    for ids in on:
        check_lineup(ids, b, stack=2, max_te=1)


def test_k3c_counts_shared_variance_three_times():
    """k3c equals k3 for independent players and beats it when they score together; capped_top holds the player cap."""
    import build_lineups as bl
    rng = np.random.default_rng(3)
    a, b, e = (rng.normal(0, 5, 20000).astype(np.float32) for _ in range(3))
    byid = {k: dict(site_player_id=k, salary=5000, mean=20.0) for k in "abc"}
    m = {"a": 20 + a, "b": 20 + b, "c": 20 + (a + e) / np.sqrt(2)}
    st = lambda ids: bl.lineup_stats(ids, byid, lambda p: p["mean"], {}, m)
    assert abs(st(["a", "b"])["k3c"] - st(["a", "b"])["k3"]) < 0.5
    t = m["a"] + m["c"]
    ind = np.var(m["a"]) + np.var(m["c"])
    want = t.mean() + 3 * np.sqrt(ind + bl.COV_W * (np.var(t) - ind))
    assert abs(st(["a", "c"])["k3c"] - want) < 0.1 and st(["a", "c"])["k3c"] > st(["a", "c"])["k3"] + 2
    L = [dict(ids=[p, str(k)], k3c=10 - k) for k, p in enumerate("xxxy")]
    assert [q["k3c"] for q in bl.capped_top(L, "k3c", 3, 2)] == [10, 9, 7]

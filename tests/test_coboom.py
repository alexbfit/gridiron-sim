"""--rerank coboom is a test option on the gpp builder (research rounds 16-19). Off by default the build is unchanged;
on, it only reorders candidates, so every lineup is still a valid Sunday lineup and the build is repeatable."""
import json

import numpy as np

from conftest import run_main
from test_sunday import board, check_lineup, ext_flags

FLAGS = "--contest gpp --n 20 --candidates 3 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7 --rank k3".split()


def _build(monkeypatch, tmp_path, ss, name, extra=()):
    js = tmp_path / f"{name}.json"
    assert run_main("build_lineups", FLAGS + ss + list(extra) + ["--json", str(js)], monkeypatch) == 0
    return json.load(open(js))["lineups"]


def test_off_by_default(db, monkeypatch, tmp_path):
    import build_lineups as bl
    a = bl.parse_args([])
    assert a.rerank == "none" and a.coboom_q == 0.85 and a.coboom_w == 2.0
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    plain = _build(monkeypatch, tmp_path, ss, "plain")
    none = _build(monkeypatch, tmp_path, ss, "none", ["--rerank", "none"])
    assert [L["ids"] for L in plain] == [L["ids"] for L in none]


def test_on_gives_valid_repeatable_lineups(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    one = _build(monkeypatch, tmp_path, ss, "one", ["--rerank", "coboom"])
    two = _build(monkeypatch, tmp_path, ss, "two", ["--rerank", "coboom"])
    assert [L["ids"] for L in one] == [L["ids"] for L in two] and len(one) == 20
    b = board(db)
    for L in one:
        check_lineup(L["ids"], b, stack=2, max_te=1)


def test_order_rewards_players_who_boom_together():
    import build_lineups as bl
    rng = np.random.default_rng(0)
    base = rng.normal(10, 3, 1000).astype(np.float32)
    byid = {k: {"site_player_id": k, "game_info": "A@B 12/06/2026 01:00PM ET", "team": "A"} for k in "abcd"}
    matrix = {"a": base, "b": base + rng.normal(0, .5, 1000).astype(np.float32),     # a and b boom together
              "c": rng.normal(10, 3, 1000).astype(np.float32), "d": rng.normal(10, 3, 1000).astype(np.float32)}
    L1 = {"ids": ["a", "b"], "proj": 20, "k3": 30.0}; L2 = {"ids": ["c", "d"], "proj": 20, "k3": 30.1}
    out = bl.coboom_order([L2, L1], byid, matrix, "k3")
    assert out[0] is L1 and L1["coboom"] > L2["coboom"]
    assert bl.coboom_order([L2, L1], byid, {}, "k3") == [L2, L1]                    # no matrix: unchanged

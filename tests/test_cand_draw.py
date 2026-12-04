"""--cand-draw is a test option on the builder: each candidate's score carries one simulated outcome. What must hold:
off (the default, and an explicit 0) the build is exactly what it was; on, every lineup is still a valid Sunday lineup,
the build is repeatable for a seed, and the candidates only look at the draw columns they are allowed to."""
import json

from conftest import run_main
from test_sunday import board, check_lineup, ext_flags

FLAGS = "--contest gpp --n 20 --candidates 3 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7 --rank k3".split()


def _build(monkeypatch, tmp_path, ss, name, extra=()):
    import build_lineups as bl
    js = tmp_path / f"{name}.json"
    assert run_main("build_lineups", FLAGS + ss + list(extra) + ["--json", str(js)], monkeypatch) == 0
    return [L["ids"] for L in json.load(open(js))["lineups"]], bl.LAST_CAND_DRAWS


def test_off_by_default_and_zero_is_the_same_build(db, monkeypatch, tmp_path):
    import build_lineups as bl
    a = bl.parse_args([])
    assert a.cand_draw == 0.0 and a.cand_draw_n == 1 and a.cand_draw_from == 0
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    plain, d0 = _build(monkeypatch, tmp_path, ss, "plain")
    zero, d1 = _build(monkeypatch, tmp_path, ss, "zero", ["--cand-draw", "0"])
    assert plain == zero and d0 is None and d1 is None


def test_on_builds_valid_repeatable_lineups_from_the_allowed_draws(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    plain, _ = _build(monkeypatch, tmp_path, ss, "plain")
    one, draws = _build(monkeypatch, tmp_path, ss, "one", ["--cand-draw", "0.5", "--cand-draw-from", "60"])
    two, draws2 = _build(monkeypatch, tmp_path, ss, "two", ["--cand-draw", "0.5", "--cand-draw-from", "60"])
    assert one == two and (draws == draws2).all()                           # same seed, same build
    assert draws.shape == (60, 1) and draws.min() >= 60 and draws.max() < 500    # the fixture's matrix has 500 draws
    assert one != plain and len(one) == 20
    b = board(db)
    for ids in one:
        check_lineup(ids, b, stack=2, max_te=1)
    five, d5 = _build(monkeypatch, tmp_path, ss, "five", ["--cand-draw", "1", "--cand-draw-n", "5"])
    assert d5.shape == (60, 5) and d5.min() >= 0 and len(five) == 20
    for ids in five:
        check_lineup(ids, b, stack=2, max_te=1)

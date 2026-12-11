import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "jobs"))
from sports.nba_redistribute import redistribute, pos_group


def _team():
    spec = [("PG", 36), ("SG", 32), ("SF", 34), ("PF", 30), ("C", 28), ("PG", 18), ("SF", 20), ("C", 16), ("SG", 14), ("PF", 12)]
    return [dict(id=i, team="BOS", pos=p, minutes=m, proj=m * 1.2) for i, (p, m) in enumerate(spec)] + \
           [dict(id=99, team="NYK", pos="C", minutes=30, proj=40)]


def test_out_player_zeroed_and_total_kept():
    ps = _team()
    r = redistribute(ps, {0})
    assert r[0] == (0.0, 0.0)
    assert abs(sum(v[0] for k, v in r.items() if k != 99) - 240) < 1e-6
    assert r[99] == (30.0, 40.0)                     # other team untouched


def test_backup_same_position_gains_most():
    r = redistribute(_team(), {0})                 # starting PG out
    gain = {i: r[i][0] - p["minutes"] for i, p in enumerate(_team()[:10]) if i}
    assert max(gain, key=gain.get) == 5            # the 18-min backup PG
    assert all(v[0] <= 42 for v in r.values())
    assert abs(r[5][1] / r[5][0] - 1.2) < 1e-9      # per-minute production unchanged


def test_pos_group():
    assert pos_group("PG/SG") == "G" and pos_group(["SF", "PF"]) == "F" and pos_group("PF/C") == "C" and pos_group("G/UTIL") == "G"


def test_no_outs_is_identity():
    ps = _team()
    assert redistribute(ps, set()) == {p["id"]: (float(p["minutes"]), float(p["proj"])) for p in ps}

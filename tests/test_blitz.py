"""RB blitz rule: z from past weeks only, bounded factors, and no effect when the charting is missing, thin or old."""
import csv

import blitz
import ext_projections as xp

TEAMS = [f"T{i:02d}" for i in range(32)]


def rows(weeks):
    return [{"week": w, "team": t, "blitz": .10 + .01 * i} for w in weeks for i, t in enumerate(TEAMS)]


def test_z_uses_only_past_weeks_and_is_clipped():
    base = rows(range(1, 8))
    z = blitz.blitz_z(base, 8)
    assert len(z) == 32 and z["T31"] > 1 and z["T00"] < -1 and max(map(abs, z.values())) <= blitz.Z_CLIP
    later = base + [{"week": 8, "team": "T00", "blitz": .99}]
    assert blitz.blitz_z(later, 8) == z


def test_no_z_when_thin_or_old():
    assert blitz.blitz_z([], 8) == {}
    assert blitz.blitz_z(rows([1, 2]), 3) == {}                 # under 3 games
    assert blitz.blitz_z(rows(range(1, 6)), 12) == {}           # charting stopped weeks ago
    assert blitz.blitz_z([r for r in rows(range(1, 8)) if r["team"] < "T10"], 8) == {}


def test_factor():
    assert blitz.rb_factor(2, 15) == 1 - 2 * blitz.BLITZ_K
    assert blitz.rb_factor(-1, 15) == 1 + blitz.BLITZ_K
    assert blitz.rb_factor(2, 9.99) == 1 and blitz.rb_factor(None, 15) == 1


def test_write_props_cuts_only_lead_backs(tmp_path):
    games = [{"home_team": "LA", "away_team": "ARI"}]
    assert xp.opponents(games) == {"LA": "ARI", "ARI": "LA"}
    board = {i: {"player_name": n, "team": t, "position": p} for i, n, t, p in
             (("1", "Lead", "LAR", "RB"), ("2", "Backup", "LAR", "RB"), ("3", "Wideout", "LAR", "WR"), ("4", "Other", "ARI", "RB"))}
    props = [{"site_player_id": i, "mean": m} for i, m in (("1", 20), ("2", 5), ("3", 20), ("4", 20))]
    out = tmp_path / "p.csv"
    xp.write_props(board, props, {}, out, {"LA": 2.0})
    got = {r["Name"]: float(r["Proj"]) for r in csv.DictReader(open(out))}
    assert got == {"Lead": 18.2, "Backup": 5, "Wideout": 20, "Other": 20}


def test_missing_file_changes_nothing(tmp_path):
    assert xp.opponent_blitz([{"home_team": "LA", "away_team": "ARI"}], 2026, 16, tmp_path) == {}


def test_committed_file_is_usable():
    z = blitz.blitz_z(blitz.read(2026), 16)
    assert len(z) == 32 and {"LA", "JAX", "WAS"} <= set(z)

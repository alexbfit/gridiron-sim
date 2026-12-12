"""Bench haircut skips players whose absence from the team's latest game was an injury listing."""
from jobs import simulate as sim


def _logs():
    rows = []
    for wk in range(1, 12):   # team plays weeks 1-13; the WR plays 1-11, misses 12-13
        rows.append({"player_id": "wr1", "season": 2026, "week": wk, "team": "CIN", "position": "WR",
                     "targets": 8, "receptions": 5, "receiving_yards": 60, "receiving_tds": 0, "carries": 0,
                     "rushing_yards": 0, "rushing_tds": 0, "attempts": 0, "passing_yards": 0, "passing_tds": 0,
                     "interceptions": 0})
    return rows


def _games():
    return {("CIN", 2026, wk): {"targets": 32, "carries": 25, "attempts": 34} for wk in range(1, 14)}


def test_injury_absence_keeps_usage():
    base = sim.player_params(_logs(), _games(), 2026, {"wr1": "CIN"})["wr1"]["tgt_share"]
    back = sim.player_params(_logs(), _games(), 2026, {"wr1": "CIN"},
                             inj_out={("wr1", 2026, 13)})["wr1"]["tgt_share"]
    assert abs(back - 2 * base) < 1e-9          # no haircut for the injury absence
    other = sim.player_params(_logs(), _games(), 2026, {"wr1": "CIN"},
                              inj_out={("wr1", 2026, 12)})["wr1"]["tgt_share"]
    assert abs(other - base) < 1e-9             # listed only in an earlier week: haircut stays

"""--rank p999: lineup_stats exposes the 99.9th percentile of the simulated total (roadmap Q508)."""
import numpy as np
import build_lineups as b


def test_p999_is_the_999th_percentile():
    ps = {str(i): {"site_player_id": str(i), "salary": 5000, "proj": 10.0} for i in range(9)}
    m = {str(i): np.random.default_rng(i).normal(10, 5, 10000).astype(np.float32) for i in range(9)}
    out = b.lineup_stats([str(i) for i in range(9)], ps, lambda p: p["proj"], {}, m)
    tot = sum(m[str(i)] for i in range(9))
    assert out["p999"] == round(float(np.percentile(tot, 99.9)), 1)
    assert out["p999"] > out["p98"] > out["p90"]


def test_rank_choice_accepts_p999():
    src = open(b.__file__).read()
    assert '"p999", "cvar995", "proj"]' in src


def test_cvar995_is_mean_of_top_half_percent():
    ps = {str(i): {"site_player_id": str(i), "salary": 5000, "proj": 10.0} for i in range(9)}
    m = {str(i): np.random.default_rng(i).normal(10, 5, 10000).astype(np.float32) for i in range(9)}
    out = b.lineup_stats([str(i) for i in range(9)], ps, lambda p: p["proj"], {}, m)
    tot = np.sort(sum(m[str(i)] for i in range(9)))
    assert abs(out["cvar995"] - float(tot[-50:].mean())) < 0.11
    assert out["cvar995"] > out["p98"]

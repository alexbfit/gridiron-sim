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


def test_cover_order_prefers_draw_coverage_over_rank():
    """Two near-copies that boom in the same draws vs. one that booms elsewhere: the greedy takes the best, then the other one."""
    n = 1000
    base = np.zeros(n, np.float32); boomA = base.copy(); boomA[:100] = 50; boomB = base.copy(); boomB[500:580] = 50
    m = {"a": boomA, "a2": boomA * 0.99, "b": boomB, "x": np.full(n, 10, np.float32)}
    byid = {k: {"site_player_id": k, "salary": 1, "proj": 1.0} for k in m}
    L = [{"ids": ["a", "x"]}, {"ids": ["a2", "x"]}, {"ids": ["b", "x"]}]
    out = b.cover_order(L, m, lambda p: p["proj"], byid, 2)
    assert [o["ids"][0] for o in out] == ["a", "b"]
    assert b.LAST_COVER_HIT == 0.18


def test_qb_cap_order_caps_the_leading_lineups_per_qb():
    """q4 shadow rule (roadmap Q563): the first `top` hold at most `cap` per QB in kept order, pulling from the ranked rest if needed."""
    byid = {q: {"position": "QB"} for q in ("q1", "q2", "q3")}
    byid.update({f"p{i}": {"position": "WR"} for i in range(20)})
    mk = lambda q, i: {"ids": [q, f"p{i}"]}
    kept = [mk("q1", i) for i in range(5)] + [mk("q2", 5), mk("q1", 6)]
    extra = mk("q3", 7)
    out = b.qb_cap_order(kept, kept + [extra], byid, 2, 4)
    assert len(out) == len(kept)
    assert [o["ids"] for o in out[:4]] == [["q1", "p0"], ["q1", "p1"], ["q2", "p5"], ["q3", "p7"]]
    assert sum(1 for o in out[:4] if o["ids"][0] == "q1") == 2

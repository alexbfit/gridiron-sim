"""--odds: fitted field sampler and the info-only field-odds report (contest_sim header has the calibration)."""
import numpy as np
import contest_sim as cs


def _slate(seed=0):
    rng = np.random.default_rng(seed); pool, m = [], {}
    teams = ["A", "B", "C", "D", "E", "F"]
    for t, team in enumerate(teams):
        opp = teams[t ^ 1]
        for pos, n, sal, mu in (("QB", 1, 6500, 20), ("RB", 2, 6000, 13), ("WR", 3, 6200, 13), ("TE", 1, 4500, 8), ("DST", 1, 3000, 7)):
            for k in range(n):
                i = f"{team}{pos}{k}"; s = sal - 900 * k
                pool.append(dict(site_player_id=i, position=pos, team=team, opponent=opp, salary=s, mean=mu - 3 * k))
                m[i] = rng.normal(mu - 3 * k, 6, 4000).astype(np.float32)
    own = {p["site_player_id"]: 30.0 if p["salary"] >= 6000 else 8.0 for p in pool}
    return pool, m, own


def test_fitted_field_is_legal():
    pool, m, own = _slate()
    F = cs.fitted_field(pool, own, 50000, 3000, np.random.default_rng(1))
    by = {p["site_player_id"]: p for p in pool}
    assert F.shape[1] == 9 and len(F) > 1000
    for row in F[:300]:
        pos = [by[i]["position"] for i in row]
        assert pos[0] == "QB" and pos[8] == "DST" and pos[1:3] == ["RB", "RB"] and pos[3:6] == ["WR"] * 3 and pos[6] == "TE"
        assert pos[7] in ("RB", "WR", "TE") and len(set(row)) == 9
        assert 0.98 * 50000 <= sum(by[i]["salary"] for i in row) <= 50000


def test_field_odds_orders_and_is_consistent():
    pool, m, own = _slate()
    F = cs.fitted_field(pool, own, 50000, 3000, np.random.default_rng(2))
    proj = lambda i: float(np.mean(m[i]))
    srt = sorted(map(tuple, F), key=lambda L: sum(proj(i) for i in L))
    strong, weak = srt[-1], srt[0]
    (s, w), anyv = cs.field_odds([strong, weak], F, m, proj, 259115, payout="pa")
    assert s["finish_pct"] > w["finish_pct"] and s["e_prize"] >= w["e_prize"] and s["p_top1pct"] >= w["p_top1pct"]
    for o in (s, w):
        assert 0 <= o["p_first"] <= o["p_top10"] <= o["p_top01"] <= o["p_top1pct"] <= 1
    # "any of them" is at least the best single lineup and at most the sum
    for k in ("p_top1pct", "p_top01", "p_top10", "p_first"):
        assert max(s[k], w[k]) - 1e-9 <= anyv[k] <= s[k] + w[k] + 1e-9
    assert cs.payout_fn("pa", 259115)(np.array([1.0]))[0] == 50000


def test_field_drawn_from_the_field_itself_is_calibrated():
    """A lineup drawn from the same sampler as the field must come out near its base rates: top 1% about 1% of the time,
    top 10 of 100,000 about 10 / 100,000 (the tail past the sample's top 50 and the Poisson count ahead)."""
    pool, m, own = _slate(3)
    rng = np.random.default_rng(4)
    F = cs.fitted_field(pool, own, 50000, 6000, rng); mine = [tuple(r) for r in cs.fitted_field(pool, own, 50000, 300, rng)]
    res, _ = cs.field_odds(mine, F, m, lambda i: float(np.mean(m[i])), 100000, payout="pa")
    top1 = np.mean([o["p_top1pct"] for o in res]); top10 = np.mean([o["p_top10"] for o in res])
    assert 0.007 < top1 < 0.013
    assert 0.4e-4 < top10 < 2.5e-4


def test_prize_table_matches_the_ladder_at_the_top():
    pay = cs.payout_fn("pa", 259115)
    grid, tab = cs._prize_table(pay)
    assert abs(tab[0] - 50000) < 1e-6                       # nobody ahead -> 1st prize
    assert tab[4] < 50000 and tab[4] > 30000 * 0.5          # one expected entry ahead: a mix of 1st, 2nd, 3rd...
    assert np.all(np.diff(tab) <= 1e-6)                     # more entries ahead never pays more

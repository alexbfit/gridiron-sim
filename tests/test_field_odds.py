"""--odds: fitted field sampler and the info-only field-odds report (contest simulator, CS1)."""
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


def test_field_odds_orders_and_calibrates():
    pool, m, own = _slate()
    F = cs.fitted_field(pool, own, 50000, 3000, np.random.default_rng(2))
    proj = lambda i: float(np.mean(m[i]))
    tot = lambda L: sum(proj(i) for i in L)
    srt = sorted(map(tuple, F), key=tot)
    strong, weak = srt[-1], srt[0]
    res = cs.field_odds([strong, weak], F, m, proj, 259115, payout="pa")
    s, w = res
    assert s["finish_pct"] > w["finish_pct"] and s["e_prize"] >= w["e_prize"] and s["p_top1pct"] >= w["p_top1pct"]
    assert abs(s["p_top1pct"] - cs.CAL_SHRINK["p_top1pct"] * s["raw"]["p_top1pct"]) < 1e-9
    assert s["p_first"] <= s["p_top10"] <= s["p_top01"] <= s["p_top1pct"] <= 1
    assert cs.payout_fn("pa", 259115)(np.array([1.0]))[0] == 50000

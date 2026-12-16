"""NBA game context: game lines -> team view, the role x spread correlation table, the ownership model and the
ownership tie-break in lineup selection."""
import sys

import numpy as np

from conftest import JOBS

sys.path.insert(0, str(JOBS))
from test_sports import fake_slate                                        # noqa: E402
from sports import Opts, corr_matrix, sim_matrix                          # noqa: E402
from sports.nba_lines import canon, team_view                             # noqa: E402
from sports.nba_own import predict                                        # noqa: E402
from sports.optimize import select                                        # noqa: E402
from sports.sim import NBA_CTX, nba_roles                                 # noqa: E402


def test_team_view_turns_home_spread_into_both_teams():
    tv = team_view([{"date": "2026-12-08", "away_team": "BOS", "home_team": "GS", "home_spread": "-6.5", "total": "230",
                     "home_ml": "-250", "away_ml": "+200"}])
    assert set(tv) == {"BOS", "GSW"}
    assert tv["GSW"]["spread"] == -6.5 and tv["BOS"]["spread"] == 6.5
    assert abs(tv["GSW"]["team_total"] - 118.25) < 1e-9 and abs(tv["BOS"]["team_total"] - 111.75) < 1e-9
    assert tv["GSW"]["win_p"] > 0.65 and abs(tv["GSW"]["win_p"] + tv["BOS"]["win_p"] - 1) < 1e-9
    assert canon("PHO") == canon("PHX") == "PHX" and canon("NY") == "NYK" and canon("sa") == "SAS"


def _with_lines(slate, spread):
    for p in slate["players"]:
        sign = 1 if int(p["team"][1:]) % 2 == 0 else -1
        p["spread"], p["total"], p["team_total"] = sign * spread, 228.0, 114.0 - sign * spread / 2
    return slate


def test_ctx_table_sets_teammate_and_opponent_pairs_by_role_and_spread():
    s = _with_lines(fake_slate("NBA", teams=2, per_team=9), 12.0)
    ps = s["players"]
    role = nba_roles(ps)
    R = corr_matrix("NBA", ps, ctx=1)
    R0 = corr_matrix("NBA", ps)                              # default: off (backtest neutral / slightly worse)
    assert np.allclose(R0, np.eye(len(ps)))
    i = next(k for k, p in enumerate(ps) if p["team"] == "T0" and role[k] == "S")
    j = next(k for k, p in enumerate(ps) if p["team"] == "T0" and role[k] == "B")
    o = next(k for k, p in enumerate(ps) if p["team"] == "T1" and role[k] == "S")
    assert R[i, j] == NBA_CTX[(True, "BS")][2] < 0          # big spread: star vs his own bench
    assert R[i, o] == NBA_CTX[(False, "SS")][2] > 0         # big spread: the two starting groups sit together
    close = corr_matrix("NBA", _with_lines(fake_slate("NBA", teams=2, per_team=9), 2.0)["players"], ctx=1)
    assert close[i, o] == NBA_CTX[(False, "SS")][0]


def test_ctx_sim_keeps_means_and_produces_the_negative_bench_star_correlation():
    s = _with_lines(fake_slate("NBA", teams=2, per_team=9), 12.0)
    ps, D = sim_matrix(s, 20000, seed=3, ctx=1)
    for k, p in enumerate(ps):
        assert abs(D[k].mean() - p["proj"]) < 0.02 * p["proj"] + 0.05
    role = nba_roles(ps)
    i = next(k for k, p in enumerate(ps) if p["team"] == "T0" and role[k] == "S")
    j = next(k for k, p in enumerate(ps) if p["team"] == "T0" and role[k] == "B")
    assert np.corrcoef(D[i], D[j])[0, 1] < -0.05


def test_ownership_sums_to_eight_hundred_and_favours_value():
    s = fake_slate("NBA", teams=4, per_team=9)
    own = predict(s["players"])
    assert abs(sum(own) - 800) < 1e-6
    ps = s["players"]
    best = max(ps, key=lambda p: p["proj"] / p["salary"])
    worst = min(ps, key=lambda p: p["proj"] / p["salary"])
    assert best["own_pred"] > worst["own_pred"]


def test_own_tie_only_reorders_near_ties():
    s = fake_slate("NBA", teams=4, per_team=9)
    ps = s["players"]
    for p in ps:
        p["own_pred"] = 0.0
    ps[0]["own_pred"] = 50.0
    D = np.zeros((len(ps), 10), dtype=np.float32)
    c_hi = {"idx": [0, 1, 2, 3, 4, 5, 6, 7], "mean": 300.0, "p50": 300.0, "p90": 330.0, "p98": 360.4, "salary": 50000, "w": 0, "fill": False}
    c_tie = {"idx": [8, 9, 10, 11, 12, 13, 14, 15], "mean": 300.0, "p50": 300.0, "p90": 330.0, "p98": 360.1, "salary": 50000, "w": 0, "fill": False}
    c_low = {"idx": [16, 17, 18, 19, 20, 21, 22, 23], "mean": 300.0, "p50": 300.0, "p90": 330.0, "p98": 350.0, "salary": 50000, "w": 0, "fill": False}
    base = select(s, ps, D, [c_low, c_tie, c_hi], Opts(n=3, rank="p98", max_exp=1.0, min_uniq=1), fill=False)
    assert [c["p98"] for c in base] == [360.4, 360.1, 350.0]
    tie = select(s, ps, D, [c_low, c_tie, c_hi], Opts(n=3, rank="p98", max_exp=1.0, min_uniq=1, own_tie=1.0), fill=False)
    assert [c["p98"] for c in tie] == [360.1, 360.4, 350.0]     # the lower-owned near-tie goes first, the 350 stays last


def test_nba_daily_with_lines_reports_them_and_runs_the_options(tmp_path, monkeypatch):
    from test_sports import NBA_DK, NBA_PROPS
    from sports import nba_daily
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    lines = tmp_path / "in_lines.csv"
    lines.write_text("date,away_team,home_team,home_spread,total,home_ml,away_ml,source\n"
                     "2026-10-21,BOS,NY,-2.5,221.5,-135,115,t\n2026-10-21,LAL,GS,-6.5,229,-250,200,t\n"
                     "2026-10-21,DEN,OKC,-4,226.5,-170,145,t\n2026-10-21,MIL,PHI,3,218,135,-160,t\n")
    out = tmp_path / "out"
    rc = nba_daily.main(["--dk", str(NBA_DK), "--props-json", str(NBA_PROPS), "--date", "2026-10-21", "--out-dir", str(out),
                         "--seed", "3", "--sims", "600", "--props-sims", "2000", "--candidates", "2", "--lines", str(lines),
                         "--ctx", "1", "--own-tie", "1"])
    assert rc == 0
    rep = (out / "README.md").read_text()
    assert "## Game lines" in rep and "LAL@GS | -6.5 | 229" in rep
    txt = (out / "lineups.txt").read_text()
    assert "game lines: " in txt and "own " in txt
    assert len((out / "lineups.csv").read_text().strip().splitlines()) == 21


def test_select_relaxes_the_exposure_cap_only_when_it_cannot_fill():
    s = fake_slate("NBA", teams=4, per_team=9)
    ps = s["players"]
    D = np.zeros((len(ps), 10), dtype=np.float32)
    cs = [{"idx": [0] + list(range(1 + 7 * i, 8 + 7 * i)), "mean": 300.0 - i, "p50": 300.0, "p90": 330.0, "p98": 360.0 - i,
           "salary": 50000, "w": 0, "fill": False} for i in range(4)]           # every candidate shares player 0
    msgs = []
    out = select(s, ps, D, cs, Opts(n=4, rank="p98", max_exp=0.25, min_uniq=1), fill=False, log_relax=msgs.append)
    assert [c["p98"] for c in out] == [360.0, 359.0, 358.0, 357.0]                 # cap 1 alone gives 1; relaxed to fill 4
    assert msgs and "relaxing" in msgs[0]
    spread = [{**c, "idx": list(range(8 * i, 8 * i + 8))} for i, c in enumerate(cs)]
    msgs.clear()
    out = select(s, ps, D, spread, Opts(n=4, rank="p98", max_exp=0.25, min_uniq=1), fill=False, log_relax=msgs.append)
    assert len(out) == 4 and not msgs                                               # a pool that fills never relaxes

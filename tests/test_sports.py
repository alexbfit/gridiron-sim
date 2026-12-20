"""Multi-sport engine (jobs/sports): rules, the Hall slot constraints, the correlated sim, the optimizer and the
field grader - all on small synthetic slates so no archive is needed."""
import random
import sys

import numpy as np
import pytest

from conftest import JOBS

sys.path.insert(0, str(JOBS))
from sports import RULES, Opts, build, corr_matrix, sim_matrix          # noqa: E402
from sports.archive import Field                                         # noqa: E402
from sports.optimize import assign_slots, hall_constraints, solve_one    # noqa: E402

POS = {
    "NBA": ["PG/G/UTIL", "SG/G/UTIL", "SF/F/UTIL", "PF/F/UTIL", "C/UTIL", "PG/SG/G/UTIL", "SF/PF/F/UTIL", "PF/C/F/UTIL"],
    "NHL": ["C/UTIL", "W/UTIL", "D/UTIL", "G"],
    "MLB": ["P", "C", "1B", "2B", "3B", "SS", "OF", "C/1B", "2B/SS", "OF"],
    "TEN": ["X"],
}


def fake_slate(sport, teams=6, per_team=10, seed=1):
    rng = random.Random(seed)
    ps = []
    pos_list = POS[sport]
    for t in range(teams):
        team, opp = f"T{t}", f"T{t ^ 1}"
        for k in range(per_team):
            proj = rng.uniform(5, 40)
            pos = pos_list[k % len(pos_list)]
            if sport == "MLB" and k == 0:
                pos = "P"
            p = {"i": len(ps), "uuid": f"u{len(ps)}", "base": f"u{len(ps)}", "cpt": False, "name": f"P{len(ps)}",
                 "salary": int(2000 + proj * 220 + rng.uniform(-500, 500)) // 100 * 100,
                 "pos": set(pos.split("/")), "pos_str": pos, "team": team, "opp": opp, "home": t % 2 == 0,
                 "game": "@".join(sorted([team, opp])), "proj": proj,
                 "q": {25: proj * .7, 50: proj * .97, 75: proj * 1.25, 85: proj * 1.4, 95: proj * 1.65, 99: proj * 2.0},
                 "actual": proj * rng.uniform(0.3, 1.8), "own": {}, "ss_own": None, "status": "",
                 "line": str(k % 4 + 1), "order": str(k % 9 + 1), "tee": ""}
            if sport == "TEN":
                p["team"], p["opp"], p["game"] = "", f"P{len(ps) ^ 1}", ""
            ps.append(p)
    return {"sport": sport, "date": "test", "players": ps, "meta": {}, "root": ""}


def valid(sport, ps, L):
    slots = RULES[sport]["slots"]
    assert len(L) == len(slots)
    assert sum(ps[k]["salary"] for k in L) <= 50000
    # a perfect slot assignment exists
    a = assign_slots(sport, [ps[k] for k in L])
    assert a is not None and all(p is not None for _, p in a), "no slot assignment"


@pytest.mark.parametrize("sport", ["NBA", "NHL", "MLB", "TEN"])
def test_build_valid_lineups(sport):
    s = fake_slate(sport)
    ps, D = sim_matrix(s, 400, seed=3)
    assert D.shape == (len(ps), 400)
    # the draws keep SaberSim's mean
    assert np.allclose(D.mean(axis=1), [p["proj"] for p in ps], rtol=0.02, atol=0.3)
    opts = Opts(n=4, candidates=2, min_uniq=2, max_exp=0.75, seed=1,
                stacks=[5, 3] if sport == "MLB" else ([3] if sport == "NHL" else []))
    L = build(s, ps, D, opts)
    assert len(L) == 4
    for c in L:
        valid(sport, ps, c["idx"])
        if sport == "MLB":
            hitters = [ps[k] for k in c["idx"] if "P" not in ps[k]["pos"]]
            by = {}
            for p in hitters:
                by[p["team"]] = by.get(p["team"], 0) + 1
            assert max(by.values()) == 5 and sorted(by.values())[-2] >= 3      # 5-3 stack, 5-hitter cap
            for k in c["idx"]:
                if "P" in ps[k]["pos"]:
                    assert not any(h["team"] == ps[k]["opp"] for h in hitters)   # no hitter vs own pitcher
        if sport == "NHL":
            lines = {}
            for k in c["idx"]:
                if "G" not in ps[k]["pos"]:
                    key = ps[k]["team"] + "|" + ps[k]["line"]
                    lines[key] = lines.get(key, 0) + 1
            assert max(lines.values()) >= 3
        if sport == "TEN":
            names = {ps[k]["name"] for k in c["idx"]}
            assert not any(ps[k]["opp"] in names for k in c["idx"])            # never both sides of a match
    # min_uniq between lineups
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            assert len(set(L[i]["idx"]) & set(L[j]["idx"])) <= len(RULES[sport]["slots"]) - 2


def test_hall_catches_infeasible_slots():
    s = fake_slate("NBA", teams=2, per_team=8)
    ps = s["players"]
    for p in ps:
        p["pos"] = {"PG", "G", "UTIL"}        # nobody can play C
    assert any(need >= 1 and len(elig) == 0 for elig, need in hall_constraints(ps, RULES["NBA"]["slots"]))
    score = np.array([p["proj"] for p in ps])
    assert solve_one("NBA", ps, score, Opts(), [], set()) is None


def test_corr_matrix_rules():
    s = fake_slate("NHL", teams=2, per_team=8)
    ps = [p for p in s["players"] if p["proj"] > 0]
    R = corr_matrix("NHL", ps)
    assert np.allclose(R, R.T) and np.all(np.diag(R) == 1)
    f = [k for k, p in enumerate(ps) if "W" in p["pos"] or "C" in p["pos"]]
    same_line = [(a, b) for a in f for b in f if a < b and ps[a]["team"] == ps[b]["team"] and ps[a]["line"] == ps[b]["line"]]
    assert same_line and all(R[a, b] == 0.25 for a, b in same_line)
    g = [k for k, p in enumerate(ps) if "G" in p["pos"]]
    opp_f = [(a, b) for a in g for b in f if ps[a]["opp"] == ps[b]["team"]]
    assert opp_f and all(R[a, b] == -0.20 for a, b in opp_f)
    s = fake_slate("TEN", teams=1, per_team=6)
    R = corr_matrix("TEN", s["players"])
    assert R[0, 1] == -0.85 and R[0, 2] == 0


def test_field_place_and_ties(tmp_path):
    pts = np.array([100.0, 90.0, 90.0, 80.0, 70.0, 60.0], dtype=np.float32)
    np.savez(tmp_path / "field_X_2026-01-01_flagship.npz", pidx=np.zeros((6, 2), np.int16), points=pts,
             payout=np.array([50, 20, 20, 10, 0, 0], np.float32), rank=np.array([1, 2, 2, 4, 5, 6]),
             own=np.zeros(6), stack=np.zeros(6), stack_codes=np.array([]), stack2=np.array([""] * 6),
             sim_roi=np.zeros(6), sim_dupes=np.zeros(6), user=np.zeros(6))
    (tmp_path / "X").mkdir(); (tmp_path / "X" / "s").mkdir()
    import shutil
    shutil.move(tmp_path / "field_X_2026-01-01_flagship.npz", tmp_path / "X" / "s" / "field_X_2026-01-01_flagship.npz")
    slate = {"sport": "X", "date": "2026-01-01", "root": str(tmp_path),
             "meta": {"contests": {"flagship": {"fee": 5, "dk": {"maximumEntriesPerUser": 20,
                      "payout_tiers": [[1, 1, 50], [2, 3, 20], [4, 4, 10]]}}}}}
    F = Field(slate, "flagship")
    assert F.place(101)[0] == 1 and F.place(101)[1] == 50
    assert F.place(95)[0] == 2 and F.place(95)[1] == 20
    rank, prize, pct = F.place(90.0)           # ties two real entries at 90: three-way split of ranks 2-4
    assert rank == 2 and abs(prize - (20 + 20 + 10) / 3) < 1e-6
    assert F.place(0)[1] == 0 and F.place(0)[2] == 0


# ------------------------------------------------------------------ NBA live pipeline (jobs/sports/props_nba.py, nba_daily.py, fetch_dk.py)
from pathlib import Path                                                 # noqa: E402

NBA_FIX = Path(__file__).parent / "fixtures" / "nba"
NBA_DK = NBA_FIX / "DKSalaries_NBA_2026-10-21.csv"
NBA_PROPS = NBA_FIX / "props_2026-10-21.json"


def test_props_nba_star_projects_about_fifty_with_dd():
    """28 pts / 8 reb / 8 ast -> 28 + 10 + 12 = 50 plus the double-double bonus x its probability (about half the nights)."""
    from sports.props_nba import simulate_player, line_to_mean, collect_outcomes
    s = simulate_player({"pts": 28, "reb": 8, "ast": 8}, 20000, np.random.default_rng(1))
    assert 45 <= s["proj"] <= 55, s
    assert 0.3 <= s["p_dd"] <= 0.7 and 0.03 <= s["p_td"] <= 0.25
    assert s["q"][25] < s["q"][50] < s["q"][75] < s["q"][85] < s["q"][95] < s["q"][99]
    assert abs(s["q"][50] - s["proj"]) < 3            # near-symmetric at this volume
    # a 26 / 12.5 / 9.5 big is a near-certain double-double and a frequent triple-double
    big = simulate_player({"pts": 26, "reb": 12.5, "ast": 9.5, "fg3": 1, "stl": 1.5, "blk": 0.9, "tov": 3.5}, 20000, np.random.default_rng(2))
    assert big["p_dd"] > 0.7 and 0.2 < big["p_td"] < 0.55 and 56 <= big["proj"] <= 68
    # line -> mean: a fair half-point line is the median (x the small skew); a juiced Over lifts it; counts use the price-implied Poisson mean
    assert abs(line_to_mean("pts", 24.5, 0.5) - 24.5 * 1.015) < 1e-6
    assert line_to_mean("pts", 24.5, 0.58) > line_to_mean("pts", 24.5, 0.5) > line_to_mean("pts", 24.5, 0.42)
    assert 1.3 < line_to_mean("stl", 1.5, 0.45) < 1.7
    # collect_outcomes de-vigs per book and medians the points across books
    out = collect_outcomes([("A. Star", "player_points", "Over", -110, 27.5, "dk"), ("A. Star", "player_points", "Under", -110, 27.5, "dk"),
                            ("A. Star", "player_points", "Over", -120, 28.5, "fd"), ("A. Star", "player_points", "Under", 100, 28.5, "fd"),
                            ("A. Star", "player_threes", "Over", -130, 2.5, "dk"), ("A. Star", "player_threes", "Under", 105, 2.5, "dk")])
    assert set(out) == {"a star"} and 27.5 < out["a star"]["pts"] < 30 and 2.5 < out["a star"]["fg3"] < 3.3


def test_props_nba_csv_format_and_matching(tmp_path):
    from sports.props_nba import run, HEADER
    import csv
    out = tmp_path / "proj.csv"
    info = run(str(NBA_DK), str(out), date="2026-10-21", props_json=str(NBA_PROPS), sims=3000, log=lambda *a: None)
    rows = list(csv.DictReader(open(out)))
    assert list(rows[0].keys()) == HEADER
    assert info["players"] == len(rows) == 70 and info["unmatched_props"] == 0     # 10 fixture bench players have no props -> excluded
    dk_names = {r["Name"] for r in csv.DictReader(open(NBA_DK, encoding="utf-8-sig"))}
    assert all(r["name"] in dk_names for r in rows)                                   # exact DK names, builder's join is exact
    assert all(r["team"] and r["opp"] and r["team"] != r["opp"] for r in rows)
    for r in rows:
        q = [float(r[k]) for k in ("p25", "p50", "p75", "p85", "p95", "p99")]
        assert q == sorted(q) and q[0] < float(r["proj"]) < q[-1] and 0 <= float(r["p_dd"]) <= 1
    star = next(r for r in rows if r["name"] == "Nikola Jokic")
    assert star["source"] == "props_partial" and 46 <= float(star["proj"]) <= 62 and float(star["p_dd"]) > 0.35
    assert abs(float(star["pts"]) - 28) < 1.5 and abs(float(star["reb"]) - 8) < 1.5 and abs(float(star["ast"]) - 8) < 1.5
    # the slate's best player projects most; nobody is absurd
    assert 20 < max(float(r["proj"]) for r in rows) < 80 and min(float(r["proj"]) for r in rows) > 3
    # fallback rows carry proj only (shapes.json fills the curve in the builder)
    fb = tmp_path / "fb.csv"
    fb.write_text("name,proj\nTrey Booker,12.5\n")
    info = run(str(NBA_DK), str(tmp_path / "proj2.csv"), date="2026-10-21", props_json=str(NBA_PROPS), sims=500, fallback_proj=str(fb), log=lambda *a: None)
    rows = list(csv.DictReader(open(tmp_path / "proj2.csv")))
    assert info["fallback"] == 1 and any(r["name"] == "Trey Booker" and r["source"] == "fallback" and r["p50"] == "" for r in rows)


def test_props_nba_auto_fallback_and_raw_props(tmp_path, monkeypatch):
    """Players without a points prop get their ESPN last-10 DK average; the day's raw props are saved for grading."""
    import csv, json
    from sports import nba_minutes, props_nba
    from common import norm_name
    monkeypatch.setattr(nba_minutes, "recent_dk", lambda day, log=print: {norm_name("Trey Booker"): 14.2})
    monkeypatch.setattr(nba_minutes, "recent_sitters", lambda day, log=print: {})
    monkeypatch.setattr(nba_minutes, "recent_minutes", lambda day, log=print: {})
    monkeypatch.setattr(nba_minutes, "_fb_games", lambda day, log=print: {})        # no box history: keeps the last-10 value
    monkeypatch.setattr(props_nba, "from_kalshi", lambda day, log=print, games=None: ({norm_name("Nikola Jokic"): {"pts": 28.0}}, {}))
    out = tmp_path / "proj.csv"
    info = props_nba.run(str(NBA_DK), str(out), date="2026-10-21", use_odds_api=False, sims=500, log=lambda *a: None)
    rows = {r["name"]: r for r in csv.DictReader(open(out))}
    assert rows["Trey Booker"]["source"] == "fallback" and float(rows["Trey Booker"]["proj"]) == 14.2
    assert rows["Nikola Jokic"]["source"].startswith("props") and info["fallback"] == 1
    raw = json.load(open(tmp_path / "props_raw.json"))
    assert raw["date"] == "2026-10-21" and norm_name("Nikola Jokic") in raw["merged_means"]
    # --no-box-fallback equivalent: nobody without props is projected
    props_nba.run(str(NBA_DK), str(tmp_path / "p2.csv"), date="2026-10-21", use_odds_api=False, sims=500, auto_fallback=False, log=lambda *a: None)
    assert "Trey Booker" not in {r["name"] for r in csv.DictReader(open(tmp_path / "p2.csv"))}


def test_nba_trained_fallback_shrinks_cheap_bench_players(monkeypatch):
    """No-props players: the trained model replaces the last-10 average (which over-projects cheap bench players)."""
    import datetime as dt
    import pytest
    from sports import nba_minutes as nm
    g = lambda dk, mins, st=0.0, use=5.0: dict(dk=dk, minutes=mins, starter=st, use=use)
    hot = [g(22, 30, 1.0, 14)] * 7 + [g(12, 16), g(8, 12), g(6, 9)]         # role shrinking: started, now 9 minutes
    f = nm.fallback_features(hot, 3300)
    assert set(f) == set(nm.FB_FEATS)
    assert f["dk10"] == pytest.approx(18.0) and f["dk3"] == pytest.approx(26 / 3) and f["last_min"] == 9 and f["dk10max"] == 22
    assert f["st5"] == pytest.approx(0.4) and f["dkpm10"] == pytest.approx(18.0 / 24.7) and f["salary"] == 3300.0
    one = nm.fallback_features([g(10, 12)], 3000)
    assert one["dk10sd"] != one["dk10sd"] and one["dk30"] == 10                      # a single game: sd is NaN, means are that game
    steady = [g(15, 24, 0.0, 9)] * 10
    monkeypatch.setattr(nm, "recent_dk", lambda day, log=print: {"hot": 18.0, "steady": 15.0, "nosalary": 12.0, "nogames": 9.0})
    monkeypatch.setattr(nm, "recent_sitters", lambda day, log=print: {})
    monkeypatch.setattr(nm, "_fb_games", lambda day, log=print: {"hot": hot, "steady": steady, "nosalary": steady})
    out = nm.fallback_dk(dt.date(2026, 12, 7), {"hot": 3300, "steady": 4000, "nogames": 3000}, log=lambda *a: None)
    assert out["hot"] < 14.0                                # last-10 says 18; his last game was 9 minutes at $3,300
    assert abs(out["steady"] - 15.0) < 3.0                  # a stable 24-minute player stays near his average
    assert out["nosalary"] == 12.0 and out["nogames"] == 9.0    # not scoreable: the last-10 average is kept
    monkeypatch.setattr(nm, "_fb_games", lambda day, log=print: (_ for _ in ()).throw(OSError("offline")))
    assert nm.fallback_dk(dt.date(2026, 12, 7), {"hot": 3300}, log=lambda *a: None)["hot"] == 18.0     # any failure: old behaviour


def test_nba_fallback_projects_rotation_players_who_sat_the_last_game(monkeypatch):
    """A rotation player who sat his team's last game (DNP - coach's decision) gets SIT_PPLAY x the fallback, not nothing."""
    import datetime as dt
    import polars as pl
    from sports import nba_minutes as nm
    rows = []
    for i, d in enumerate(["2026-12-03", "2026-12-06", "2026-12-10", "2026-12-12"]):
        rows += [dict(d=d, team_abbreviation="CLE", athlete_display_name="Star", minutes=35.0, dk=45.0),
                 dict(d=d, team_abbreviation="CLE", athlete_display_name="Benchy", minutes=0.0 if i == 3 else 20.0, dk=0.0 if i == 3 else 18.0),
                 dict(d=d, team_abbreviation="CLE", athlete_display_name="Longout", minutes=20.0 if i == 0 else 0.0, dk=15.0 if i == 0 else 0.0)]
    monkeypatch.setattr(nm, "load_box", lambda season, log=print: pl.DataFrame(rows))
    sit = nm.recent_sitters(dt.date(2026, 12, 15), log=lambda *a: None)
    assert set(sit) == {"benchy"} and sit["benchy"] == 18.0     # Longout played only once (and not in the last 3)
    monkeypatch.setattr(nm, "_fb_games", lambda day, log=print: (_ for _ in ()).throw(OSError("offline")))
    out = nm.fallback_dk(dt.date(2026, 12, 15), {"star": 9000, "benchy": 3500}, log=lambda *a: None)
    assert out["star"] == 45.0 and out["benchy"] == round(18.0 * nm.SIT_PPLAY, 2)
    assert "benchy" not in nm.fallback_dk(dt.date(2026, 12, 15), {"star": 9000}, log=lambda *a: None)   # DK-out / no salary: none


def test_nba_dk_points_and_actuals_step(tmp_path, monkeypatch):
    import csv, datetime as dt
    from sports import nba_minutes, nba_daily
    assert nba_minutes.dk_points(dict(points=20, rebounds=10, assists=5, steals=1, blocks=1, three_point_field_goals_made=2, turnovers=3)) == 20 + 1 + 12.5 + 7.5 + 2 + 2 - 1.5 + 1.5
    assert nba_minutes.dk_points(dict(points=10, rebounds=10, assists=10)) == 10 + 12.5 + 15 + 1.5 + 3
    monkeypatch.setattr(nba_daily, "ROOT", tmp_path)
    prev = tmp_path / "data" / "sports" / "nba" / "2026-12-07"; prev.mkdir(parents=True)
    (prev / "projections.csv").write_text("name,proj\nX,1\n")
    monkeypatch.setattr(nba_minutes, "actuals", lambda d, log=print: [dict(name="X", team="MIA", minutes=30, dk=25.5)] if d == dt.date(2026, 12, 7) else [])
    done = nba_daily.step_actuals("2026-12-08", lambda *a: None)
    assert done == ["2026-12-07 (1 players)"] and list(csv.DictReader(open(prev / "actuals.csv")))[0]["dk"] == "25.5"
    assert nba_daily.step_actuals("2026-12-08", lambda *a: None) == []          # already written: not redone


def test_nba_daily_builds_twenty_valid_lineups_offline(tmp_path, monkeypatch):
    import csv
    from sports import nba_daily
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    rc = nba_daily.main(["--dk", str(NBA_DK), "--props-json", str(NBA_PROPS), "--date", "2026-10-21", "--out-dir", str(tmp_path),
                         "--seed", "3", "--sims", "600", "--props-sims", "2000", "--candidates", "2",
                         "--small-slate", "0"])     # the fixture is a small slate; this test checks the default caps
    assert rc == 0
    for f in ("DKSalaries_NBA_2026-10-21.csv", "projections.csv", "projections_info.json", "lineups.csv", "lineups.txt", "README.md"):
        assert (tmp_path / f).exists(), f
    dk = {r["ID"]: r for r in csv.DictReader(open(NBA_DK, encoding="utf-8-sig"))}
    lines = list(csv.reader(open(tmp_path / "lineups.csv")))
    assert lines[0] == ["PG", "SG", "SF", "PF", "C", "G", "F", "UTIL"]
    lineups = lines[1:]
    assert len(lineups) == 20
    count = {}
    for L in lineups:
        assert len(set(L)) == 8
        ps = [dk[i] for i in L]
        assert sum(int(p["Salary"]) for p in ps) <= 50000
        for slot, p in zip(lines[0], ps):
            assert slot in p["Roster Position"].split("/"), (slot, p["Name"], p["Roster Position"])
        assert len({p["Game Info"] for p in ps}) >= 2 and max(sum(1 for p in ps if p["TeamAbbrev"] == t) for t in {p["TeamAbbrev"] for p in ps}) <= 8
        assert max(sum(1 for p in ps if p["Game Info"] == g) for g in {p["Game Info"] for p in ps}) >= 3    # the 3-player game stack
        for i in L:
            count[i] = count.get(i, 0) + 1
    assert max(count.values()) <= 7                                                      # exposure cap .35 x 20
    for i in range(20):
        for j in range(i + 1, 20):
            assert len(set(lineups[i]) & set(lineups[j])) <= 5                            # min 3 unique
    assert "NBA 2026-10-21" in (tmp_path / "README.md").read_text()


def test_fetch_dk_nba_picks_the_plain_evening_classic_group():
    import datetime as dt
    from sports.fetch_dk import pick_main, classic_type_id
    E = lambda h, m=0, d=21: dt.datetime(2026, 10, d, h, m, tzinfo=dt.timezone(dt.timedelta(hours=-4)))
    groups = [
        {"id": 1, "contest_type": 70, "start": E(19), "games": 9, "tag": "Featured", "suffix": ""},
        {"id": 2, "contest_type": 70, "start": E(19), "games": 4, "tag": "", "suffix": "(Early Only)"},
        {"id": 3, "contest_type": 70, "start": E(22), "games": 3, "tag": "", "suffix": "(Late Night)"},
        {"id": 4, "contest_type": 70, "start": E(19), "games": 11, "tag": "", "suffix": "(Thu-Fri)"},
        {"id": 5, "contest_type": 81, "start": E(19), "games": 1, "tag": "Featured", "suffix": "(BOS @ NY)"},
        {"id": 6, "contest_type": 70, "start": E(19, d=22), "games": 12, "tag": "Featured", "suffix": ""},
    ]
    assert pick_main(groups, dt.date(2026, 10, 21), 70)["id"] == 1          # plain group beats the bigger suffixed one
    assert pick_main([g for g in groups if g["id"] != 1], dt.date(2026, 10, 21), 70)["id"] == 4   # no plain group: biggest evening classic
    assert pick_main(groups, dt.date(2026, 10, 23), 70) is None
    lobby = {"GameTypes": [{"GameTypeId": 1, "Name": "Classic", "SportId": 1}, {"GameTypeId": 70, "Name": "Classic", "SportId": 4}],
             "DraftGroups": [{"DraftGroupId": 9, "SportId": 4}]}
    assert classic_type_id("NBA", lobby) == 70
    assert classic_type_id("NBA", {"GameTypes": [{"GameTypeId": 81, "Name": "Showdown Captain Mode", "SportId": 4}], "DraftGroups": []}) == 70


# ---------- audit 12/16: aliased away teams, one failed Odds API game ----------
def _dk_rows_sas_tor():
    rows = []
    for t in ("SAS", "TOR"):
        for i in range(3):
            rows.append({"Name": f"{t} Player{i}", "ID": f"{t}{i}", "TeamAbbrev": t, "Roster Position": "PG/G/UTIL", "Position": "PG",
                         "Salary": "5000", "Game Info": "SAS@TOR 12/16/2026 07:30PM ET"})
    return rows


def test_props_nba_aliased_away_team_is_not_its_own_opponent():
    from sports import props_nba as pn
    rows, _ = pn.build_rows(_dk_rows_sas_tor(), {pn.norm_name(r["Name"]): {"pts": 15.0} for r in _dk_rows_sas_tor()}, sims=200)
    opp = {r[0]: (r[1], r[2]) for r in rows}
    assert opp["SAS Player0"] == ("SA", "TOR")          # was ("SA", "SAS"): DK's "SAS" never equalled the aliased "SA"
    assert opp["TOR Player0"] == ("TOR", "SA")


def test_read_live_keeps_both_teams_of_a_game_in_one_game(tmp_path):
    import csv as _csv
    import build_lineups_sport as bls
    dk = tmp_path / "dk.csv"
    rows = _dk_rows_sas_tor()
    with open(dk, "w", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    proj = tmp_path / "proj.csv"
    with open(proj, "w", newline="") as f:
        w = _csv.writer(f); w.writerow(["name", "team", "opp", "proj"])
        for r in rows:      # what props_nba wrote before the fix (SA's opp = itself) and after it (aliased "SA" / "TOR")
            w.writerow([r["Name"], "SA" if r["TeamAbbrev"] == "SAS" else "TOR", "SAS" if r["Name"].endswith("0") else "SA", 20])
    slate = bls.read_live("NBA", str(dk), str(proj))
    assert {p["game"] for p in slate["players"]} == {"SAS@TOR"}
    assert all(p["opp"] == ("TOR" if p["team"] == "SAS" else "SAS") for p in slate["players"])


def test_props_nba_one_failed_game_keeps_the_others(monkeypatch):
    import urllib.error
    from sports import props_nba as pn
    monkeypatch.setattr(pn, "RETRY_WAITS", (0, 0))
    monkeypatch.setattr(pn.time, "sleep", lambda s: None)
    events = [{"id": "e1", "home_team": "Toronto Raptors", "away_team": "San Antonio Spurs"},
              {"id": "e2", "home_team": "Boston Celtics", "away_team": "Washington Wizards"},
              {"id": "e3", "home_team": "Detroit Pistons", "away_team": "Phoenix Suns"}]
    calls = {"e2": 0, "e3": 0}
    def fake(path, params):
        if path == "events":
            return events, "5000", "0"
        eid = path.split("/")[1]
        if eid == "e2":                                 # always down
            calls["e2"] += 1
            raise urllib.error.HTTPError("u", 503, "down", {}, None)
        if eid == "e3":                                 # one timeout, then fine
            calls["e3"] += 1
            if calls["e3"] == 1:
                raise TimeoutError("slow")
        return ({"bookmakers": [{"key": "dk", "markets": [{"key": "player_points", "outcomes": [
            {"description": f"P {eid}", "name": "Over", "price": -110, "point": 20.5}]}]}]}, "4990", "10")
    monkeypatch.setattr(pn, "odds_api_get", fake)
    games = {frozenset(("SA", "TOR")): 1, frozenset(("WAS", "BOS")): 1, frozenset(("PHO", "DET")): 1}
    logs = []
    out, info = pn.from_odds_api("k", games, pn.MARKETS, log=logs.append)
    assert {o[0] for o in out} == {"P e1", "P e3"}      # before: the 503 on e2 raised and e1 was thrown away too
    assert info["failed"] == ["WAS@BOS"] and calls == {"e2": 3, "e3": 2}
    assert any("WARNING" in l and "WAS@BOS" in l for l in logs)


def test_props_nba_expensive_player_without_props_is_treated_as_out():
    """$6K+ with no points line on a team whose props are posted: no fallback row. Cheap players and teams with no props keep it."""
    from sports import props_nba as pn
    gi = "AAA@BBB 12/17/2026 07:00PM ET"
    mk = lambda n, t, sal, pos="PG/G/UTIL": {"Name": n, "TeamAbbrev": t, "Salary": str(sal), "Game Info": gi, "Roster Position": pos}
    dk = [mk("Star Propped", "AAA", 9000), mk("Star Noline", "AAA", 7400), mk("Bench Noline", "AAA", 3400),
          mk("Cpt Bench", "AAA", 6300, "CPT"), mk("Cpt Bench", "AAA", 4200),
          mk("Other Star", "BBB", 8000), mk("Other Bench", "BBB", 3200)]
    fb = {pn.norm_name(r["Name"]): 18.0 for r in dk}
    rows, st = pn.build_rows(dk, {pn.norm_name("Star Propped"): {"pts": 24.0}}, sims=200, fallback=fb)
    names = [r[0] for r in rows]
    assert "Star Noline" not in names and st["no_props_dropped"] == ["Star Noline"]
    assert "Bench Noline" in names and names.count("Cpt Bench") == 2          # cheap, and a 1.5x captain row of a $4.2K player
    assert "Other Star" in names and "Other Bench" in names                    # BBB has no props posted: fallback kept
    assert st["fallback"] == 5


def test_props_nba_regular_without_props_is_treated_as_out():
    """A cheap no-props player who averages 26+ recent minutes on a propped team is out (Hachimura 12/17); a bench player,
    a team with no props posted, and a keep_no_props starter keep the fallback."""
    from sports import props_nba as pn
    gi = "AAA@BBB 12/17/2026 07:00PM ET"
    mk = lambda n, t, sal: {"Name": n, "TeamAbbrev": t, "Salary": str(sal), "Game Info": gi, "Roster Position": "SF/F/UTIL"}
    dk = [mk("Star Propped", "AAA", 9000), mk("Regular Noline", "AAA", 5500), mk("Bench Noline", "AAA", 3600),
          mk("Kept Regular", "AAA", 4700), mk("Other Regular", "BBB", 5000)]
    fb = {pn.norm_name(r["Name"]): 20.0 for r in dk}
    mins = {pn.norm_name("Regular Noline"): 30.4, pn.norm_name("Bench Noline"): 18.0, pn.norm_name("Kept Regular"): 27.0,
            pn.norm_name("Other Regular"): 31.0}
    rows, st = pn.build_rows(dk, {pn.norm_name("Star Propped"): {"pts": 24.0}}, sims=200, fallback=fb,
                             keep_no_props={pn.norm_name("Kept Regular")}, minutes=mins)
    names = [r[0] for r in rows]
    assert st["no_props_dropped"] == ["Regular Noline"] and "Regular Noline" not in names
    assert {"Bench Noline", "Kept Regular", "Other Regular"} <= set(names)
    rows, st = pn.build_rows(dk, {pn.norm_name("Star Propped"): {"pts": 24.0}}, sims=200, fallback=fb)   # no minutes: old rule only
    assert not st["no_props_dropped"]


def test_props_nba_loose_name_match_needs_agreeing_first_names():
    # Kalshi lists every game of the day, so props for a player who is not in the DK file must not land on a DK player
    # who merely shares his initial and last name (Aaron -> Andrew Wiggins, Keyonte -> Kyshawn George, 12/12-12/16).
    from sports import props_nba
    dk = [{"Name": "Andrew Wiggins"}, {"Name": "Alexandre Sarr"}, {"Name": "Amen Thompson"}, {"Name": "Herbert Jones"},
          {"Name": "P.J. Washington"}]
    means = {"amen thompson": {"pts": 16.0}, "ausar thompson": {"pts": 13.4}, "aaron wiggins": {"pts": 15.7},
             "alex sarr": {"pts": 14.0}, "herb jones": {"pts": 9.0}, "pj washington": {"pts": 12.0}}
    got = props_nba.match_players(dk, means)
    assert 0 not in got                                  # Aaron's line does not go to Andrew
    assert got[1]["pts"] == 14.0                         # Alex = Alexandre
    assert got[2]["pts"] == 16.0                         # his own line, never overwritten by Ausar's
    assert got[3]["pts"] == 9.0 and got[4]["pts"] == 12.0
    # two different props names that both loosely fit one DK player: take neither
    assert props_nba.match_players([{"Name": "Alexandre Sarr"}], {"alex sarr": {"pts": 1.0}, "al sarr": {"pts": 2.0}}) == {}

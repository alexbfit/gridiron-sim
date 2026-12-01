"""The matchup board (jobs/matchups.py) on small hand-built tables: signs, schedule adjustment, who counts as missing."""
import json
from pathlib import Path

import polars as pl
import pytest

import matchups as mu
from conftest import ROOT

TEAMS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]


def pbp_rows(week, off, de, pass_epa, rush_epa, n=20):
    rows = []
    for i in range(n):
        rows.append({"week": week, "season_type": "REG", "posteam": off, "defteam": de, "pass": 1, "rush": 0, "epa": pass_epa,
                     "yards_gained": 25 if pass_epa > 0.2 and i % 4 == 0 else 6, "sack": 1 if (off == "FFF" and i % 4 == 0) else 0, "qb_hit": 0})
        rows.append({"week": week, "season_type": "REG", "posteam": off, "defteam": de, "pass": 0, "rush": 1, "epa": rush_epa,
                     "yards_gained": 4, "sack": 0, "qb_hit": 0})
    return rows


@pytest.fixture
def data():
    """Four weeks, round robin-ish. AAA throws well on everyone; BBB's defense is the one everyone throws on."""
    sched = {1: [("AAA", "BBB"), ("CCC", "DDD"), ("EEE", "FFF")], 2: [("AAA", "CCC"), ("BBB", "EEE"), ("DDD", "FFF")],
             3: [("AAA", "DDD"), ("BBB", "FFF"), ("CCC", "EEE")], 4: [("AAA", "EEE"), ("BBB", "CCC"), ("DDD", "FFF")]}
    pbp, stats, snaps, pfr = [], [], [], []
    for wk, games in sched.items():
        for a, b in games:
            for off, de in ((a, b), (b, a)):
                pe = (0.30 if off == "AAA" else 0.0) + (0.25 if de == "BBB" else 0.0)
                pbp += pbp_rows(wk, off, de, pe, -0.05)
                wr = 30 + (12 if de == "BBB" else 0) + (10 if off == "AAA" else 0)            # receivers' yards-driven points
                stats.append({"week": wk, "season_type": "REG", "team": off, "opponent_team": de, "position": "WR", "player_display_name": f"{off} WR",
                              "receptions": 10, "receiving_yards": (wr - 10) * 10, "receiving_tds": 0, "passing_yards": 0, "passing_tds": 0,
                              "rushing_yards": 0, "rushing_tds": 0})
            for t in (a, b):
                for name, pos, pct in ((f"{t} Corner", "CB", 0.95), (f"{t} Safety", "S", 0.9), (f"{t} Backer", "LB", 0.85), (f"{t} Sub", "CB", 0.2),
                                       (f"{t} Tackle", "T", 1.0)):
                    if name == "BBB Corner" and wk == 4:
                        continue                                                             # he missed the last game
                    snaps.append({"week": wk, "game_type": "REG", "team": t, "player": name, "position": pos, "pfr_player_id": name,
                                  "defense_snaps": 0 if pos == "T" else 60 * pct, "defense_pct": 0.0 if pos == "T" else pct,
                                  "offense_snaps": 60 if pos == "T" else 0, "offense_pct": 1.0 if pos == "T" else 0.0})
                pfr.append({"week": wk, "game_type": "REG", "team": t, "pfr_player_id": f"{t} Corner", "pfr_player_name": f"{t} Corner",
                            "def_targets": 6, "def_completions_allowed": 5 if t == "BBB" else 2, "def_yards_allowed": 90 if t == "BBB" else 15,
                            "def_receiving_td_allowed": 1 if t == "BBB" else 0, "def_ints": 0, "def_pressures": 2})
    inj = [{"week": 5, "team": "CCC", "full_name": "CCC Safety", "report_status": "Out", "report_primary_injury": "Knee"},
           {"week": 5, "team": "DDD", "full_name": "DDD Backer", "report_status": "Questionable", "report_primary_injury": "Ankle"},
           {"week": 5, "team": "EEE", "full_name": "EEE Sub", "report_status": "Out", "report_primary_injury": "Toe"}]
    return {"pbp": pl.DataFrame(pbp), "stats": pl.DataFrame(stats), "snaps": pl.DataFrame(snaps), "pfr_def": pl.DataFrame(pfr),
            "pfr_pass": pl.DataFrame(), "injuries": pl.DataFrame(inj)}


GAMES = [{"home_team": "BBB", "away_team": "AAA", "gameday": "2026-10-11", "gametime": "13:00", "spread_line": -3.0, "total_line": 47.5},
         {"home_team": "CCC", "away_team": "DDD", "gameday": "2026-10-11", "gametime": "13:00", "spread_line": 1.0, "total_line": 41.0}]
PLAYERS = [{"team": "AAA", "position": "QB", "player_name": "A Passer", "mean": 20.0, "salary": 7000},
           {"team": "AAA", "position": "WR", "player_name": "A One", "mean": 15.0, "salary": 6500},
           {"team": "AAA", "position": "WR", "player_name": "A Two", "mean": 9.0, "salary": 4500},
           {"team": "AAA", "position": "WR", "player_name": "A Three", "mean": 4.0, "salary": 3000},
           {"team": "AAA", "position": "RB", "player_name": "A Back", "mean": 12.0, "salary": 5800}]


def test_best_spot_is_the_strong_passing_offense_against_the_soft_pass_defense(data):
    b = mu.build_board(data, 2026, 5, GAMES, PLAYERS)
    top = b["spots"][0]
    assert (top["off"], top["def"], top["kind"]) == ("AAA", "BBB", "pass")
    assert top["parts"]["offense"] > 1 and top["parts"]["defense"] > 1, "both parts are signed so that positive favours the offense"
    assert [p["name"] for p in top["players"]] == ["A Passer", "A One", "A Two"]
    side = next(s for g in b["games"] for s in g["sides"] if s["off"] == "BBB")
    assert side["pass"]["edge"] < 0, "BBB throwing on AAA is the other end of the board"


def test_position_points_are_measured_against_each_offenses_own_average(data):
    allowed = mu.position_allowed(data["stats"], 5)
    # BBB gives every opponent 12 more than that opponent scores elsewhere, whoever it plays. Raw points would also
    # punish the teams that happened to face AAA.
    assert allowed["BBB"]["WR"]["adj"] == pytest.approx(12.0, abs=0.01)
    assert abs(allowed["EEE"]["WR"]["adj"]) < 4.1 and allowed["EEE"]["WR"]["raw"] > 30


def test_missing_regulars(data):
    b = mu.build_board(data, 2026, 5, GAMES, PLAYERS)
    aaa = next(s for g in b["games"] for s in g["sides"] if s["off"] == "AAA")
    names = {p["name"]: p for p in aaa["def_out"]}
    assert names["BBB Corner"]["status"] == "missed last game" and names["BBB Corner"]["out"] is True
    ddd = next(s for g in b["games"] for s in g["sides"] if s["off"] == "DDD")       # DDD offense faces CCC
    assert {p["name"]: p["status"] for p in ddd["def_out"]} == {"CCC Safety": "Out"}
    ccc = next(s for g in b["games"] for s in g["sides"] if s["off"] == "CCC")       # questionable is shown, not counted
    assert [(p["name"], p["out"]) for p in ccc["def_out"]] == [("DDD Backer", False)] and ccc["n_out"]["front"] == 0
    assert b["injury_report_posted"] is True
    spot = next(s for s in b["spots"] if s["off"] == "AAA" and s["kind"] == "pass")
    assert any(p["name"] == "BBB Corner" and p["unit"] == "defense" and p["team"] == "BBB" for p in spot["missing"])
    without = mu.build_board({**data, "snaps": pl.DataFrame()}, 2026, 5, GAMES, PLAYERS)
    assert next(s for s in without["spots"] if s["off"] == "AAA" and s["kind"] == "pass")["score"] == pytest.approx(spot["score"] - mu.PERSONNEL_BUMP, abs=0.01)


def test_a_bench_player_on_the_report_is_not_a_missing_regular(data):
    b = mu.build_board(data, 2026, 5, [{"home_team": "EEE", "away_team": "FFF"}], None)
    assert all(p["name"] != "EEE Sub" for s in b["games"][0]["sides"] for p in s["def_out"])


def test_only_games_before_the_week_count(data):
    early = mu.unit_stats(data["pbp"], 3)
    assert early["AAA"]["off_games"] == 2
    b = mu.build_board(data, 2026, 3, GAMES, None)
    assert all(not s["rated"] for g in b["games"] for s in g["sides"]), "two games is too few to rate anyone"


def test_coverage_table_puts_the_weakest_defender_first(data):
    c = mu.coverage(data["pfr_def"], data["snaps"], 5)
    assert c["BBB"][0]["name"] == "BBB Corner" and c["BBB"][0]["pos"] == "CB" and c["BBB"][0]["rating"] > c["AAA"][0]["rating"]
    assert mu.passer_rating(0, 0, 0, 0, 0) is None and mu.passer_rating(20, 20, 400, 4, 0) == 158.3


def test_board_survives_missing_tables(data):
    empty = {k: pl.DataFrame() for k in data}
    b = mu.build_board(empty, 2026, 5, GAMES, PLAYERS)
    assert b["spots"] == [] and len(b["games"]) == 2
    json.dumps(mu.build_board(data, 2026, 5, GAMES, PLAYERS))                      # everything in the board is plain JSON


def test_page_is_owner_only_and_the_workflows_publish_the_board():
    shell = (ROOT / "web" / "assets" / "shell.js").read_text()
    owner = shell[shell.index("const OWNER_PAGES"):].split("\n", 1)[0]
    assert '"matchups.html"' in owner, "the board is untested signal: owner only"
    assert (ROOT / "web" / "matchups.html").exists() and "data/matchups.json" in (ROOT / "web" / "matchups.js").read_text()
    for wf in ("gameday-refresh.yml", "nightly-ingest.yml"):
        text = (ROOT / ".github" / "workflows" / wf).read_text()
        assert "jobs/matchups.py --latest --out web/data/matchups.json" in text and "web/data/matchups.json" in text.split("git add", 1)[1], wf

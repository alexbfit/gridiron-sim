"""Projection input guardrails: Kalshi slate filter, NFL props team check, NBA props guard, build guards, snapshots."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from conftest import JOBS

sys.path.insert(0, str(JOBS))
NBA_FIX = Path(__file__).resolve().parent / "fixtures" / "nba"
NBA_DK = NBA_FIX / "DKSalaries_NBA_2026-10-21.csv"
NBA_PROPS = NBA_FIX / "props_2026-10-21.json"


def mk(ev, player_seg, title, strike, bid=0.45, ask=0.55):
    return {"event_ticker": ev, "ticker": f"{ev}-{player_seg}-{int(strike + 0.5)}", "title": title,
            "floor_strike": strike, "yes_bid_dollars": bid, "yes_ask_dollars": ask}


def test_ticker_teams_reads_event_and_player_team():
    import kalshi
    assert kalshi.ticker_teams(mk("KXNBAPTS-26DEC16LALMIN", "LALLDONCIC77", "Luka Doncic: 30+ points", 29.5), "NBA") == ("LAL", frozenset({"LAL", "MIN"}))
    assert kalshi.ticker_teams(mk("KXNBAPTS-26DEC16NYKNOP", "NOPZWILLIAMSON1", "x: 20+", 19.5), "NBA") == ("NO", frozenset({"NY", "NO"}))
    assert kalshi.ticker_teams(mk("KXNFLTD-26DEC20JACHOU", "JACTLAWRENCE16", "x: 1+", 0.5), "NFL") == ("JAX", frozenset({"JAX", "HOU"}))
    assert kalshi.ticker_teams(mk("KXNFLTD-26DEC20NOTB", "TBMEVANS13", "x: 1+", 0.5), "NFL") == ("TB", frozenset({"NO", "TB"}))
    assert kalshi.ticker_teams({"event_ticker": "garbage", "ticker": "x"}, "NBA") == (None, None)


def test_nba_kalshi_drops_off_slate_games(monkeypatch):
    """Kalshi lists every game of the day; only the slate's games may feed projections (12/16 Wiggins bug)."""
    import datetime as dt
    import kalshi
    from sports import props_nba
    ladder = lambda ev, seg, name: [mk(ev, seg, f"{name}: {k}+ points", k - 0.5, *(lambda p: (p - .02, p + .02))(max(.03, min(.97, 1 - k / 30)))) for k in (10, 15, 20, 25)]
    mkts = ladder("KXNBAPTS-26OCT21BOSNYK", "BOSAKENNARD1", "Austin Kennard") + ladder("KXNBAPTS-26OCT21OKCMIA", "OKCAWIGGINS21", "Aaron Wiggins")
    monkeypatch.setattr(kalshi, "fetch_series", lambda s: mkts if s == "KXNBAPTS" else [])
    dk = list(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")))
    out, _ = props_nba.from_kalshi(dt.date(2026, 10, 21), log=lambda *a: None, games=props_nba.dk_games(dk))
    assert "austin kennard" in out and "aaron wiggins" not in out
    assert props_nba.from_kalshi.teams["austin kennard"] == "BOS"


def test_nfl_props_line_needs_the_right_team():
    import props
    a = {"site_player_id": "1", "team": "SEA", "player_name": "Mike Williams"}
    b = {"site_player_id": "2", "team": "NYJ", "player_name": "Mike Williams"}
    assert props.pick_candidate("mike williams", [a, b], {"SEA", "LA"}, None)[0] is a
    c, why = props.pick_candidate("mike williams", [a, b], None, None)
    assert c is None and "can't tell" in why                          # used to be cands[0]
    c, why = props.pick_candidate("mike williams", [a], {"NYJ", "MIA"}, None)
    assert c is None                                                  # line from another game
    assert props.pick_candidate("x", [{"site_player_id": "3", "team": "JAX"}], {"JAX", "HOU"}, "JAC")[0]["site_player_id"] == "3"
    assert props.pick_candidate("x", [{"site_player_id": "3", "team": "LA"}], None, "LAR")[0]["site_player_id"] == "3"
    assert props.pick_candidate("x", [a], {"SEA", "LA"}, "NYJ")[0] is None


def _proj(name, team, pts, proj=30.0, source="props_nba", salary="6000"):
    return {"name": name, "team": team, "proj": str(proj), "pts": str(pts), "source": source, "salary": salary}


def test_guard_blocks_a_player_carrying_another_players_line():
    """The 12/14 shape: DK Andrew Wiggins carried Aaron Wiggins' points."""
    from sports import proj_guard
    dk = [{"Name": "Andrew Wiggins", "ID": "1", "TeamAbbrev": "MIA", "Salary": "5000", "Roster Position": "SF/F/UTIL"}]
    means = {"andrew wiggins": {"pts": 8.08}, "aaron wiggins": {"pts": 17.25}}
    rep = proj_guard.check_props(dk, [_proj("Andrew Wiggins", "MIA", 17.25)], means)
    assert rep.blocked and rep.block[0]["code"] == "props_mismatch" and "aaron wiggins" in rep.block[0]["msg"]
    ok = proj_guard.check_props(dk, [_proj("Andrew Wiggins", "MIA", 8.08, proj=20)], means)
    assert not ok.blocked


def test_guard_quarantines_wrong_team_and_shared_lines():
    from sports import proj_guard
    dk = [{"Name": "Ausar Thompson", "ID": "1", "TeamAbbrev": "DET", "Salary": "5000"},
          {"Name": "Jalen Smith", "ID": "2", "TeamAbbrev": "CHI", "Salary": "4000"},
          {"Name": "Jalen Smith", "ID": "3", "TeamAbbrev": "PHO", "Salary": "3500"}]
    means = {"ausar thompson": {"pts": 12.0}, "jalen smith": {"pts": 9.0}}
    rep = proj_guard.check_props(dk, [_proj("Ausar Thompson", "DET", 12.0), _proj("Jalen Smith", "CHI", 9.0)], means,
                                 kalshi=means, kalshi_teams={"ausar thompson": "HOU"})
    codes = {q["code"] for q in rep.quarantine}
    assert rep.quarantine_keys == {"ausar thompson", "jalen smith"} and {"kalshi_team", "dk_same_name"} <= codes


def test_guard_flags_last10_and_value_outliers():
    from sports import proj_guard
    dk = [{"Name": "Victor Wembanyama", "ID": "1", "TeamAbbrev": "SA", "Salary": "11000"}]
    rep = proj_guard.check_props(dk, [_proj("Victor Wembanyama", "SA", "", proj=17.0, source="fallback", salary="11000")], {},
                                 l10={"victor wembanyama": 65.8})
    assert {f["code"] for f in rep.flags} == {"vs_last10", "value_low"} and not rep.blocked


def test_build_guard_blocks_projection_not_on_slate(tmp_path):
    from sports import proj_guard
    dk = list(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")))
    proj = [{"name": dk[0]["Name"], "team": dk[0]["TeamAbbrev"], "proj": "40"}, {"name": "Andrew Wiggins", "team": "MIA", "proj": "30"}]
    rep = proj_guard.check_build(dk, proj)
    assert rep.blocked and rep.block[0]["code"] == "not_on_slate"
    proj[1] = {"name": dk[1]["Name"], "team": "OKC", "proj": "30"}
    assert proj_guard.check_build(dk, proj).block[0]["code"] == "team_mismatch"


def test_props_nba_quarantines_then_writes_guard_and_replays(tmp_path, monkeypatch):
    """A Kalshi line whose ticker puts it on another team is dropped (player falls back), the report is written,
    props_raw.json holds everything, and --replay rebuilds the same projections offline."""
    from common import norm_name
    from sports import nba_minutes, props_nba
    dk = list(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")))
    star, other = dk[0], dk[1]
    def fake_kalshi(day, log=print, games=None):
        props_nba.from_kalshi.teams = {norm_name(star["Name"]): star["TeamAbbrev"], norm_name(other["Name"]): "OKC"}
        return {norm_name(star["Name"]): {"pts": 28.0}, norm_name(other["Name"]): {"pts": 22.0}}, {}
    monkeypatch.setattr(props_nba, "from_kalshi", fake_kalshi)
    monkeypatch.setattr(nba_minutes, "recent_dk", lambda day, log=print, last=10: {})
    monkeypatch.setattr(nba_minutes, "recent_sitters", lambda day, log=print: {})
    monkeypatch.setattr(nba_minutes, "recent_minutes", lambda day, log=print, last=10: {norm_name(star["Name"]): 34.0})
    monkeypatch.setattr(nba_minutes, "_fb_games", lambda day, log=print: {})
    out = tmp_path / "projections.csv"
    info = props_nba.run(str(NBA_DK), str(out), date="2026-10-21", use_odds_api=False, sims=500, seed=5, log=lambda *a: None)
    rows = {r["name"]: r for r in csv.DictReader(open(out))}
    assert rows[star["Name"]]["source"].startswith("props")
    assert not rows.get(other["Name"], {}).get("source", "").startswith("props")      # quarantined
    g = json.load(open(tmp_path / "guard.json"))
    assert info["guard"]["quarantined"] == 1 and g["quarantine"][0]["code"] == "kalshi_team"
    raw = json.load(open(tmp_path / "props_raw.json"))
    assert raw["quarantined"] == [norm_name(other["Name"])] and raw["seed"] == 5 and raw["minutes"]
    out2 = tmp_path / "replay" / "projections.csv"
    out2.parent.mkdir()
    props_nba.run(str(NBA_DK), str(out2), replay=str(tmp_path / "props_raw.json"), log=lambda *a: None)
    assert list(csv.reader(open(out))) == list(csv.reader(open(out2)))


def test_props_nba_blocked_run_writes_no_projections(tmp_path, monkeypatch):
    from sports import props_nba, proj_guard
    real = proj_guard.check_props
    def broken(*a, **k):
        rep = real(*a, **k)
        rep.add("block", "test", "forced")
        return rep
    monkeypatch.setattr(proj_guard, "check_props", broken)
    out = tmp_path / "projections.csv"
    with pytest.raises(proj_guard.GuardBlocked):
        props_nba.run(str(NBA_DK), str(out), date="2026-10-21", props_json=str(NBA_PROPS), sims=300, log=lambda *a: None)
    assert not out.exists()
    with pytest.raises(SystemExit) as e:
        props_nba.main(["--dk", str(NBA_DK), "--out", str(out), "--date", "2026-10-21", "--props-json", str(NBA_PROPS), "--sims", "300"])
    assert e.value.code == 4 and not out.exists() and (tmp_path / "projections_BLOCKED.csv").exists()
    assert json.load(open(tmp_path / "guard.json"))["blocked"]
    props_nba.run(str(NBA_DK), str(out), date="2026-10-21", props_json=str(NBA_PROPS), sims=300, log=lambda *a: None, allow_guard=True)
    assert out.exists()


def test_builder_snapshot_replays_the_same_lineups(tmp_path):
    import build_lineups_sport as B
    from sports import props_nba
    proj = tmp_path / "projections.csv"
    props_nba.run(str(NBA_DK), str(proj), date="2026-10-21", props_json=str(NBA_PROPS), sims=500, log=lambda *a: None)
    args = ["--sport", "NBA", "--dk", str(NBA_DK), "--proj", str(proj), "--n", "3", "--sims", "300", "--candidates", "1",
            "--out", str(tmp_path / "lineups.csv")]
    B.main(args)                                                       # no --seed: one is picked and recorded
    snaps = list((tmp_path / "builds").iterdir())
    assert len(snaps) == 1 and (snaps[0] / "build.json").exists() and (snaps[0] / "props_raw.json").exists()
    assert json.load(open(snaps[0] / "build.json"))["args"]["seed"]
    B.main(["--replay", str(snaps[0]), "--out", str(tmp_path / "again.csv")])
    assert open(tmp_path / "lineups.csv").read() == open(tmp_path / "again.csv").read()
    assert (tmp_path / "guard_build.md").exists()


def test_builder_stops_on_a_blocked_projection_file(tmp_path):
    import build_lineups_sport as B
    dk = list(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")))
    proj = tmp_path / "projections.csv"
    with open(proj, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["name", "team", "proj"])
        for r in dk:
            w.writerow([r["Name"], r["TeamAbbrev"], 20])
        w.writerow(["Somebody Else", "BOS", 50])
    with pytest.raises(SystemExit) as e:
        B.main(["--sport", "NBA", "--dk", str(NBA_DK), "--proj", str(proj), "--n", "2", "--sims", "200", "--no-snapshot"])
    assert e.value.code == 4


def test_nfl_board_guard():
    import board_guard
    rows = [{"site_player_id": "1", "player_name": "A", "team": "SEA", "opponent": "LA", "position": "WR", "salary": 7000, "mean": 15.0,
             "props": 15.5, "props_src": ["odds"]},
            {"site_player_id": "2", "player_name": "B", "team": "SEA", "opponent": "LA", "position": "WR", "salary": 3000, "mean": 3.0,
             "props": 11.0, "props_src": ["odds"]},
            {"site_player_id": "3", "player_name": "C", "team": "SEA", "opponent": "LA", "position": "QB", "salary": 7000, "mean": 1.0,
             "props": None, "props_src": None}]
    rep = board_guard.check_board(rows, {"1": np.zeros(3), "2": np.zeros(3), "3": np.zeros(3)})
    assert not rep.blocked and {"props_vs_sim", "starter_zero"} <= {f["code"] for f in rep.flags}
    rep = board_guard.check_board(rows + [dict(rows[0])], None)
    assert rep.blocked and rep.block[0]["code"] == "dup_player"


def test_guard_allows_loose_names_and_averaged_sources():
    """Alex Sarr <- 'alex sarr' and a book+Kalshi average are legit: the row's points equal the merged line."""
    from sports import props_nba, proj_guard
    dk = [{"Name": "Alexandre Sarr", "ID": "1", "TeamAbbrev": "WAS", "Salary": "7000", "Roster Position": "C/UTIL",
           "Game Info": "WAS@NY 12/12/2026 07:00PM ET"},
          {"Name": "Jalen Brunson", "ID": "2", "TeamAbbrev": "NY", "Salary": "9000", "Roster Position": "PG/G/UTIL",
           "Game Info": "WAS@NY 12/12/2026 07:00PM ET"}]
    book = {"alex sarr": {"pts": 16.0, "reb": 8.0}, "jalen brunson": {"pts": 27.0}}
    kal = {"jalen brunson": {"pts": 28.0}}
    means = props_nba.merge_sources(book, kal)
    rows, _ = props_nba.build_rows(dk, means, 300, 1, None)
    rep = proj_guard.check_props(dk, proj_guard.rows_to_dicts(props_nba.HEADER, rows), means, book, kal,
                                 {"jalen brunson": "NY"}, {"alex sarr": ["WAS", "NY"], "jalen brunson": ["WAS", "NY"]})
    assert not rep.blocked and not rep.quarantine
    assert [f["code"] for f in rep.flags if f["code"] == "loose_match"] == ["loose_match"]

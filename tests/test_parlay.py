"""Parlay of the week: leg selection, pricing and grading (offline, hand-built Odds API / nflverse rows)."""
import datetime as dt

import parlay as pl

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


def ev(i, away, home, when="2026-12-20T18:00:00Z", spread=None, props=None):
    mk = []
    if spread is not None:   # away +spread
        mk.append({"key": "spreads", "outcomes": [{"name": away, "point": spread, "price": -110},
                                                   {"name": home, "point": -spread, "price": -110}]})
    for key, player, point, price in props or []:
        mk.append({"key": key, "outcomes": [{"name": "Under", "description": player, "point": point, "price": price},
                                             {"name": "Over", "description": player, "point": point, "price": -110}]})
    return {"id": str(i), "commence_time": when, "home_team": home, "away_team": away,
            "bookmakers": [{"key": "draftkings", "markets": mk}]}


def test_road_division_dogs_only():
    events = [ev(1, "Atlanta Falcons", "Tampa Bay Buccaneers", spread=3.5),      # road div dog: yes
              ev(2, "Atlanta Falcons", "Washington Commanders", spread=6.5),     # not a division game
              ev(3, "Los Angeles Rams", "Seattle Seahawks", spread=-2.5),        # road favourite
              ev(4, "Dallas Cowboys", "New York Giants", spread=1.5, when="2026-12-20T11:00:00Z")]  # already started
    legs = pl.spread_legs(events, NOW)
    assert [l["pick"] for l in legs] == ["ATL +3.5"]
    assert legs[0]["game"] == "ATL@TB"


def test_prop_tiers_band_and_qb_detection():
    e = ev(5, "Buffalo Bills", "Kansas City Chiefs", props=[
        ("player_pass_attempts", "Josh Allen", 33.5, -115),
        ("player_rush_attempts", "Josh Allen", 7.5, -120),       # QB rush attempts: not a candidate
        ("player_rush_attempts", "James Cook", 15.5, -125),
        ("player_rush_attempts", "Isiah Pacheco", 12.5, -150),   # too much juice
    ])
    legs = pl.prop_legs(e)
    got = {(l["player"], l["market"], l["tier"]) for l in legs}
    assert got == {("Josh Allen", "player_pass_attempts", 2), ("James Cook", "player_rush_attempts", 1)}


def test_choose_one_leg_per_game_spreads_first():
    spreads = [{"kind": "spread", "game": "ATL@TB", "price": -110, "kickoff": "a"}]
    props = [{"kind": "prop", "game": "ATL@TB", "tier": 2, "price": 100, "kickoff": "a"},   # same game: skipped
             {"kind": "prop", "game": "BUF@KC", "tier": 1, "price": -105, "kickoff": "a"},
             {"kind": "prop", "game": "BUF@KC", "tier": 2, "price": -120, "kickoff": "a"},
             {"kind": "prop", "game": "MIA@NYJ", "tier": 2, "price": -110, "kickoff": "a"},
             {"kind": "prop", "game": "DEN@LV", "tier": 1, "price": -115, "kickoff": "a"},
             {"kind": "prop", "game": "CHI@GB", "tier": 1, "price": -130, "kickoff": "a"}]
    legs = pl.choose(spreads, props)
    assert [(l["game"], l["price"]) for l in legs] == [("ATL@TB", -110), ("MIA@NYJ", -110), ("BUF@KC", -120), ("DEN@LV", -115)]
    assert all("tier" not in l for l in legs)


def test_price_parlay_drops_pushes():
    legs = [{"price": -110}, {"price": -110}, {"price": 100, "result": "push"}, {"price": -110}]
    p = pl.price_parlay(legs)
    assert abs(p["decimal"] - (210 / 110) ** 3) < 1e-3
    assert p["american"] == 596


def test_grade_spread_and_props():
    entry = {"season": 2026, "week": 15, "status": "open", "legs": [
        {"kind": "spread", "game": "ATL@TB", "line": 3.5, "price": -110, "pick": "ATL +3.5", "result": None},
        {"kind": "prop", "game": "BUF@KC", "player": "Josh Allen", "market": "player_pass_attempts", "line": 33.5, "price": -115, "pick": "x", "result": None},
        {"kind": "prop", "game": "BUF@KC", "player": "James Cook", "market": "player_rush_attempts", "line": 15.5, "price": -125, "pick": "y", "result": None},
        {"kind": "prop", "game": "BUF@KC", "player": "Ray Davis", "market": "player_rush_attempts", "line": 5.5, "price": -110, "pick": "z", "result": None},
    ]}
    games = [{"season": "2026", "week": "15", "home_team": "TB", "away_team": "ATL", "home_score": "24", "away_score": "21", "result": "3", "gameday": "2026-12-20"},
             {"season": "2026", "week": "15", "home_team": "KC", "away_team": "BUF", "home_score": "20", "away_score": "17", "result": "3", "gameday": "2026-12-20"}]
    stats = [{"season_type": "REG", "week": "15", "team": "BUF", "player_display_name": "Josh Allen", "attempts": "30", "carries": "6"},
             {"season_type": "REG", "week": "15", "team": "BUF", "player_display_name": "James Cook", "attempts": "0", "carries": "18"}]
    assert pl.grade_legs(entry, games, stats)
    assert [l["result"] for l in entry["legs"]] == ["win", "win", "loss", "void"]
    assert entry["status"] == "lost"


def test_grade_waits_for_final_games():
    entry = {"season": 2026, "week": 16, "status": "open", "legs": [
        {"kind": "spread", "game": "ATL@TB", "line": 3.5, "price": -110, "pick": "ATL +3.5", "result": None}]}
    games = [{"season": "2026", "week": "16", "home_team": "TB", "away_team": "ATL", "home_score": "", "away_score": "", "result": "", "gameday": "2026-12-27"}]
    assert not pl.grade_legs(entry, games, [])
    assert entry["status"] == "open"

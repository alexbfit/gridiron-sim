"""jobs/results.py: a slate is scored only once every team's player stats are in, and one scored too early is redone."""
import results

SID, KEY = "s1", "DK-2026-14-main"
GAMES = [{"game_id": "g1", "season": 2026, "week": 14, "home_team": "BUF", "away_team": "MIA", "home_score": 24, "away_score": 17},
         {"game_id": "g2", "season": 2026, "week": 14, "home_team": "SEA", "away_team": "NYG", "home_score": 30, "away_score": 10}]


def _stat(pid, team, pts):
    return {"player_id": pid, "team": team, "season": 2026, "week": 14, "season_type": "REG",
            "dk_points": pts, "attempts": 0, "carries": 1, "targets": 5}


EARLY = [_stat("p1", "BUF", 20.0), _stat("p2", "MIA", 11.0)]
LATE = [_stat("p3", "SEA", 45.1), _stat("p4", "NYG", 6.0)]


def _setup(db, stats, monkeypatch):
    sal = [{"slate_id": SID, "site_player_id": f"d{i}", "player_id": f"p{i}", "player_name": f"P{i}", "position": "WR",
            "team": t, "salary": 5000} for i, t in enumerate(("BUF", "MIA", "SEA", "NYG"), 1)]
    db.tables.update({
        "slates": [{"slate_id": SID, "slate_key": KEY, "site": "DK", "season": 2026, "week": 14, "game_ids": ["g1", "g2"]}],
        "games": GAMES, "slate_salaries": sal, "player_game_stats": list(stats), "slate_ownership": [], "slate_results": [],
        "slate_projections": [{"slate_id": SID, "site_player_id": s["site_player_id"], "method": "sim", "mean": 12, "floor": 4,
                               "median": 11, "ceiling": 22} for s in sal],
        "slate_lineups": [{"slate_id": SID, "source": "claude", "contest": "gpp", "idx": 1, "player_ids": ["d1", "d3"], "proj": 24}],
        "news_notes": [{"id": 1, "slate_id": SID, "site_player_id": "d3", "adjustment": "set", "value": 20, "proj_at_note": 12,
                        "graded_at": None}],
        "upset_picks": []})
    monkeypatch.setattr(results, "load_matrix", lambda s: None)


def _run(monkeypatch):
    monkeypatch.setattr("sys.argv", ["results.py", "--all"])
    results.main()


def test_waits_for_every_teams_stats(db, monkeypatch, capsys):
    _setup(db, EARLY, monkeypatch)
    _run(monkeypatch)
    assert db.tables["slate_results"] == [] and not db.tables["slates"][0].get("results_meta")
    assert "no player stats yet for NYG, SEA" in capsys.readouterr().out
    db.tables["player_game_stats"] += LATE
    _run(monkeypatch)
    assert {r["site_player_id"]: r["actual"] for r in db.tables["slate_results"]} == {"d1": 20.0, "d2": 11.0, "d3": 45.1, "d4": 6.0}
    assert db.tables["slate_lineups"][0]["actual"] == 65.1


def test_a_slate_scored_too_early_is_scored_again_once(db, monkeypatch):
    _setup(db, EARLY, monkeypatch)
    results.score_slate(db.client, db.tables["slates"][0])          # what the old gate allowed
    results.grade_news(db.client, db.tables["slates"][0])
    assert db.tables["slate_lineups"][0]["actual"] == 20.0 and db.tables["news_notes"][0]["helped"] is False
    db.tables["player_game_stats"] += LATE
    monkeypatch.setattr(db, "rows", _upserting(db))
    _run(monkeypatch)
    assert db.tables["slate_lineups"][0]["actual"] == 65.1
    assert db.tables["news_notes"][0]["helped"] is True and db.tables["news_notes"][0]["actual"] == 45.1
    n = len(db.writes)
    _run(monkeypatch)                                                # nothing left to repair
    assert len(db.writes) == n


def _upserting(db):
    """The fake appends on upsert; slate_results needs the real key behaviour (last write per player wins)."""
    def rows(table):
        got = db.tables.setdefault(table, [])
        if table == "slate_results":
            got[:] = list({r["site_player_id"]: r for r in got}.values())
        return got
    return rows

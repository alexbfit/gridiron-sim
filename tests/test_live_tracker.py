"""jobs/live_tracker.py: live Sunday tracker (research queue Q531)."""
import numpy as np

import live_tracker as lt


def test_frac_left():
    assert lt.frac_left("pre", None, None) == 1.0
    assert lt.frac_left("post", 4, 0) == 0.0
    assert lt.frac_left("in", 1, 900) == 1.0
    assert abs(lt.frac_left("in", 2, 0) - 0.5) < 1e-9          # halftime
    assert abs(lt.frac_left("in", 4, 450) - 0.125) < 1e-9
    assert lt.frac_left("in", 5, 300) == 0.0                   # overtime counts as done


def test_grade_entries_orders_and_tail():
    rng = np.random.default_rng(1)
    field = rng.normal(130, 20, size=(300, 3000)).astype(np.float32)
    ours = np.stack([np.full(300, 230.0), np.full(300, 130.0), np.full(300, 60.0)], axis=1)
    g, cut1, cut10 = lt.grade_entries(ours, field, 150000)
    assert g[0]["est_pct"] > .999 and g[0]["p_top1pct"] == 1.0
    assert .4 < g[1]["est_pct"] < .6 and g[1]["p_top10"] == 0.0
    assert g[2]["est_pct"] < .01 and g[2]["est_rank"] > 149000
    assert cut10 > cut1                                        # the top 10 of 150K sits above the top 1%
    _, c1, c10 = lt.grade_entries(ours, field, 600)            # small room: top 10 (1.7%) is inside the sampled field
    assert c10 < c1


def _summary(team_a, team_b, score_a, score_b, rows):
    """A minimal ESPN game summary: one rushing category, final score."""
    return {"boxscore": {"players": [{"team": {"abbreviation": t, "name": nick},
                                      "statistics": [{"name": "rushing", "keys": ["rushingYards", "rushingTouchdowns"],
                                                      "athletes": [{"athlete": {"displayName": n}, "stats": [str(y), str(td)]}
                                                                   for (tm, n, y, td) in rows if tm == t]}]}
                                     for t, nick in ((team_a, "Aaa"), (team_b, "Bbb"))]},
            "header": {"competitions": [{"competitors": [{"team": {"abbreviation": team_a}, "score": str(score_a)},
                                                         {"team": {"abbreviation": team_b}, "score": str(score_b)}]}]},
            "scoringPlays": []}


def test_runs_on_fixture(db, monkeypatch):
    client = db.client
    slate = client.table("slates").select("*").execute().data[0]
    for r in db.rows("slate_lineups"):                          # make the fixture's GPP ranking the latest save
        r["created_at"] = "2026-09-27T15:00:00+00:00" if r["contest"] == "gpp" else "2026-09-27T14:00:00+00:00"
    board = db.rows("slate_board")
    games = {g["game_id"]: g for g in db.rows("games") if g["game_id"] in {b["game_id"] for b in board}}
    g0 = sorted(games)[0]
    away, home = games[g0]["away_team"], games[g0]["home_team"]
    rb = next(b for b in board if b["game_id"] == g0 and b["position"] == "RB" and b["team"] == home)

    def fake_espn(dates):
        out = {(lt.norm_team(g["away_team"]), lt.norm_team(g["home_team"])): {"state": "pre", "period": 0, "clock": 0, "summary": None}
               for g in games.values()}
        out[(lt.norm_team(away), lt.norm_team(home))] = {"state": "post", "period": 4, "clock": 0,
                                                          "summary": _summary(home, away, 24, 10, [(home, rb["player_name"], 120, 2)])}
        return out
    monkeypatch.setattr(lt, "espn_games", fake_espn)
    msg = lt.track(client, slate, 150000, n_field=400, n_sims=120, seed=3)
    assert "1 final" in msg and "est. field pct" in msg
    pts = {r["site_player_id"]: r for r in db.rows("live_player_points")}
    assert abs(pts[rb["site_player_id"]]["pts"] - (12 + 12 + 3)) < 1e-6 and pts[rb["site_player_id"]]["frac_left"] == 0
    ent = db.rows("live_entries")
    assert sorted(r["idx"] for r in ent) == list(range(1, 12)) and sum(r["weight"] for r in ent) == 20
    assert all(0 <= r["est_pct"] <= 1 and r["players_left"] <= 9 for r in ent)
    ls = db.rows("live_slate")
    assert ls and ls[0]["games_final"] == 1 and ls[0]["cut_top10"] > ls[0]["cut_top1pct"]

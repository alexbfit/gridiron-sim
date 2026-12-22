"""ingest.py must not undo game-day inactives: the nflverse injury file keeps Friday's "Questionable" and used to overwrite the
"Out" that inactives.py wrote on Sunday morning (the 11:35 AM refresh runs ingest first, then inactives, which may fail)."""
import polars as pl

import ingest


def row(pid, status, week=15):
    return {"player_id": pid, "season": 2026, "week": week, "season_type": "REG", "report_status": status}


def test_a_gameday_out_is_not_downgraded_to_fridays_report():
    incoming = [row("A", "Questionable"), row("B", "Questionable"), row("C", "Out"), row("D", None), row("E", "Questionable", week=14)]
    existing = [row("A", "Out"), row("B", "Questionable"), row("C", "Doubtful"), row("D", "Doubtful"), row("E", "Out")]
    assert ingest.keep_gameday_status(incoming, existing) == 2
    got = {r["player_id"]: r["report_status"] for r in incoming}
    assert got == {"A": "Out",                 # inactive this morning: stays Out
                   "B": "Questionable",
                   "C": "Out",                 # the official report may still make a status worse
                   "D": "Doubtful",
                   "E": "Questionable"}        # another week's row is not touched


def test_the_guard_only_covers_teams_playing_today():
    games = pl.DataFrame({"season": [2026, 2026, 2026], "week": [15, 15, 16], "season_type": ["REG"] * 3,
                          "home_team": ["CHI", "LAR", "MIA"], "away_team": ["PHI", "ATL", "NYJ"],
                          "gameday": ["2026-12-19", "2026-12-20", "2026-12-27"]})
    assert ingest.gameday_weeks(games, "2026-12-20") == {(2026, 15, "REG"): {ingest.norm_team("LAR"), "ATL"}}
    assert ingest.gameday_weeks(games, "2026-12-19") == {(2026, 15, "REG"): {"CHI", "PHI"}}   # Saturday: Sunday teams stay open
    assert ingest.gameday_weeks(games, "2026-12-16") == {}      # midweek: the official report is free to correct the table

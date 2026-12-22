"""
Short-handed receiver rules for ext_projections.py: small raises when a starting WR or TE is ruled Out.

  1. Cheap fill-ins: WRs at FILL_MAX_SALARY or less, projected FILL_MIN_PROJ+, get +FILL_ADD points when a starting WR on their
     team is Out and it is his first missed game (he played in the team's last game). From the second week on the props
     have caught up, so nothing is added.
  2. Opposing QB: a QB projected QB_MIN_PROJ+ gets +QB_ADD points when the other team has a starting WR or TE Out (any week).

Starter = averaged STARTER_SNAPS+ of his team's offensive snaps over his last 4 games this season (2+ games). Out = Out on the
official injury report, including Questionable/Doubtful players upgraded to Out by inactives.py on game day. Players
listed only by Sleeper (injured reserve, coach's decision) have no practice status and are not counted: the tests did not
include them. No snaps or no report = no change.

Evidence (research loop S370-S407, checked by two other test tracks): fill-ins beat projection by .85 points in 2014-21 (n 709,
t 3.0) and .45 in 2024-26 (n 167, t .9); QBs by .68 (t 1.7) and 1.72 (t 2.4), but they missed low in 2026. The sizes were set
on 2014-23. Lineup picks: more top-1% finishes on the 2024-26 main slates (+.10 per 20 lineups, t 2.9), level on 2014-21; no
proven gain in prize money.
"""
from __future__ import annotations

import statistics

STARTER_SNAPS, LAST_GAMES, MIN_GAMES = 0.60, 4, 2
FILL_ADD, FILL_MAX_SALARY, FILL_MIN_PROJ = 0.6, 4500, 3.0
QB_ADD, QB_MIN_PROJ = 0.7, 12.0


def missing_starters(snaps, reports, week):
    """(first, any): teams with a starting WR missing his first game, and teams with a starting WR or TE Out in any week."""
    games, team_weeks = {}, {}
    for r in snaps:
        if int(r["week"]) < int(week) and (r.get("offense_snaps") or 0) > 0 and r.get("offense_pct") is not None:
            games.setdefault(r["player_id"], []).append((int(r["week"]), float(r["offense_pct"])))
            team_weeks.setdefault(r["team"], set()).add(int(r["week"]))
    first, out = set(), set()
    for r in reports:
        if r.get("report_status") != "Out" or not r.get("practice_status") or r.get("position") not in ("WR", "TE"):
            continue
        last = sorted(games.get(r["player_id"], []))[-LAST_GAMES:]
        if len(last) < MIN_GAMES or statistics.fmean(p for _, p in last) < STARTER_SNAPS:
            continue
        out.add(r["team"])
        if r["position"] == "WR" and last[-1][0] == max(team_weeks.get(r["team"], {0})):
            first.add(r["team"])
    return first, out


def points(position, team, opponent, salary, proj, first, out):
    """Points to add to one player's projection."""
    if position == "WR" and team in first and salary is not None and salary <= FILL_MAX_SALARY and proj >= FILL_MIN_PROJ:
        return FILL_ADD
    if position == "QB" and opponent in out and proj >= QB_MIN_PROJ:
        return QB_ADD
    return 0.0


def fetch(rest, season, week):
    """missing_starters from the database (player_snaps, injury_reports)."""
    base = {"season": f"eq.{season}", "season_type": "eq.REG", "position": "in.(WR,TE)"}
    snaps, size = [], 1000
    while True:
        page = rest.get("player_snaps", {**base, "select": "player_id,week,team,offense_snaps,offense_pct", "week": f"lt.{week}",
                                         "order": "week,player_id", "limit": str(size), "offset": str(len(snaps))})
        snaps += page
        if len(page) < size:
            break
    reports = rest.get("injury_reports", {**base, "select": "player_id,team,position,report_status,practice_status",
                                          "week": f"eq.{week}", "report_status": "eq.Out", "limit": "1000"})
    return missing_starters(snaps, reports, week)

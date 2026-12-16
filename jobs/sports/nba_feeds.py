"""Timestamped archive of free pre-lock NBA lineup news (info only; changes no projection or lineup). Roadmap Q657, 12/16.

Why: SaberSim's bench-player edge is minutes news (N51: its minute changes track real changes at r ~.57, ours ~.25).
No free source we can read under its terms publishes projected minutes, so this archives the nearest free signals
with timestamps, to grade later against data/sports/nba/<date>/minutes_log.csv and next-day box minutes:

  nba_lineups - NBA.com daily lineups JSON (stats.nba.com/js/data/leaders/00_daily_lineups_<YYYYMMDD>.json): per
                player lineupStatus (Expected -> Confirmed), rosterStatus (Active/Inactive), starter (position set) and
                NBA's own update timestamp. NBA.com terms allow private, non-commercial use of its statistics.
  espn_starters - ESPN game summary (site.api.espn.com, already read by nba_news): starter flags once ESPN lists them.

Not used (checked 12/16): RotoWire (403 to plain requests; paid feed), Basketball Monster (terms forbid scraping),
RotoGrinders (terms forbid automated access), DailyFantasyFuel (no minutes field), FantasyPros lineups (starters
and status only, same as NBA.com; free API needs a personal key).

Each run appends only rows that changed since the last run to data/sports/nba/<date>/feeds_log.csv:
  at (UTC), source, game, team, player, person_id, lineup_status, roster_status, starter, src_ts
Called every 10 minutes by the nba-news watcher (3-11 PM ET)."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NBA_LINEUPS = "https://stats.nba.com/js/data/leaders/00_daily_lineups_{ymd}.json"
NBA_H = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com", "Accept": "application/json"}
ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={ymd}"
ESPN_SUM = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={eid}"
FIELDS = ["at", "source", "game", "team", "player", "person_id", "lineup_status", "roster_status", "starter", "src_ts"]
KEY = ["source", "game", "person_id"]
VAL = ["lineup_status", "roster_status", "starter"]


def get_json(url: str, headers: dict | None = None, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": "Python-urllib/3.11", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.loads(f.read())


def parse_nba_lineups(d: dict) -> list[dict]:
    rows = []
    for g in d.get("games", []):
        for side in ("awayTeam", "homeTeam"):
            t = g.get(side) or {}
            for p in t.get("players", []):
                rows.append(dict(source="nba_lineups", game=g.get("gameId", ""), team=t.get("teamAbbreviation", ""),
                                 player=p.get("playerName", ""), person_id=str(p.get("personId", "")),
                                 lineup_status=p.get("lineupStatus", ""), roster_status=p.get("rosterStatus", ""),
                                 starter=int(bool(p.get("position"))), src_ts=p.get("timestamp", "")))
    return rows


def parse_espn_summary(d: dict, eid: str) -> list[dict]:
    rows = []
    for t in (d.get("boxscore") or {}).get("players", []):
        ab = (t.get("team") or {}).get("abbreviation", "")
        for s in t.get("statistics", [])[:1]:
            for a in s.get("athletes", []):
                ath = a.get("athlete") or {}
                rows.append(dict(source="espn_starters", game=eid, team=ab, player=ath.get("displayName", ""),
                                 person_id=str(ath.get("id", "")), lineup_status="", roster_status="active" if a.get("active", True) else "inactive",
                                 starter=int(bool(a.get("starter"))), src_ts=""))
    return rows


def last_state(path: Path) -> dict:
    st = {}
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                st[tuple(r[k] for k in KEY)] = tuple(str(r[k]) for k in VAL)
    return st


def changed(rows: list[dict], state: dict) -> list[dict]:
    return [r for r in rows if state.get(tuple(str(r[k]) for k in KEY)) != tuple(str(r[k]) for k in VAL)]


def run(day: dt.date, folder: Path, now: dt.datetime | None = None, fetch=get_json, log=print) -> int:
    now = now or dt.datetime.now(dt.timezone.utc)
    ymd = day.strftime("%Y%m%d")
    rows: list[dict] = []
    try:
        rows += parse_nba_lineups(fetch(NBA_LINEUPS.format(ymd=ymd), NBA_H))
    except Exception as e:  # noqa: BLE001  NBA.com posts the file late morning; 403 before that
        log(f"  nba lineups unavailable: {e}")
    try:
        sb = fetch(ESPN_SB.format(ymd=ymd))
        for ev in sb.get("events", []):
            state = ((ev.get("status") or {}).get("type") or {}).get("state", "")
            if state == "pre":                      # pre-tip only: once live, starters are known from the box score
                rows += parse_espn_summary(fetch(ESPN_SUM.format(eid=ev["id"])), str(ev["id"]))
    except Exception as e:  # noqa: BLE001
        log(f"  espn starters unavailable: {e}")
    if not rows:
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "feeds_log.csv"
    new = changed(rows, last_state(out))
    if new:
        head = not out.exists()
        with open(out, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            if head:
                w.writeheader()
            at = now.strftime("%Y-%m-%dT%H:%MZ")
            for r in new:
                w.writerow({**r, "at": at})
    log(f"  feeds: {len(rows)} rows read, {len(new)} changed")
    return len(new)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="")
    a = ap.parse_args(argv)
    day = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    run(day, ROOT / "data" / "sports" / "nba" / day.isoformat())


if __name__ == "__main__":
    sys.exit(main())

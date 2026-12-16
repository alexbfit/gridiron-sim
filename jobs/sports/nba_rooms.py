"""NBA few-entry room finder (research queue Q649, info only; it never enters anything).

The leak-free room backtest (ledger-nba N45, hold-out 2025-26 + fresh 2026-27) found our NBA top-end edge only in single-entry
and 2-5-max rooms on slates of <= 4 games (top-1% 2.9-3.7% vs the field's 1%). $3 20-max rooms were at or below the field and
5+ game slates had no edge anywhere. N48: in those rooms enter the live build's #1..#k in order (= p98 top-k); 2-3 entries a
room keep ~2-3x the field per entry, and #1 is the strongest.

This lists today's DK NBA Classic (<= 4 games) and Showdown rooms with <= 5 max entries per user: fee, field size, max
entries, entered so far, prize pool, rake (1 - pool / (fee x size)) and 1st prize (from DK's public contest-details page,
blank if DK refuses). It writes data/sports/nba/<date>/rooms.md. Called from `nba_news.py lobby` (same lobby pull) or alone:

    python jobs/sports/nba_rooms.py [--date YYYY-MM-DD] [--no-prizes]
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
ROOT = HERE.parent.parent

from zoneinfo import ZoneInfo  # noqa: E402

ET = ZoneInfo("America/New_York")
MAX_MEC = 5          # max entries per user
MAX_GAMES = 4        # Classic slates of <= 4 games (Showdown is always 1 game)
MAX_PRIZE_CALLS = 60
SKIP = re.compile(r"satellite|qualifier|double up|50/50|head to head|triple up|quintuple|ticket|booster|h2h", re.I)


def _rooms_for(data: dict, gid: int) -> list[dict]:
    out = []
    for c in data.get("Contests", []):
        a = c.get("attr") or {}
        if int(c.get("dg") or 0) != gid or a.get("IsDoubleUp") or a.get("IsFiftyfifty") or a.get("IsH2h") or SKIP.search(c.get("n", "")):
            continue
        fee, size, mec = float(c.get("a") or 0), int(c.get("m") or 0), int(c.get("mec") or 0)
        if fee <= 0 or size < 20 or not 1 <= mec <= MAX_MEC:
            continue
        pool = float(c.get("po") or 0)
        rake = round(1 - pool / (fee * size), 3) if pool and fee and size else None
        out.append(dict(id=c.get("id"), name=(c.get("n") or "").strip(), fee=fee, size=size, max_entries=mec,
                        entered=int(c.get("nt") or 0), pool=pool, rake=rake, first=None))
    out.sort(key=lambda r: (r["fee"], -r["size"]))
    return out


def find_rooms(data: dict, day: dt.date, max_games: int = MAX_GAMES) -> list[dict]:
    """[{type, group, games, start, label, rooms}] for the day's small Classic slates and every Showdown game."""
    from fetch_dk_salaries import list_groups
    from sports.fetch_dk import classic_type_id
    from sports.nba_showdown import showdown_type_id
    classic, sd = classic_type_id("NBA", data), showdown_type_id(data)
    out = []
    for g in list_groups("NBA", data):
        if not g["start"] or g["start"].astimezone(ET).date() != day:
            continue
        if g["contest_type"] == classic and 0 < g["games"] <= max_games:
            typ = "Classic"
        elif g["contest_type"] == sd and (g["games"] or 1) == 1:
            typ = "Showdown"
        else:
            continue
        rooms = _rooms_for(data, g["id"])
        if rooms:
            out.append(dict(type=typ, group=g["id"], games=g["games"] or 1, start=g["start"], label=g["suffix"], rooms=rooms))
    out.sort(key=lambda x: (x["start"], x["type"], x["group"]))
    return out


def add_first_prizes(slates: list[dict], fetch_page=None, limit: int = MAX_PRIZE_CALLS) -> int:
    """Fill rooms' 1st prize from the contest-details page. Returns the number of pages read; stops at the first DK refusal."""
    from contest_terms import DETAILS, parse_ladder
    if fetch_page is None:
        from fetch_dk_salaries import fetch
        fetch_page = lambda url: fetch(url).decode("utf-8", "replace")  # noqa: E731
    n = 0
    for s in slates:
        for r in s["rooms"]:
            if n >= limit:
                return n
            try:
                lad = parse_ladder(fetch_page(DETAILS.format(cid=r["id"])))
            except Exception as e:  # noqa: BLE001 - info only: DK 403s some runners
                print(f"1st prizes skipped after {n} rooms: {e}", file=sys.stderr)
                return n
            n += 1
            r["first"] = next((p for lo, hi, p in lad if lo <= 1 <= hi), None)
    return n


def rooms_md(day: dt.date, slates: list[dict], now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(ET)
    L = [f"# NBA few-entry rooms {day} (pulled {now:%I:%M %p ET})", "",
         f"Rooms with <= {MAX_MEC} max entries on Classic slates of <= {MAX_GAMES} games, plus every Showdown game. Info only.", "",
         "Backtest (ledger-nba N45/N48, leak-free hold-out + fresh 2026-27): our NBA top-end edge is in single-entry and 2-5-max rooms "
         f"on slates of <= {MAX_GAMES} games (top-1% ~3x the field). Enter the build's lineups #1..#k in order; 2-3 per room, #1 is the "
         "strongest. $3 20-max rooms were at or below the field; 5+ game slates had no edge. NBA Showdown rooms were not part of that "
         "test (N46: our Showdown 20 ran ~1.3x the field's top-1% in 20+ rooms).", ""]
    if not slates:
        return "\n".join(L + [f"**No NBA Classic slate with <= {MAX_GAMES} games and no Showdown rooms with <= {MAX_MEC} max entries today.**", ""])
    for s in slates:
        what = f"Classic, {s['games']} game{'s' if s['games'] != 1 else ''}" if s["type"] == "Classic" else "Showdown"
        L += [f"## {what} {s['label']} - group {s['group']} - starts {s['start'].astimezone(ET):%I:%M %p ET}", "",
              "| fee | max | size | entered | pool | 1st | rake | room | id |", "|---|---|---|---|---|---|---|---|---|"]
        for r in s["rooms"]:
            first = f"${r['first']:,.0f}" if r["first"] else ""
            rake = f"{r['rake']:.0%}" if r["rake"] is not None else ""
            L.append(f"| ${r['fee']:g} | {'SE' if r['max_entries'] == 1 else r['max_entries']} | {r['size']:,} | {r['entered']:,} | "
                     f"${r['pool']:,.0f} | {first} | {rake} | {r['name']} | {r['id']} |")
        L.append("")
    return "\n".join(L)


def write(data: dict, day: dt.date, folder: Path, prizes: bool = True, fetch_page=None) -> list[dict]:
    slates = find_rooms(data, day)
    if prizes and slates:
        add_first_prizes(slates, fetch_page)
    folder.mkdir(parents=True, exist_ok=True)
    text = rooms_md(day, slates)
    (folder / "rooms.md").write_text(text, encoding="utf-8")
    print(text)
    return slates


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", default="")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--no-prizes", action="store_true", help="skip the contest-details calls for 1st prize")
    a = ap.parse_args(argv)
    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(ET).date()
    from fetch_dk_salaries import lobby
    folder = Path(a.out_dir) if a.out_dir else ROOT / "data" / "sports" / "nba" / day.isoformat()
    write(lobby("NBA"), day, folder, prizes=not a.no_prizes)


if __name__ == "__main__":
    main()

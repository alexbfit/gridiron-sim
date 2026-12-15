"""Lobby scanner (research queue Q533): the week's target rooms on DraftKings, how full they are, and what's missing.

Information only. Reads DraftKings' public lobby feed (the same one fetch_dk_salaries.py uses) and lists, per target slate,
every $3 20-entry-max classic room: contest id, name, entries vs max, prize pool and implied rake (1 - pool / (fee x max)).
Targets: the NFL main slate (the Play-Action room Alex enters) and the Sun-Mon slate; NBA slates with $3 20-max rooms are
listed too. It flags a target slate with no $3 20-max room (12/9: the Sun-Mon room was hard to find in the lobby) and an
overlay when a room close to lock is well short of max (rare, Q433). Lobby data is public, so the alert names the rooms.

  python lobby_scan.py                       # print
  python lobby_scan.py --alert alert.md      # the workflow's call (writes the alert only when there is something to say)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys

from fetch_dk_salaries import ET, list_groups, lobby, pick_main

HERE = os.path.dirname(os.path.abspath(__file__))
NFL_TARGETS = {"main": None, "sunmon": "(Sun-Mon)"}


def rooms_for(contests: list[dict], dg: int, fee=3.0, mec=20) -> list[dict]:
    out = []
    for c in contests:
        if int(c.get("dg") or 0) != dg or float(c.get("a") or 0) != fee or int(c.get("mec") or 0) != mec:
            continue
        mx, nt, po = int(c.get("m") or 0), int(c.get("nt") or 0), float(c.get("po") or 0)
        out.append({"id": c.get("id"), "name": c.get("n"), "fee": fee, "max": mx, "entries": nt, "fill": nt / mx if mx else None,
                    "pool": po, "rake": 1 - po / (fee * mx) if mx and po else None})
    return sorted(out, key=lambda r: -r["max"])


def scan(now: dt.datetime) -> tuple[list[str], list[str]]:
    lines, flags = [], []
    d = lobby("NFL"); groups = [g for g in list_groups(data=d) if g["contest_type"] == 21 and g["start"]]
    cs = d.get("Contests", [])
    main = pick_main(groups, now)
    targets = []
    if main:
        targets.append(("NFL main", main))
        sm = [g for g in groups if g["suffix"] == NFL_TARGETS["sunmon"] and g["start"].date() == main["start"].date()]
        if sm:
            targets.append(("NFL Sun-Mon", sm[0]))
        else:
            flags.append("NFL: no (Sun-Mon) classic slate in the lobby yet.")
    else:
        flags.append("NFL: no main slate found for the coming Sunday.")
    for label, g in targets:
        rs = rooms_for(cs, g["id"])
        lines.append(f"**{label}** (draft group {g['id']}, starts {g['start']:%a %m/%d %I:%M %p} ET, {g['games']} games): "
                     + (f"{len(rs)} $3 20-max room(s)" if rs else "no $3 20-max room"))
        for r in rs:
            lines.append(f"- {r['id']} {r['name']}: {r['entries']:,}/{r['max']:,} entries ({(r['fill'] or 0):.0%}), pool ${r['pool']:,.0f}"
                         + (f", rake {r['rake']:.1%}" if r["rake"] is not None else ""))
            hrs = (g["start"] - now).total_seconds() / 3600
            if 0 < hrs <= 3 and r["fill"] is not None and r["fill"] < 0.85:
                flags.append(f"{label}: {r['name']} is {r['fill']:.0%} full with {hrs:.1f}h to lock (possible overlay).")
        if not rs:
            flags.append(f"{label}: no $3 20-max room in draft group {g['id']}.")
    try:                                               # NBA: list the classic slates that have $3 20-max rooms
        n = lobby("NBA"); ng = [g for g in list_groups("NBA", data=n) if g["start"] and now < g["start"] <= now + dt.timedelta(hours=36)]
        for g in sorted(ng, key=lambda g: g["start"]):
            rs = rooms_for(n.get("Contests", []), g["id"])
            if rs:
                lines.append(f"**NBA** group {g['id']} {g['suffix'] or ''} ({g['start']:%a %I:%M %p} ET, {g['games']} games): "
                             + "; ".join(f"{r['id']} {r['entries']:,}/{r['max']:,}" for r in rs[:3]))
    except Exception as e:                             # noqa: BLE001 - NBA is a side list
        lines.append(f"(NBA lobby unavailable: {e})")
    return lines, flags


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alert")
    ap.add_argument("--now")
    ap.add_argument("--always", action="store_true", help="write the alert even with no flags (the weekly list)")
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()
    now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ET) if args.now else dt.datetime.now(ET)
    lines, flags = scan(now)
    print("\n".join(lines))
    for f in flags:
        print("FLAG " + f)
    if not args.no_log:
        path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "lobby.json")
        json.dump({"rooms": lines, "flags": flags}, open(path, "w"))
        subprocess.run([sys.executable, os.path.join(HERE, "runlog.py"), "--task", "lobby-scan", "--status", "warn" if flags else "ok",
                        "--source", "github", "--summary", f"{len(flags)} flag(s)", "--details-file", path,
                        "--run-id", os.environ.get("GITHUB_RUN_ID", now.strftime("%Y%m%d%H%M"))], check=False, timeout=120)
    if args.alert and (flags or args.always):
        txt = [f"**Lobby scan, {now:%a %b %d %I:%M %p} ET.**", ""] + [f"- FLAG: {f}" for f in flags] + ([""] if flags else []) + lines
        open(args.alert, "w").write("\n".join(txt) + "\n")


if __name__ == "__main__":
    main()

"""Sunday-morning pool watcher (research queue Q549): what changed on the board since our build. Info-only.

Teams elevate practice-squad players and flip statuses from Saturday afternoon through Sunday morning, and DraftKings
adds or changes player rows. The 9:30 build can't see a player who is missing from our pool or who becomes a starter
after it ran. At 9:00, 11:00 and 12:30 ET (.github/workflows/pool-watch.yml), for every slate with recorded lineups and a
kickoff in the next --horizon hours, this job diffs three things:

  new_player       on the live DraftKings board (draft group of the slate's suffix: main / sunmon / early / afternoon) but not
                   in our imported pool (slate_salaries), matched by name + team. Practice-squad elevations usually show up here.
  status_flip      a player in the ENTERED lineups (see entry_plan.py: #1-#11, or #1-#20 where all 20 differ) who is now Out or Doubtful (injury_reports as
                   refreshed by inactives.py first; DK board status when the draftables API answers, which it doesn't from
                   Actions as of 12/10, so the board falls back to the salary CSV) but wasn't at import.
  starter_no_proj  a depth-chart starter (Sleeper depth_chart_order: QB1, RB1, TE1, WR1-3) on a slate team, not ruled out (Sleeper, our injury report or DK), who is missing from
                   our pool or whose projection mean is under --min-mean (2.0).

Every NEW event (slate x kind x player) goes to the run log (task_runs, task 'pool-watch', details.events), so later weeks
can measure how often these mattered. The alert (--alert, posted as a comment on the "Inactives watch alerts" issue)
carries counts only: the repository is public. Nothing is changed or entered.

  python pool_watch.py --dry-run            # print the events, write nothing (local only: names are printed)
  python pool_watch.py --alert alert.md     # the workflow's call
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

from common import fetch_all, get_client, norm_name, norm_team
import entry_plan
import inactives_watch as iw

ET = ZoneInfo("America/New_York")
HERE = os.path.dirname(os.path.abspath(__file__))
TASK = "pool-watch"
DRAFTABLES = "https://api.draftkings.com/draftgroups/v1/draftgroups/{dg}/draftables"
CSV_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=21&draftGroupId={dg}"
SLEEPER = "https://api.sleeper.app/v1/players/nfl"
SUFFIX = {"sunmon": "(Sun-Mon)", "early": "(Early Only)", "afternoon": "(Afternoon Only)"}
STARTERS = {"QB": 1, "RB": 1, "TE": 1}            # depth_chart_order <= this; WR: orders 1-3
DK_BAD = {"O": "Out", "OUT": "Out", "IR": "Out", "D": "Doubtful"}


def key(name, team):
    return norm_name(name or ""), norm_team(team or "")


def draft_group(slate_key: str, groups: list[dict], now: dt.datetime) -> int | None:
    """The live DK draft group for a slate key's suffix (main -> pick_main; others by the lobby's start-time suffix)."""
    from fetch_dk_salaries import pick_main
    suf = slate_key.rsplit("-", 1)[-1]
    if suf == "main":
        g = pick_main(groups, now - dt.timedelta(hours=12))
        return g["id"] if g else None
    want = SUFFIX.get(suf)
    gs = sorted([g for g in groups if g["contest_type"] == 21 and g["suffix"] == want and g["start"] and g["start"] > now - dt.timedelta(hours=12)],
                key=lambda g: g["start"])
    return gs[0]["id"] if gs else None


def dk_board(dg: int) -> dict:
    """{(norm name, team): {name, team, position, salary, status}} from the draftables API (has statuses), else the CSV."""
    from fetch_dk_salaries import fetch
    out = {}
    try:
        d = json.loads(fetch(DRAFTABLES.format(dg=dg)))
        for p in d.get("draftables", []):
            if p.get("isDisabled"):
                continue
            k = key(p.get("displayName"), p.get("teamAbbreviation"))
            out.setdefault(k, {"name": p.get("displayName"), "team": p.get("teamAbbreviation"), "position": p.get("position"),
                               "salary": p.get("salary"), "status": (p.get("status") or "").upper().replace("NONE", "")})
        if out:
            return out
    except Exception as e:                             # noqa: BLE001
        print(f"  draftables unavailable ({e.__class__.__name__}); using the salary CSV (no statuses)", file=sys.stderr)
    text = fetch(CSV_URL.format(dg=dg)).decode("utf-8-sig")
    for r in csv.DictReader(io.StringIO(text)):
        k = key(r.get("Name"), r.get("TeamAbbrev"))
        out.setdefault(k, {"name": r.get("Name"), "team": r.get("TeamAbbrev"), "position": r.get("Position"),
                           "salary": int(r.get("Salary") or 0), "status": ""})
    return out


def iw_get_json(url):
    from inactives import get_json
    return get_json(url, timeout=120)


def starters_from_feed(feed: dict, teams: set[str]) -> list[dict]:
    out = []
    for p in feed.values():
        team, pos, dpos, order = norm_team(p.get("team")), p.get("position"), p.get("depth_chart_position"), p.get("depth_chart_order")
        if team not in teams or order is None or not p.get("full_name"):
            continue
        if p.get("status") == "Inactive":
            continue
        # Sleeper numbers WRs 1..n across the group (the LWR / RWR / SWR label varies), so WR starters are orders 1-3
        if pos in STARTERS and dpos == pos and order <= STARTERS[pos] or pos == "WR" and dpos in ("WR", "LWR", "RWR", "SWR") and order <= 3:
            out.append({"name": p["full_name"], "team": team, "position": pos, "injury_status": p.get("injury_status") or ""})
    return out


def scan(client, slate, games, now, entered_slates, board, starters, min_mean):
    sal = {r["site_player_id"]: r for r in fetch_all(client.table("slate_salaries").select(
        "site_player_id,player_id,player_name,team,position,game_id,status").eq("slate_id", slate["slate_id"]), order="site_player_id")}
    by_key = {key(r["player_name"], r["team"]): r for r in sal.values()}
    proj = {r["site_player_id"]: r.get("mean") for r in fetch_all(client.table("slate_projections").select("site_player_id,mean")
            .eq("slate_id", slate["slate_id"]), order="site_player_id")}
    rep = {r["player_id"]: r["report_status"] for r in fetch_all(client.table("injury_reports").select("player_id,report_status")
           .eq("season", slate["season"]).eq("week", slate["week"]).eq("season_type", "REG"), order="player_id")}
    teams = {norm_team(r["team"]) for r in sal.values()}
    kick = {}
    for r in sal.values():
        ko = iw.kickoff(games.get(r.get("game_id")))
        if ko:
            kick[norm_team(r["team"])] = ko
    live = lambda team: kick.get(norm_team(team)) is None or kick[norm_team(team)] > now
    ev = []
    base = {"detected_at": now.isoformat(timespec="minutes"), "slate_key": slate["slate_key"]}
    # 1) new players on the DK board
    for k, b in (board or {}).items():
        if k[1] in teams and k not in by_key and live(b["team"]):
            ev.append({**base, "kind": "new_player", "player": b["name"], "team": b["team"], "position": b["position"],
                       "salary": b["salary"], "status": DK_BAD.get(b["status"], b["status"]), "pid": f"{k[0]}|{k[1]}"})
    # 2) Out/Doubtful flips for entered players
    entered = any(slate["slate_key"].endswith("-" + x) for x in entered_slates)
    if entered:
        lus = fetch_all(client.table("slate_lineups").select("contest,idx,player_ids").eq("slate_id", slate["slate_id"]).eq("source", "claude"),
                        order=["contest", "idx"])
        mine, top = {}, entry_plan.entered_n(slate["slate_key"])
        for L in lus:
            if L["contest"] == "gpp" and L["idx"] <= top:
                for pid in L.get("player_ids") or []:
                    mine.setdefault(pid, []).append(L["idx"])
        for pid, idx in mine.items():
            r = sal.get(pid)
            if not r or not live(r["team"]):
                continue
            b = (board or {}).get(key(r["player_name"], r["team"]), {})
            now_st = iw.bad_status(b.get("status"), rep.get(r.get("player_id")))
            was = iw.bad_status(r.get("status"), None)
            if now_st and now_st != was:
                ev.append({**base, "kind": "status_flip", "player": r["player_name"], "team": r["team"], "position": r["position"],
                           "status": now_st, "was": was or "", "lineups": " ".join(f"#{i}" for i in sorted(idx)), "pid": pid})
    # 3) starters with no projection
    for s in starters:
        if s["team"] not in teams or s["injury_status"] in ("Out", "IR", "PUP", "Sus", "Doubtful") or not live(s["team"]):
            continue
        r = by_key.get(key(s["name"], s["team"]))
        if r and (iw.bad_status(r.get("status"), rep.get(r.get("player_id")))
                  or iw.bad_status((board or {}).get(key(r["player_name"], r["team"]), {}).get("status"), None)):
            continue                                   # ruled out on our side: a zero projection is right
        m = proj.get(r["site_player_id"]) if r else None
        if r is None or m is None or float(m) < min_mean:
            ev.append({**base, "kind": "starter_no_proj", "player": s["name"], "team": s["team"], "position": s["position"],
                       "status": "not in pool" if r is None else f"mean {0 if m is None else float(m):.1f}",
                       "pid": r["site_player_id"] if r else f"{key(s['name'], s['team'])[0]}|{s['team']}"})
    return ev


def new_events(found, seen):
    return [e for e in found if (e["slate_key"], e["kind"], e["pid"], e["status"]) not in seen]


def logged_keys(client) -> set[tuple]:
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
    try:
        rows = client.table("task_runs").select("details").eq("task", TASK).gte("started_at", since).execute().data
    except Exception as e:                             # noqa: BLE001
        print(f"run log unreadable ({e}); every event counts as new", file=sys.stderr)
        return set()
    return {(e.get("slate_key"), e.get("kind"), e.get("pid"), e.get("status")) for r in rows for e in ((r.get("details") or {}).get("events") or [])}


def counts(fresh):
    c = {}
    for e in fresh:
        c[e["kind"]] = c.get(e["kind"], 0) + 1
    return c


def alert_text(fresh, now) -> str:
    c = counts(fresh)
    flips = c.get("status_flip", 0)
    head = f"**Pool watch, {now:%a %b %d %I:%M %p} ET:** " + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in sorted(c.items())) + "."
    if flips:
        head += f" {flips} player(s) in the ENTERED lineups are now Out/Doubtful: check the swaps before kickoff."
    return head + "\n\nNames are in the run log (task_runs, task `pool-watch`); ask Claude in the Sunday thread to read them. Nothing was changed.\n"


def log_events(fresh, now):
    path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "pool_events.json")
    json.dump({"events": fresh}, open(path, "w"))
    run_id = (os.environ.get("GITHUB_RUN_ID", "") + "-" + os.environ.get("GITHUB_RUN_ATTEMPT", "")).strip("-") or now.strftime("%Y%m%d%H%M")
    c = counts(fresh)
    cmd = [sys.executable, os.path.join(HERE, "runlog.py"), "--task", TASK, "--status", "warn" if c.get("status_flip") else "ok", "--source", "github",
           "--summary", ", ".join(f"{v} {k}" for k, v in sorted(c.items())), "--run-id", run_id, "--details-file", path]
    subprocess.run(cmd, check=False, timeout=120)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="print the events (with names), write nothing")
    ap.add_argument("--alert", help="write a Markdown alert here when there are new events")
    ap.add_argument("--horizon", type=float, default=8.0, help="watch slates with a kickoff within this many hours")
    ap.add_argument("--entered", default=os.environ.get("ENTERED_SLATES", "main,sunmon"))
    ap.add_argument("--min-mean", type=float, default=2.0, help="starter_no_proj: projection mean below this counts as none")
    ap.add_argument("--now", help="override the clock (ISO, ET) for tests")
    ap.add_argument("--no-board", action="store_true", help="skip the DraftKings board (testing)")
    ap.add_argument("--no-starters", action="store_true", help="skip Sleeper depth charts (testing)")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--no-refresh", action="store_true", help="skip jobs/inactives.py (Sleeper + ESPN -> injury_reports)")
    args = ap.parse_args()
    now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ET) if args.now else dt.datetime.now(ET)
    client = get_client(need_write=not args.dry_run)
    slates = iw.active_slates(client, now, args.horizon)
    print(f"{now:%a %I:%M %p} ET: {len(slates)} slate(s) with lineups and a kickoff in the next {args.horizon:g}h: "
          + ", ".join(s["slate_key"] for s, _ in slates))
    if not slates:
        return
    if not args.no_refresh:
        for s, _ in slates:
            subprocess.run([sys.executable, os.path.join(HERE, "inactives.py"), "--slate-key", s["slate_key"]] + (["--dry-run"] if args.dry_run else []),
                           check=False, timeout=600)
    groups = []
    if not args.no_board:
        try:
            from fetch_dk_salaries import list_groups
            groups = list_groups()
        except Exception as e:                         # noqa: BLE001
            print(f"  DK lobby unavailable ({e.__class__.__name__}); no board diff", file=sys.stderr)
    starters = []
    if not args.no_starters:
        try:
            starters = starters_from_feed(iw_get_json(SLEEPER), {norm_team(t) for t in _all_teams(client, slates)})
        except Exception as e:                         # noqa: BLE001
            print(f"  Sleeper unavailable ({e.__class__.__name__}); no starter check", file=sys.stderr)
    print(f"  {len(starters)} depth-chart starters on slate teams")
    seen = set() if args.dry_run else logged_keys(client)
    fresh = []
    for s, games in slates:
        board = {}
        dg = draft_group(s["slate_key"], groups, now) if groups else None
        if dg:
            try:
                board = dk_board(dg)
            except Exception as e:                     # noqa: BLE001
                print(f"  {s['slate_key']}: DK board {dg} unavailable ({e.__class__.__name__})", file=sys.stderr)
        print(f"  {s['slate_key']}: draft group {dg or '-'}, board {len(board)} players")
        fresh += new_events(scan(client, s, games, now, [x.strip() for x in args.entered.split(",") if x.strip()], board, starters, args.min_mean), seen)
    print("  new events: " + (", ".join(f"{v} {k}" for k, v in sorted(counts(fresh).items())) or "none") + " (details in the run log)")
    if args.dry_run:
        for e in fresh:
            print(f"    {e['slate_key']} {e['kind']}: {e['player']} ({e['team']} {e['position']}) {e.get('status', '')}"
                  + (f" was {e['was'] or 'ok'} in {e['lineups']}" if e["kind"] == "status_flip" else ""))
        return
    if not fresh:
        return
    if not args.no_log:
        log_events(fresh, now)
    if args.alert:
        open(args.alert, "w").write(alert_text(fresh, now))


def _all_teams(client, slates):
    t = set()
    for s, _ in slates:
        for r in fetch_all(client.table("slate_salaries").select("site_player_id,team").eq("slate_id", s["slate_id"]), order="site_player_id"):
            t.add(r["team"])
    return t


if __name__ == "__main__":
    main()

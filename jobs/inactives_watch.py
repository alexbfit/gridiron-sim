"""Inactives watcher (research queue Q530): during each inactives window, flag every entered player who is now OUT.

Inactive lists post about 90 minutes before each kickoff window (about 11:30 AM, 2:35 PM and 6:50 PM ET). late_swap.py runs at
fixed times, so a 4:25 PM inactive or a night-game scratch can slip through. This job runs every few minutes in those windows
(.github/workflows/inactives-watch.yml). For every slate with recorded lineups and a game that hasn't started, it:
  1. refreshes the injury report from Sleeper + ESPN (jobs/inactives.py, the same feed the builder and late_swap use),
  2. finds recorded lineups holding a player now marked Out/Doubtful (or OUT/IR on the DK board) whose game hasn't started,
  3. logs NEW events (slate x player x status; nothing is re-alerted) to the run log (task_runs, task 'inactives-watch',
     details.events): player, kickoff, which recorded lineups (entry_plan.py says which are entered) and late_swap's quick-swap
     pick (a suggestion only: nothing is saved or uploaded; Alex swaps on DraftKings),
  4. writes a short alert (--alert) for the workflow to post as a GitHub issue comment. The repository is public, so the
     alert and this job's printout carry counts only, never which of our lineups hold whom; the details stay in the run log.
It never edits lineups. Alert-only.

  python inactives_watch.py --dry-run           # print what it would alert, write nothing (anon key is enough)
  python inactives_watch.py --alert alert.md    # the workflow's call
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

import entry_plan
from common import fetch_all, get_client

ET = ZoneInfo("America/New_York")
HERE = os.path.dirname(os.path.abspath(__file__))
TASK = "inactives-watch"
BAD_REPORT = {"Out": "Out", "Doubtful": "Doubtful"}
BAD_SITE = {"OUT": "Out", "IR": "Out", "O": "Out", "D": "Doubtful"}


def kickoff(g) -> dt.datetime | None:
    if not g or not g.get("gameday") or not g.get("gametime"):
        return None
    return dt.datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=ET)


def new_events(found: list[dict], seen: set[tuple]) -> list[dict]:
    """Events not logged before (key: slate, player, status). A Doubtful -> Out upgrade is a new event."""
    return [e for e in found if (e["slate_key"], e["site_player_id"], e["status"]) not in seen]


def bad_status(site_status: str | None, report_status: str | None) -> str | None:
    s = BAD_SITE.get((site_status or "").upper())
    r = BAD_REPORT.get(report_status or "")
    if "Out" in (s, r):
        return "Out"
    return s or r


def active_slates(client, now: dt.datetime, horizon_h: float):
    """Slates with recorded lineups and at least one game kicking off in (now, now + horizon]."""
    slates = client.table("slates").select("slate_id,slate_key,season,week,game_ids").order("created_at", desc=True).limit(40).execute().data
    out = []
    for s in slates:
        gids = s.get("game_ids") or []
        if not gids:
            continue
        games = {g["game_id"]: g for g in fetch_all(client.table("games").select("game_id,gameday,gametime").in_("game_id", gids), order="game_id")}
        kos = [k for k in (kickoff(g) for g in games.values()) if k]
        if not any(now < k <= now + dt.timedelta(hours=horizon_h) for k in kos):
            continue
        if client.table("slate_lineups").select("idx").eq("slate_id", s["slate_id"]).eq("source", "claude").limit(1).execute().data:
            out.append((s, games))
    return out


def scan(client, slate, games, now, entered_slates, test_out=()):
    sal = {r["site_player_id"]: r for r in fetch_all(client.table("slate_salaries").select(
        "site_player_id,player_id,player_name,team,position,game_id,status").eq("slate_id", slate["slate_id"]), order="site_player_id")}
    rep = {r["player_id"]: r["report_status"] for r in fetch_all(client.table("injury_reports").select("player_id,report_status")
           .eq("season", slate["season"]).eq("week", slate["week"]).eq("season_type", "REG"), order="player_id")}
    lus = fetch_all(client.table("slate_lineups").select("contest,idx,player_ids").eq("slate_id", slate["slate_id"]).eq("source", "claude"),
                    order=["contest", "idx"])
    entered = any(slate["slate_key"].endswith("-" + x) for x in entered_slates)
    hits, top = {}, entry_plan.entered_n(slate["slate_key"])
    for L in lus:
        if L["contest"] != "gpp":
            continue
        for pid in L.get("player_ids") or []:
            r = sal.get(pid)
            if not r:
                continue
            st = "Out" if pid in test_out else bad_status(r.get("status"), rep.get(r.get("player_id")))
            ko = kickoff(games.get(r.get("game_id")))
            if not st or (ko and ko <= now):
                continue
            h = hits.setdefault(pid, {"detected_at": now.isoformat(timespec="minutes"), "slate_key": slate["slate_key"], "player": r["player_name"],
                                      "team": r["team"], "position": r["position"], "site_player_id": pid, "status": st,
                                      "kickoff_et": ko.strftime("%a %I:%M %p") if ko else "", "idx": []})
            h["idx"].append(L["idx"])
    out = []
    for h in hits.values():
        idx = sorted(h.pop("idx"))
        h["lineups"] = " ".join(f"#{i}" for i in idx)
        h["entered"] = "yes" if entered and any(i <= top for i in idx) else "no"
        out.append(h)
    return out


def suggest(slate_key: str, names: list[str], now: dt.datetime) -> dict:
    """late_swap's quick-swap pick per excluded player (dry: no --save, no --out). {player: 'In Name (+proj)'}"""
    path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), f"swap_{slate_key}.json")
    cmd = [sys.executable, os.path.join(HERE, "late_swap.py"), "--slate-key", slate_key, "--json", path, "--now", now.strftime("%Y-%m-%dT%H:%M")]
    for n in names:
        cmd += ["--exclude", n]
    try:
        p = subprocess.run(cmd, check=False, timeout=900, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(f"late_swap exit {p.returncode}: {p.stderr.strip().splitlines()[-1:] if p.stderr else ''}")
        rep = json.load(open(path))
    except Exception as e:                             # noqa: BLE001 - a failed suggestion must not block the alert
        print(f"late_swap suggestion failed: {e}", file=sys.stderr)
        return {}
    best = {}
    for r in rep.get("swaps", []):
        for s in r.get("swaps", []):
            if s.get("in"):
                best.setdefault(s["out"], f"{s['in']} ({s.get('in_proj')} proj, ${int(s.get('in_salary') or 0):,})")
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="print only: no refresh write, no log, no alert file")
    ap.add_argument("--alert", help="write a Markdown alert here when there are new events")
    ap.add_argument("--horizon", type=float, default=6.0, help="watch slates with a kickoff within this many hours")
    ap.add_argument("--entered", default=os.environ.get("ENTERED_SLATES", "main,sunmon"),
                    help="slate-key suffixes Alex enters (comma list); entry_plan.py says which ranks are entered")
    ap.add_argument("--now", help="override the clock (ISO, ET) for tests")
    ap.add_argument("--no-refresh", action="store_true", help="skip jobs/inactives.py")
    ap.add_argument("--no-suggest", action="store_true", help="skip the late_swap suggestion")
    ap.add_argument("--test-out", action="append", default=[], help="testing: treat this site_player_id as Out")
    ap.add_argument("--no-log", action="store_true", help="testing: don't write the run log")
    args = ap.parse_args()
    now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ET) if args.now else dt.datetime.now(ET)
    client = get_client(need_write=not args.dry_run)
    slates = active_slates(client, now, args.horizon)
    print(f"{now:%a %I:%M %p} ET: {len(slates)} slate(s) with lineups and a kickoff in the next {args.horizon:g}h: "
          + ", ".join(s["slate_key"] for s, _ in slates))
    if not slates:
        return
    if not args.no_refresh:
        for s, _ in slates:
            subprocess.run([sys.executable, os.path.join(HERE, "inactives.py"), "--slate-key", s["slate_key"]] + (["--dry-run"] if args.dry_run else []),
                           check=False, timeout=600)
    seen = logged_keys(client)
    fresh = []
    for s, games in slates:
        ev = new_events(scan(client, s, games, now, [x.strip() for x in args.entered.split(",") if x.strip()], set(args.test_out)), seen)
        if ev and not args.no_suggest:
            sug = suggest(s["slate_key"], [e["player"] for e in ev], now)
            for e in ev:
                e["suggested_swap"] = sug.get(e["player"], "")
        fresh += ev
    ent = [e for e in fresh if e["entered"] == "yes"]
    print(f"  {len(fresh)} new ruled-out player(s) in recorded lineups, {len(ent)} in entered lineups, "
          f"{sum(bool(e.get('suggested_swap')) for e in fresh)} with a late_swap pick (details in the run log)")
    if args.dry_run:
        for e in fresh:                                # local dry runs only: the workflow never passes --dry-run
            print(f"    {e['slate_key']}: {e['player']} ({e['team']} {e['position']}) {e['status']}, kickoff {e['kickoff_et']}, "
                  f"in {e['lineups']}{' (ENTERED)' if e['entered'] == 'yes' else ''}; swap -> {e.get('suggested_swap') or '-'}")
        return
    if not fresh:
        return
    if not args.no_log:
        log_events(fresh, now)
    if args.alert:
        open(args.alert, "w").write(alert_text(fresh, now))
    phone(fresh, now)


def phone_text(fresh, now) -> tuple[str, str, int]:
    """(title, body, priority) for the phone alert. Unlike the public issue comment, this names the players."""
    ent = [e for e in fresh if e["entered"] == "yes"]
    rows = sorted(fresh, key=lambda e: (e["entered"] != "yes", e["kickoff_et"], e["player"]))
    lines = [f"{'ENTERED ' if e['entered'] == 'yes' else ''}{e['player']} ({e['team']} {e['position']}) {e['status']}, "
             f"kickoff {e['kickoff_et']}, {e['slate_key']} {e['lineups']}"
             + (f"; swap -> {e['suggested_swap']}" if e.get("suggested_swap") else "") for e in rows]
    if ent:
        names = ", ".join(sorted({e["player"] for e in ent}))
        title = f"{ent[0]['status'] if len(ent) == 1 else 'Out'}: {names} in entered lineups"
        lines.append("Swap on DraftKings before kickoff. Nothing was changed.")
        return title, "\n".join(lines), 5
    return f"{len(fresh)} ruled out in recorded (not entered) lineups", "\n".join(lines), 3


def phone(fresh, now):
    try:
        from notify import send
        title, body, pri = phone_text(fresh, now)
        send(title, body, pri, tags="rotating_light" if pri == 5 else "warning")
    except Exception as e:                             # noqa: BLE001 - the phone alert is best-effort
        print(f"phone alert skipped: {e}", file=sys.stderr)


def alert_text(fresh, now) -> str:
    ent = [e for e in fresh if e["entered"] == "yes"]
    slates = sorted({e["slate_key"] for e in ent or fresh})
    head = (f"**Inactives watch, {now:%a %b %d %I:%M %p} ET:** {len(ent)} newly ruled-out player(s) in ENTERED lineups ({', '.join(slates)}). "
            "Check the swaps before kickoff." if ent else
            f"**Inactives watch, {now:%a %b %d %I:%M %p} ET:** {len(fresh)} newly ruled-out player(s) in recorded lineups, none in the entered lineups.")
    return head + "\n\nNames, lineups and late_swap's suggested replacements are in the run log (task_runs, task `inactives-watch`); ask Claude in the Sunday thread to read them. Nothing was changed.\n"


def logged_keys(client) -> set[tuple]:
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
    try:
        rows = client.table("task_runs").select("details").eq("task", TASK).gte("started_at", since).execute().data
    except Exception as e:                             # noqa: BLE001
        print(f"run log unreadable ({e}); every event counts as new", file=sys.stderr)
        return set()
    return {(e.get("slate_key"), e.get("site_player_id"), e.get("status")) for r in rows for e in ((r.get("details") or {}).get("events") or [])}


def log_events(fresh, now):
    ent = sum(e["entered"] == "yes" for e in fresh)
    path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "inactives_events.json")
    json.dump({"events": fresh}, open(path, "w"))
    run_id = (os.environ.get("GITHUB_RUN_ID", "") + "-" + os.environ.get("GITHUB_RUN_ATTEMPT", "")).strip("-") or now.strftime("%Y%m%d%H%M")
    cmd = [sys.executable, os.path.join(HERE, "runlog.py"), "--task", TASK, "--status", "warn" if ent else "ok", "--source", "github",
           "--summary", f"{len(fresh)} new ruled-out player(s) in recorded lineups, {ent} in entered lineups",
           "--run-id", run_id, "--details-file", path]
    subprocess.run(cmd, check=False, timeout=120)

if __name__ == "__main__":
    main()

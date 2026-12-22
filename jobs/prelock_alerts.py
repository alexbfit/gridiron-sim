"""Pre-lock weather and line-move alerts (research queue Q535). Information only: nothing here changes a lineup.

Before each lock, for every slate with recorded lineups and a kickoff in the next few hours, compare what the build saw with
what the board says now:
  * weather: outdoor games with forecast wind >= 15 mph or rain chance >= 60% (RM31: 15+ mph wind lands ~2.4 pts under),
  * lines: total moved >= 2.5 or spread moved >= 2 since the lineups were saved (games_history keeps the replaced lines),
  * our players: sim mean moved >= 20% since the build, for players in the entered lineups (slate_projections_history).
Sportsbook props are pulled once on Sunday morning (before the build), so they can't move after it; the sim mean is the
part of the board that picks up later news.

Games, weather and lines are public, so the alert names them. Which of OUR players moved is not: the alert gives a count
and the names go to the run log (task_runs, task 'prelock-alerts'), as in inactives_watch.py.

  python prelock_alerts.py --dry-run            # print everything (local only)
  python prelock_alerts.py --alert alert.md     # the workflow's call
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys

import entry_plan
from common import fetch_all, get_client
from inactives_watch import ET, HERE, active_slates, kickoff

TASK = "prelock-alerts"
WIND, POP, DTOT, DSPR, DMEAN = 15.0, 60, 2.5, 2.0, 0.20


def ts(x) -> dt.datetime:
    return dt.datetime.fromisoformat(str(x).replace("Z", "+00:00"))


def value_at(current: dict, history: list[dict], t: dt.datetime, cols) -> dict:
    """The row as it stood at time t: history rows hold the OLD values, archived when they were replaced. So the value
    current at t is the earliest archived copy with archived_at > t, or the live row if nothing was replaced after t."""
    later = sorted((h for h in history if ts(h["archived_at"]) > t), key=lambda h: ts(h["archived_at"]))
    src = later[0] if later else current
    return {c: src.get(c) for c in cols}


def game_flags(g: dict, then: dict) -> list[str]:
    out = []
    if (g.get("roof") or "outdoors") in ("outdoors", "open"):
        if (g.get("forecast_wind") or 0) >= WIND:
            out.append(f"wind {g['forecast_wind']:.0f} mph" + (f" (gusts {g['forecast_gust']:.0f})" if g.get("forecast_gust") else ""))
        if (g.get("forecast_pop") or 0) >= POP:
            out.append(f"rain chance {g['forecast_pop']:.0f}%")
    for col, lim, nm in (("total_line", DTOT, "total"), ("spread_line", DSPR, "spread")):
        a, b = then.get(col), g.get(col)
        if a is not None and b is not None and abs(float(b) - float(a)) >= lim:
            out.append(f"{nm} {float(a):g} -> {float(b):g}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--alert")
    ap.add_argument("--horizon", type=float, default=4.0)
    ap.add_argument("--entered", default=os.environ.get("ENTERED_SLATES", "main,sunmon"))
    ap.add_argument("--now")
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()
    now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ET) if args.now else dt.datetime.now(ET)
    client = get_client(need_write=False)
    slates = active_slates(client, now, args.horizon)
    print(f"{now:%a %I:%M %p} ET: {len(slates)} slate(s): " + ", ".join(s["slate_key"] for s, _ in slates))
    game_lines, mover_n, details = [], 0, []
    seen_games = set()
    for s, _ in slates:
        lus = fetch_all(client.table("slate_lineups").select("idx,player_ids,created_at").eq("slate_id", s["slate_id"]).eq("source", "claude")
                        .eq("contest", "gpp"), order="idx")
        if not lus:
            continue
        built = max(ts(r["created_at"]) for r in lus)
        games = fetch_all(client.table("games").select("game_id,home_team,away_team,gameday,gametime,roof,forecast_wind,forecast_gust,forecast_pop,"
                                                      "total_line,spread_line").in_("game_id", s.get("game_ids") or []), order="game_id")
        hist = fetch_all(client.table("games_history").select("game_id,archived_at,total_line,spread_line").in_("game_id", [g["game_id"] for g in games])
                         .gte("archived_at", built.isoformat()), order="hist_id")
        for g in games:
            ko = kickoff(g)
            if g["game_id"] in seen_games or not ko or ko <= now:
                continue
            seen_games.add(g["game_id"])
            fl = game_flags(g, value_at(g, [h for h in hist if h["game_id"] == g["game_id"]], built, ("total_line", "spread_line")))
            if fl:
                game_lines.append(f"{g['away_team']} @ {g['home_team']} ({ko:%I:%M %p}): " + "; ".join(fl))
        if not any(s["slate_key"].endswith("-" + x) for x in [e.strip() for e in args.entered.split(",") if e.strip()]):
            continue
        top = entry_plan.entered_n(s["slate_key"])
        ours = {p for r in lus if r["idx"] <= top for p in (r.get("player_ids") or [])}
        cur = {r["site_player_id"]: r for r in fetch_all(client.table("slate_projections").select("site_player_id,player_name,mean,method")
               .eq("slate_id", s["slate_id"]).eq("method", "sim").in_("site_player_id", list(ours)), order="site_player_id")}
        ph = fetch_all(client.table("slate_projections_history").select("site_player_id,mean,archived_at").eq("slate_id", s["slate_id"])
                       .eq("method", "sim").in_("site_player_id", list(ours)).gte("archived_at", built.isoformat()), order="hist_id")
        for pid, r in cur.items():
            old = value_at(r, [h for h in ph if h["site_player_id"] == pid], built, ("mean",))["mean"]
            if old and r.get("mean") is not None and float(old) > 2 and abs(float(r["mean"]) / float(old) - 1) >= DMEAN:
                mover_n += 1
                details.append({"slate_key": s["slate_key"], "player": r["player_name"], "site_player_id": pid,
                                "mean_at_build": round(float(old), 2), "mean_now": round(float(r["mean"]), 2),
                                "lineups": " ".join(f"#{x['idx']}" for x in lus if x["idx"] <= top and pid in (x.get("player_ids") or []))})
    for g in game_lines:
        print("  " + g)
    print(f"  {len(game_lines)} game flag(s); {mover_n} entered player(s) whose sim mean moved {DMEAN:.0%}+ since the build (details in the run log)")
    if args.dry_run:
        for d in details:
            print(f"    {d}")
        return
    if not game_lines and not mover_n:
        return
    if not args.no_log:
        path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "prelock.json")
        json.dump({"games": game_lines, "players": details}, open(path, "w"))
        subprocess.run([sys.executable, os.path.join(HERE, "runlog.py"), "--task", TASK, "--status", "warn" if mover_n else "ok", "--source", "github",
                        "--summary", f"{len(game_lines)} game flags, {mover_n} entered-player moves", "--details-file", path,
                        "--run-id", os.environ.get("GITHUB_RUN_ID", now.strftime("%Y%m%d%H%M"))], check=False, timeout=120)
    if args.alert:
        txt = [f"**Pre-lock check, {now:%a %b %d %I:%M %p} ET.**", ""]
        txt += [f"- {g}" for g in game_lines] or ["- No weather or line flags."]
        txt += ["", f"{mover_n} player(s) in the entered lineups had their sim mean move {DMEAN:.0%}+ since the lineups were saved"
                + (" (names in the run log, task `prelock-alerts`; ask Claude)." if mover_n else "."), "Information only: nothing was changed."]
        open(args.alert, "w").write("\n".join(txt) + "\n")
    try:                                               # phone alert: names the movers (never in the public issue)
        from notify import send
        body = [f"Line/weather: {g}" for g in game_lines]
        body += [f"{d['player']} sim {d['mean_at_build']} -> {d['mean_now']} ({d['slate_key']} {d['lineups']})" for d in details]
        send(f"Pre-lock check {now:%I:%M %p}: {len(game_lines)} game flag(s), {mover_n} entered mover(s)",
             "\n".join(body) + "\nInfo only: nothing was changed.", 4 if mover_n else 3, tags="chart_with_upwards_trend")
    except Exception as e:                             # noqa: BLE001
        print(f"phone alert skipped: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()

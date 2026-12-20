"""Phone alert for a finished workflow run (.github/workflows/notify-runs.yml, on workflow_run).

  failure  -> "FAILED: <workflow>" once per failure streak (a run that fails after an earlier failed run of the same
              workflow + branch stays quiet, so a 5-minute job that breaks doesn't buzz every 5 minutes), and a
              "recovered" note when it next succeeds. High priority 8 AM-midnight ET, low (no sound) overnight.
  success  -> "ready" alerts for the build workflows whose output Alex uploads (READY below).
Reads the run from the event payload (GITHUB_EVENT_PATH); branch and title text are only echoed, never executed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from notify import send  # noqa: E402

ET = ZoneInfo("America/New_York")
READY = {
    "showdown": "NFL Showdown lineups ready",
    "nba-showdown": "NBA Showdown lineups ready",
    "nba-daily": "NBA lineups ready (3 PM build)",
    "side-slate": "Side-slate lineups ready",
    "sunday-build": "Sunday build finished (files coming in the Sunday thread)",
}
QUIET_SUCCESS_BRANCH_PREFIX = "claude/project-thread-"     # thread test runs: failures only, no "ready" pings


def prev_conclusion(run: dict) -> str | None:
    """Conclusion of the previous completed run of the same workflow on the same branch (None if unknown)."""
    tok, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo:
        return None
    url = (f"https://api.github.com/repos/{repo}/actions/workflows/{run['workflow_id']}/runs"
           f"?status=completed&per_page=10&branch={urllib.request.quote(run.get('head_branch') or '')}")
    try:
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
        runs = json.load(urllib.request.urlopen(req, timeout=20)).get("workflow_runs", [])
    except Exception as e:                                # noqa: BLE001
        print(f"previous-run lookup failed: {e}")
        return None
    older = [r for r in runs if r["id"] != run["id"] and r["created_at"] <= run["created_at"] and r.get("conclusion") not in ("cancelled", "skipped")]
    return older[0]["conclusion"] if older else None


def decide(run: dict, prev: str | None, now: dt.datetime) -> tuple[str, str, int, str] | None:
    """-> (title, body, priority, tags) or None for no alert."""
    name, concl, branch = run.get("name") or "?", run.get("conclusion"), run.get("head_branch") or "?"
    where = f"{name} on {branch} ({run.get('event')}), run #{run.get('run_number')}"
    if concl in ("failure", "timed_out", "startup_failure"):
        if prev in ("failure", "timed_out", "startup_failure"):
            print(f"{where}: still failing, already alerted")
            return None
        day = 8 <= now.hour
        return (f"FAILED: {name}", f"{where} {concl} at {now:%a %I:%M %p} ET. Tap to open the run log.", 4 if day else 2, "x")
    if concl != "success":
        return None
    if prev in ("failure", "timed_out", "startup_failure"):
        return (f"Recovered: {name}", f"{where} succeeded again.", 2, "white_check_mark")
    if name in READY and not branch.startswith(QUIET_SUCCESS_BRANCH_PREFIX):
        return (READY[name], f"{where} finished {now:%a %I:%M %p} ET.", 4 if name in ("showdown", "nba-showdown", "sunday-build") else 3,
                "white_check_mark")
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--event", default=os.environ.get("GITHUB_EVENT_PATH"), help="workflow_run event JSON (default: $GITHUB_EVENT_PATH)")
    a = ap.parse_args(argv)
    if not a.event or not os.path.exists(a.event):
        print("no workflow_run event: nothing to do")
        return 0
    ev = json.load(open(a.event))
    run = ev.get("workflow_run") or {}
    if (run.get("head_repository") or {}).get("full_name") != os.environ.get("GITHUB_REPOSITORY"):
        print("run from another repository (fork): ignored")
        return 0
    concl = run.get("conclusion")
    prev = prev_conclusion(run) if concl in ("failure", "timed_out", "startup_failure", "success") else None
    d = decide(run, prev, dt.datetime.now(ET))
    if d:
        send(d[0], d[1], d[2], tags=d[3], click=run.get("html_url"))
    else:
        print(f"{run.get('name')} {concl}: no alert")
    return 0


if __name__ == "__main__":
    sys.exit(main())

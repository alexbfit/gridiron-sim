"""Phone alerts (push notifications) through ntfy (https://ntfy.sh, free, no account).

Alex installs the ntfy app (iPhone / Android) and subscribes to one private topic. Any job can then call
    from notify import send
    send("Out: Player X", "in 6 entered lineups, kickoff 1:00 PM", priority=5, tags="rotating_light")
or, from a workflow step,
    python jobs/notify.py --title "Showdown lineups ready" --file "$RUNNER_TEMP/alert.md" --priority 4 --click <url>

Where the topic comes from (the repository is public, so it never sits in a file here):
  1. env NTFY_TOPIC (a GitHub secret, if one is ever added), else
  2. Supabase table app_settings, key 'ntfy_topic' (service key only; RLS on, no policies), read with
     SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY, which every workflow already has.
No topic, or ntfy unreachable: print a line and return False. A phone alert must never fail the job that sends it.

The topic name works like a password: anyone who knows it can read the alerts. Alerts may carry player names
(they never go to this repo or a job log, only to ntfy and the phone).

Priorities (ntfy): 5 urgent (Out player in an ENTERED lineup, rebuild ready to upload), 4 high (build failed, data
still stale, rebuild ready), 3 default (info: pre-lock check, files ready), 2 low (overnight failures: no sound).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request

SERVER = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
MAX_BODY = 3800          # ntfy turns bodies over 4096 bytes into attachments
_topic_cache: list = []


def topic() -> str | None:
    if _topic_cache:
        return _topic_cache[0]
    t = (os.environ.get("NTFY_TOPIC") or "").strip() or None
    if not t:
        url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if url and key:
            try:
                req = urllib.request.Request(f"{url.rstrip('/')}/rest/v1/app_settings?key=eq.ntfy_topic&select=value",
                                             headers={"apikey": key, "Authorization": f"Bearer {key}"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    rows = json.load(r)
                t = (rows[0]["value"] or "").strip() if rows else None
            except Exception as e:                       # noqa: BLE001
                print(f"notify: topic lookup failed ({type(e).__name__})", file=sys.stderr)
    _topic_cache.append(t)
    return t


def plain(text: str) -> str:
    """Markdown -> phone text: drop **bold**, `code` and @mentions, collapse blank runs, cap the length."""
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", text or "")
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"(?m)^@\S+\s*$", "", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t if len(t.encode()) <= MAX_BODY else t.encode()[:MAX_BODY].decode(errors="ignore").rstrip() + " ..."


def _pri(x) -> int:
    try:
        return max(1, min(5, int(x)))
    except (TypeError, ValueError):
        return 3


def payload(top: str, title: str, body: str, priority: int = 3, tags=None, click: str | None = None) -> dict:
    p = {"topic": top, "title": plain(title)[:200], "message": plain(body) or plain(title), "priority": _pri(priority)}
    if tags:
        p["tags"] = [x.strip() for x in (tags.split(",") if isinstance(tags, str) else tags) if x.strip()]
    if click and click.startswith("https://"):
        p["click"] = click
    return p


def send(title: str, body: str = "", priority: int = 3, tags=None, click: str | None = None, dry: bool = False) -> bool:
    top = topic()
    if not top:
        print("notify: phone alerts off (no ntfy topic set)")
        return False
    p = payload(top, title, body, priority, tags, click)
    if dry or os.environ.get("NOTIFY_DRY") == "1":
        print(f"notify (dry): p{p['priority']} {p['title']} | {p['message'][:120]!r}")
        return True
    try:
        req = urllib.request.Request(SERVER, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r:
            ok = 200 <= r.status < 300
            mid = (json.loads(r.read() or b"{}") or {}).get("id", "?")
        print(f"notify: phone alert {'sent' if ok else 'refused'} (id {mid}, p{p['priority']}: {p['title']})")
        return ok
    except Exception as e:                               # noqa: BLE001 - never fail the caller
        print(f"notify: phone alert failed ({type(e).__name__}: {e})", file=sys.stderr)
        return False


def check_delivery(since: str = "10m") -> int | None:
    """How many messages ntfy has cached for the topic since `since` (proves the server accepted them). Counts only."""
    top = topic()
    if not top:
        return None
    try:
        with urllib.request.urlopen(f"{SERVER}/{top}/json?poll=1&since={since}", timeout=20) as r:
            ev = [json.loads(line) for line in r.read().decode().splitlines() if line.strip()]
        print(f"notify: poll returned {len(ev)} event(s): {sorted({e.get('event') for e in ev})}, ids {[e.get('id') for e in ev][-3:]}")
        return sum(1 for e in ev if e.get("event") == "message")
    except Exception as e:                               # noqa: BLE001
        print(f"notify: delivery check failed ({type(e).__name__})", file=sys.stderr)
        return None


def run_url() -> str | None:
    """Link to the current GitHub Actions run, for click-through."""
    s, r, i = os.environ.get("GITHUB_SERVER_URL"), os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_RUN_ID")
    return f"{s}/{r}/actions/runs/{i}" if s and r and i else None


def repo_link(path) -> str:
    """https link to a repo path on main (the workflows commit their outputs there right after the job step)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rel = os.path.relpath(os.path.abspath(str(path)), root).replace(os.sep, "/")
    return f"https://github.com/{os.environ.get('GITHUB_REPOSITORY') or 'alexbfit/gridiron-sim'}/tree/main/{rel}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title")
    ap.add_argument("--check-delivery", action="store_true", help="count the alerts ntfy holds for the topic from the last 10 min")
    ap.add_argument("--message", default="")
    ap.add_argument("--file", help="read the message from this file (Markdown is flattened); missing or empty = nothing sent")
    ap.add_argument("--priority", default="3", help="1-5; anything else = 3")
    ap.add_argument("--tags", default="")
    ap.add_argument("--click", help="https link opened when the alert is tapped (default: this Actions run)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.check_delivery:
        print(f"notify: ntfy holds {check_delivery()} alert(s) for the topic from the last 10 minutes")
        return 0
    if not a.title:
        ap.error("--title is required")
    body = a.message
    if a.file:
        if not os.path.exists(a.file) or not os.path.getsize(a.file):
            print("notify: nothing to send")
            return 0
        body = open(a.file, encoding="utf-8").read()
    send(a.title, body, a.priority, a.tags, a.click or run_url(), dry=a.dry_run)
    return 0                                             # always 0: alerts are best-effort


if __name__ == "__main__":
    sys.exit(main())

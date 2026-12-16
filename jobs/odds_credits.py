"""
Odds API credit ledger (researcher Q674, info only).

Every Odds API caller passes each response's headers to note(); at process exit one row per caller is written:
  * appended to data/odds_credits.csv (time_utc, caller, workflow, run, calls, spent, used, remaining) - committed by the
    workflows that commit data/, kept in the runner's checkout otherwise;
  * logged to the run log (task_runs, task 'odds-credits', one row per caller per run; status warn under LOW credits),
    which the dashboard's ops panel and the Supabase connector read.
"spent" sums x-requests-last (the cost the API reports per call) and falls back to the drop in x-requests-remaining.
Written on GitHub runs only (not under pytest). Never fatal: a failed write prints a note.

  python jobs/odds_credits.py --show          # last 20 ledger rows from data/odds_credits.csv
"""
from __future__ import annotations

import argparse
import atexit
import csv
import datetime as dt
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "data" / "odds_credits.csv"
FIELDS = ["time_utc", "caller", "workflow", "run", "calls", "spent", "used", "remaining"]
LOW = 500

_state: dict[str, dict] = {}


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def note(headers, caller: str, endpoint: str = "") -> None:
    """Record one Odds API response (headers: a mapping with .get). Safe with None."""
    if headers is None:
        return
    s = _state.get(caller)
    if s is None:
        s = _state[caller] = {"calls": 0, "spent": 0, "first_remaining": None, "remaining": None, "used": None, "endpoints": {}}
        if len(_state) == 1:
            atexit.register(_at_exit)
    rem, used, last = _int(headers.get("x-requests-remaining")), _int(headers.get("x-requests-used")), _int(headers.get("x-requests-last"))
    s["calls"] += 1
    if last is not None:
        s["spent"] += last
    elif rem is not None and s["remaining"] is not None:
        s["spent"] += max(0, s["remaining"] - rem)
    if s["first_remaining"] is None:
        s["first_remaining"] = rem
    if rem is not None:
        s["remaining"] = rem
    if used is not None:
        s["used"] = used
    if endpoint:
        key = endpoint.split("?")[0].strip("/").split("/")[-1] or endpoint
        s["endpoints"][key] = s["endpoints"].get(key, 0) + 1


def rows(now=None) -> list[dict]:
    now = now or dt.datetime.now(dt.timezone.utc)
    run = f"{os.environ.get('GITHUB_RUN_ID', '')}-{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}" if os.environ.get("GITHUB_RUN_ID") else "local"
    wf = os.environ.get("GITHUB_WORKFLOW", "")
    return [{"time_utc": now.strftime("%Y-%m-%dT%H:%MZ"), "caller": c, "workflow": wf, "run": run, "calls": s["calls"],
             "spent": s["spent"], "used": "" if s["used"] is None else s["used"],
             "remaining": "" if s["remaining"] is None else s["remaining"]} for c, s in _state.items() if s["calls"]]


def _at_exit():
    # GitHub runs only: tests (pytest loaded) and local runs never touch the ledger or the run log
    if os.environ.get("GITHUB_ACTIONS") == "true" and "pytest" not in sys.modules:
        flush()


def flush(path: Path | None = None, log_run=True) -> list[dict]:
    out = rows()
    if not out:
        return out
    path = Path(path or LEDGER)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists() or path.stat().st_size == 0
        with open(path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerows(out)
    except Exception as e:
        print(f"(odds credit ledger not written: {e})", file=sys.stderr)
    for r in out:
        rem = _int(r["remaining"])
        msg = f"odds credits: {r['caller']} spent {r['spent']} on {r['calls']} calls; {r['remaining'] or '?'} left"
        print(msg + ("  ** LOW **" if rem is not None and rem < LOW else ""), file=sys.stderr)
        if log_run:
            try:
                import runlog
                runlog.log("odds-credits", "warn" if rem is not None and rem < LOW else "ok", msg,
                           details={**r, "endpoints": _state[r["caller"]]["endpoints"]},
                           run_id=f"{runlog.default_run_id()}-{r['caller']}"[:80])
            except Exception as e:
                print(f"(odds credit run log not written: {e})", file=sys.stderr)
    _state.clear()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args(argv)
    if not LEDGER.exists():
        print("no ledger yet (data/odds_credits.csv)")
        return 0
    rs = list(csv.DictReader(open(LEDGER)))
    for r in rs[-a.n:]:
        print(f"{r['time_utc']}  {r['caller']:<14} {r['workflow'][:22]:<22} calls {r['calls']:>3}  spent {r['spent']:>4}  left {r['remaining']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

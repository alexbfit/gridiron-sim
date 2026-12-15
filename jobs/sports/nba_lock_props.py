"""NBA props re-pull near lock, save-only: is a later props pull worth it?

The nightly build projects from props pulled around 3 PM ET; first tip is usually 7 PM. Minutes are the big unknown in an
NBA projection (knowing actual minutes would lift the within-slate rank correlation from .80 to .89), and the only source
of better minutes is later information: starters, scratches, re-posted lines. This job measures that. It changes no lineup.

    python jobs/sports/nba_lock_props.py --date 2026-12-14          # snapshot (if inside the window) + grade

snapshot  When the slate folder has salaries and the 3 PM projections.csv, no lock/projections.csv yet, and the time is
          inside [first tip - 75 min, first tip - 5 min], run the same props pipeline again into
          data/sports/nba/<date>/lock/ (projections.csv, props_raw.json, projections_info.json). One pull per slate:
          6 Odds API credits per game. Skipped when fewer than --min-credits remain (NFL Sunday has priority).
grade     For every slate folder with actuals.csv and both projection files, one row in data/sports/nba/lock_grade.csv:
          Spearman / Pearson / MAE vs actual DK points for the 3 PM and the near-lock projections (same players),
          how many players changed source, and the mean absolute move.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import norm_name  # noqa: E402
from sports import props_nba  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data" / "sports" / "nba"
WINDOW = (75, 5)            # minutes before the first tip: open, close
GRADE_HEADER = ["date", "games", "players", "sp_3pm", "sp_lock", "pe_3pm", "pe_lock", "mae_3pm", "mae_lock",
                "moved_avg", "moved_3plus", "only_3pm", "only_lock", "lock_pulled_min_before_tip"]


def first_tip(dk_path: Path) -> dt.datetime | None:
    rows = list(csv.DictReader(open(dk_path, encoding="utf-8-sig")))
    starts = [s for _, _, s in props_nba.dk_games(rows).values() if s]
    return min(starts) if starts else None


def in_window(now: dt.datetime, tip: dt.datetime, window=WINDOW) -> bool:
    mins = (tip - now).total_seconds() / 60.0
    return window[1] <= mins <= window[0]


def credits_left() -> int | None:
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        return None
    try:
        _, remaining, _ = props_nba.odds_api_get("events", {"apiKey": key})
        return int(remaining) if remaining is not None else None
    except Exception:  # noqa: BLE001
        return None


def snapshot(date: str, now: dt.datetime | None = None, min_credits: int = 3000, window=WINDOW, log=print, run=None, credits=credits_left) -> str:
    """Returns a one-word outcome: saved | exists | no-slate | outside-window | low-credits | failed."""
    folder = BASE / date
    dk = folder / f"DKSalaries_NBA_{date}.csv"
    if not dk.exists() or not (folder / "projections.csv").exists():
        return "no-slate"
    out = folder / "lock" / "projections.csv"
    if out.exists():
        return "exists"
    tip = first_tip(dk)
    now = now or dt.datetime.now(props_nba.ET)
    if tip is None or not in_window(now, tip, window):
        return "outside-window"
    left = credits()
    if left is not None and left < min_credits:
        log(f"  near-lock props skipped: {left} Odds API credits left (< {min_credits})")
        return "low-credits"
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        info = (run or props_nba.run)(str(dk), str(out), date=date, log=log)
    except Exception as e:  # noqa: BLE001
        log(f"  near-lock props failed: {e}")
        return "failed"
    info["pulled_at"] = now.isoformat()
    info["min_before_tip"] = round((tip - now).total_seconds() / 60.0, 1)
    json.dump(info, open(out.with_name("projections_info.json"), "w"), indent=1, default=str)
    log(f"  near-lock props saved {info['min_before_tip']} min before tip -> {out}")
    try:  # timestamped minutes log (info only, Q632)
        from sports.nba_minutes_grade import log_minutes
        log_minutes(folder, "lock", out, now)
    except Exception as e:  # noqa: BLE001
        log(f"  minutes log failed: {e}")
    return "saved"


def _proj(path: Path) -> dict:
    return {norm_name(r["name"]): (float(r["proj"]), r.get("source") or "") for r in csv.DictReader(open(path, encoding="utf-8")) if r.get("proj")}


def _spearman(a, b) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def grade_one(folder: Path) -> dict | None:
    """3 PM vs near-lock projections against actual DK points, on players projected by both (a player in neither the box
    score nor actuals.csv scored 0: a projected player who sat is part of the miss)."""
    a, b = _proj(folder / "projections.csv"), _proj(folder / "lock" / "projections.csv")
    act = {norm_name(r["name"]): float(r["dk"]) for r in csv.DictReader(open(folder / "actuals.csv", encoding="utf-8"))}
    names = sorted(set(a) & set(b))
    if len(names) < 8:
        return None
    x, y = np.array([a[n][0] for n in names]), np.array([b[n][0] for n in names])
    z = np.array([act.get(n, 0.0) for n in names])
    info = {}
    try:
        info = json.load(open(folder / "lock" / "projections_info.json"))
    except Exception:  # noqa: BLE001
        pass
    r3 = lambda v: round(float(v), 3)
    return dict(date=folder.name, games=info.get("games", ""), players=len(names), sp_3pm=r3(_spearman(x, z)), sp_lock=r3(_spearman(y, z)),
                pe_3pm=r3(np.corrcoef(x, z)[0, 1]), pe_lock=r3(np.corrcoef(y, z)[0, 1]), mae_3pm=r3(np.abs(x - z).mean()),
                mae_lock=r3(np.abs(y - z).mean()), moved_avg=r3(np.abs(y - x).mean()), moved_3plus=int((np.abs(y - x) >= 3).sum()),
                only_3pm=len(set(a) - set(b)), only_lock=len(set(b) - set(a)), lock_pulled_min_before_tip=info.get("min_before_tip", ""))


def grade(log=print) -> list[dict]:
    """Rewrite lock_grade.csv from every gradeable slate folder (cheap, idempotent)."""
    rows = []
    for folder in sorted(p for p in BASE.glob("20??-??-??") if p.is_dir()):
        if all((folder / f).exists() for f in ("projections.csv", "actuals.csv")) and (folder / "lock" / "projections.csv").exists():
            try:
                r = grade_one(folder)
            except Exception as e:  # noqa: BLE001
                log(f"  lock grade {folder.name} failed: {e}")
                r = None
            if r:
                rows.append(r)
    if rows:
        with open(BASE / "lock_grade.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=GRADE_HEADER)
            w.writeheader(); w.writerows(rows)
        d = np.array([r["sp_lock"] - r["sp_3pm"] for r in rows])
        log(f"  lock grade: {len(rows)} slates, near-lock minus 3 PM Spearman {d.mean():+.3f} (wins {int((d > 0).sum())}/{len(d)})")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="slate date (ET); default today")
    ap.add_argument("--min-credits", type=int, default=3000, help="skip the pull when fewer Odds API credits remain")
    ap.add_argument("--force", action="store_true", help="ignore the time window (manual test)")
    a = ap.parse_args(argv)
    date = a.date or dt.datetime.now(props_nba.ET).date().isoformat()
    res = snapshot(date, min_credits=a.min_credits, window=(10 ** 6, -10 ** 6) if a.force else WINDOW)
    print(f"near-lock props {date}: {res}")
    grade()


if __name__ == "__main__":
    main()

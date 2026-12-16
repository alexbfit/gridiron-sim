"""NBA predicted-minutes log + grader (info only; changes no projection or lineup). Roadmap Q632, 12/15.

Minutes are where our no-props NBA projections trail SaberSim's. On the held-out 2025-27 bench, players who played: r .21-.25 for
ours vs .42 for SS, and inside an SS-minutes bucket ours is ~0 (research/nba/projx/q596). To find out whether a minutes model fed by
news can close that, we first need a history of what we predicted and when. This module provides it:

  log      append one timestamped row per player (name, team, salary, predicted minutes, proj, source) from a projections.csv to
           data/sports/nba/<date>/minutes_log.csv. Called by nba_daily after the 3 PM props step (stage "3pm") and by
           nba_lock_props after the near-lock pull (stage "lock").
  grade    (also writes proj_grade.csv: DK projection vs actual DK, Q571, see grade_proj below)
  grade    for every slate folder with actuals.csv, one row per stage (3pm, lock) and minutes bucket in
           data/sports/nba/minutes_grade.csv: n, MAE, bias, Spearman of predicted vs ESPN box minutes, and how many predicted
           players did not play (a projected player missing from the box score played 0). Rewritten each run (idempotent).

    python jobs/sports/nba_minutes_grade.py grade
    python jobs/sports/nba_minutes_grade.py log --date 2026-12-15 --stage 3pm
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import norm_name  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data" / "sports" / "nba"
LOG_HEADER = ["ts_utc", "stage", "name", "team", "salary", "minutes", "proj", "source"]
GRADE_HEADER = ["date", "stage", "bucket", "n", "played", "mae", "bias", "spearman", "pred_avg", "act_avg"]
BUCKETS = (("all", 0.0, 99.0), ("fringe <12", 0.0, 12.0), ("bench 12-24", 12.0, 24.0), ("rotation 24+", 24.0, 99.0))
STAGES = (("3pm", "projections.csv"), ("lock", "lock/projections.csv"))


def _f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def log_minutes(folder: Path, stage: str, proj_csv: Path | None = None, now: dt.datetime | None = None) -> int:
    """Append this projection file's minutes to <folder>/minutes_log.csv. Returns rows written (0 if no minutes column)."""
    src = proj_csv or folder / dict(STAGES).get(stage, "projections.csv")
    if not src.exists():
        return 0
    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    if not rows or "minutes" not in rows[0]:
        return 0
    ts = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = folder / "minutes_log.csv"
    new = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_HEADER)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(dict(ts_utc=ts, stage=stage, name=r.get("name"), team=r.get("team"), salary=r.get("salary"),
                            minutes=r.get("minutes"), proj=r.get("proj"), source=r.get("source")))
    return len(rows)


def _spearman(a, b) -> float:
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def grade_one(folder: Path) -> list[dict]:
    act = {norm_name(r["name"]): _f(r.get("minutes")) or 0.0 for r in csv.DictReader(open(folder / "actuals.csv", encoding="utf-8"))}
    out = []
    for stage, rel in STAGES:
        p = folder / rel
        if not p.exists():
            continue
        pred = {}
        for r in csv.DictReader(open(p, encoding="utf-8")):
            m = _f(r.get("minutes"))
            if m is not None and m > 0:
                pred[norm_name(r["name"])] = m
        if len(pred) < 8:
            continue
        names = sorted(pred)
        x = np.array([pred[n] for n in names]); y = np.array([act.get(n, 0.0) for n in names])
        for label, lo, hi in BUCKETS:
            k = (x >= lo) & (x < hi)
            if k.sum() < 3:
                continue
            xs, ys = x[k], y[k]
            r3 = lambda v: round(float(v), 3)
            out.append(dict(date=folder.name, stage=stage, bucket=label, n=int(k.sum()), played=r3((ys > 0).mean()),
                            mae=r3(np.abs(xs - ys).mean()), bias=r3((xs - ys).mean()), spearman=r3(_spearman(xs, ys)),
                            pred_avg=r3(xs.mean()), act_avg=r3(ys.mean())))
    return out


def grade(log=print) -> list[dict]:
    """Rewrite minutes_grade.csv from every slate folder with actuals.csv (cheap, idempotent)."""
    rows = []
    for folder in sorted(p for p in BASE.glob("20??-??-??") if p.is_dir()):
        if not (folder / "actuals.csv").exists():
            continue
        try:
            rows += grade_one(folder)
        except Exception as e:  # noqa: BLE001
            log(f"  minutes grade {folder.name} failed: {e}")
    if rows:
        with open(BASE / "minutes_grade.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=GRADE_HEADER)
            w.writeheader(); w.writerows(rows)
        for stage, _ in STAGES:
            s = [r for r in rows if r["stage"] == stage and r["bucket"] == "all"]
            if s:
                log(f"  minutes grade {stage}: {len(s)} slates, MAE {np.mean([r['mae'] for r in s]):.2f}, "
                    f"Spearman {np.nanmean([r['spearman'] for r in s]):.3f}")
    return rows


PROJ_HEADER = ["date", "stage", "group", "n", "spearman", "mae", "bias", "dnp_misses", "props_share", "roll7_spearman", "flag"]
ROLL, FLAG_BELOW = 7, 0.60


def proj_grade_one(folder: Path) -> list[dict]:
    """Projected vs actual DK for the 3 PM and lock files. Groups: all, by predicted-minutes bucket, props vs fallback.
    A projected player missing from the box score scored 0. dnp_misses = projected 10+ DK and played 0 minutes."""
    act = {}
    for r in csv.DictReader(open(folder / "actuals.csv", encoding="utf-8")):
        act[norm_name(r["name"])] = (_f(r.get("dk")) or 0.0, _f(r.get("minutes")) or 0.0)
    out = []
    for stage, rel in STAGES:
        p = folder / rel
        if not p.exists():
            continue
        rows = [r for r in csv.DictReader(open(p, encoding="utf-8")) if (_f(r.get("proj")) or 0) > 0]
        if len(rows) < 8:
            continue
        x = np.array([_f(r["proj"]) for r in rows])
        y = np.array([act.get(norm_name(r["name"]), (0.0, 0.0))[0] for r in rows])
        mins = np.array([act.get(norm_name(r["name"]), (0.0, 0.0))[1] for r in rows])
        pm = np.array([_f(r.get("minutes")) or 0.0 for r in rows])
        src = np.array([(r.get("source") or "") for r in rows])
        has_props = np.array([s_.startswith("props") for s_ in src])
        groups = [("all", np.ones(len(rows), bool)), ("props", has_props), ("no props", ~has_props)]
        if (pm > 0).any():   # older files have no minutes column
            groups += [(f"min {lab}", (pm >= lo) & (pm < hi)) for lab, lo, hi in BUCKETS[1:]]
        for g, k in groups:
            if k.sum() < 5:
                continue
            r3 = lambda v: round(float(v), 3)
            out.append(dict(date=folder.name, stage=stage, group=g, n=int(k.sum()), spearman=r3(_spearman(x[k], y[k])),
                            mae=r3(np.abs(x[k] - y[k]).mean()), bias=r3((x[k] - y[k]).mean()),
                            dnp_misses=int(((x[k] >= 10) & (mins[k] <= 0)).sum()), props_share=r3(has_props[k].mean()),
                            roll7_spearman="", flag=""))
    return out


def grade_proj(log=print) -> list[dict]:
    """Rewrite proj_grade.csv; the rolling 7-slate Spearman (3 PM, all players) flags LOW under .60."""
    rows = []
    for folder in sorted(p for p in BASE.glob("20??-??-??") if p.is_dir()):
        if (folder / "actuals.csv").exists():
            try:
                rows += proj_grade_one(folder)
            except Exception as e:  # noqa: BLE001
                log(f"  proj grade {folder.name} failed: {e}")
    head = [r for r in rows if r["stage"] == "3pm" and r["group"] == "all"]
    for i, r in enumerate(head):
        win = [h["spearman"] for h in head[max(0, i - ROLL + 1): i + 1] if h["spearman"] == h["spearman"]]
        if win:
            r["roll7_spearman"] = round(float(np.mean(win)), 3)
            r["flag"] = "LOW" if len(win) >= 3 and r["roll7_spearman"] < FLAG_BELOW else ""
    if rows:
        with open(BASE / "proj_grade.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=PROJ_HEADER)
            w.writeheader(); w.writerows(rows)
        if head:
            last = head[-1]
            log(f"  proj grade: {len(head)} slates, last {last['date']} Spearman {last['spearman']}, rolling-{ROLL} {last['roll7_spearman']} {last['flag']}")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["log", "grade"])
    ap.add_argument("--date")
    ap.add_argument("--stage", default="3pm", choices=[s for s, _ in STAGES])
    a = ap.parse_args(argv)
    if a.cmd == "log":
        if not a.date:
            raise SystemExit("--date is required for log")
        print(f"{log_minutes(BASE / a.date, a.stage)} rows logged")
    else:
        grade(); grade_proj()


if __name__ == "__main__":
    main()

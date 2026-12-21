"""NBA props re-pull near lock, save-only: is a later props pull worth it?

The nightly build projects from props pulled around 3 PM ET; first tip is usually 7 PM. Minutes are the big unknown in an
NBA projection (knowing actual minutes would lift the within-slate rank correlation from .80 to .89), and the only source
of better minutes is later information: starters, scratches, re-posted lines. This job measures that. It changes no lineup.

    python jobs/sports/nba_lock_props.py --date 2026-12-14          # snapshot (if inside the window) + grade

snapshot  When the slate folder has salaries and the 3 PM projections.csv, no lock/projections.csv yet, and the time is
          inside [first tip - 75 min, first tip - 5 min], run the same props pipeline again into
          data/sports/nba/<date>/lock/ (projections.csv, props_raw.json, projections_info.json). One pull per slate:
          6 Odds API credits per game. Skipped when fewer than --min-credits remain (NFL Sunday has priority).
rebuild   Right after a saved snapshot: the 20 lineups again from the near-lock projections, with the same builder settings
          as the 3 PM build, minus every player DK (news_state.json from the watcher run just before) or NBA.com
          (feeds_log.csv, roster Inactive) lists as out or doubtful at that moment -> lock/lineups.csv (DK upload format),
          lock/lineups.txt, lock/README.md (what changed vs the 3 PM lineups) and a NEAR-LOCK REBUILD line in news.md.
          The 3 PM lineups.csv is never touched: entering the rebuilt set is a manual re-upload.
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
LOW_CREDITS = 500           # warn in news.md below this many Odds API credits
OUT_STATUS = {"O", "OUT", "INJ", "SUSP", "D"}
GRADE_HEADER = ["date", "games", "players", "sp_3pm", "sp_lock", "pe_3pm", "pe_lock", "mae_3pm", "mae_lock",
                "moved_avg", "moved_3plus", "only_3pm", "only_lock", "lock_pulled_min_before_tip",
                "lu_mean_3pm", "lu_mean_lock", "lu_best_3pm", "lu_best_lock"]


def first_tip(dk_path: Path) -> dt.datetime | None:
    rows = list(csv.DictReader(open(dk_path, encoding="utf-8-sig")))
    starts = [s for _, _, s in props_nba.dk_games(rows).values() if s]
    return min(starts) if starts else None


def in_window(now: dt.datetime, tip: dt.datetime, window=WINDOW) -> bool:
    mins = (tip - now).total_seconds() / 60.0
    return window[1] <= mins <= window[0]


def _nm(s: str) -> str:
    return norm_name(s or "")


def out_now(folder: Path) -> dict[str, str]:
    """{normalized name: why} for players out at this moment: DK status (watcher's news_state.json) Out/Doubtful, or
    NBA.com roster status Inactive (latest feeds_log.csv row per player)."""
    out = {}
    try:
        st = json.load(open(folder / "news_state.json"))
        for p in (st.get("players") or {}).values():
            if (p.get("status") or "").upper() in OUT_STATUS:
                out[_nm(p.get("name"))] = f"DK {p['status'].upper()}"
    except Exception:  # noqa: BLE001
        pass
    f = folder / "feeds_log.csv"
    if f.exists():
        last = {}
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r.get("source") == "nba_lineups":
                last[_nm(r.get("player"))] = r
        for k, r in last.items():
            if (r.get("roster_status") or "").lower() == "inactive":
                out.setdefault(k, "NBA.com inactive")
    return out


def starters_now(folder: Path) -> set[str]:
    """Normalized names NBA.com lists as Expected/Confirmed starters (latest feeds_log.csv row) whose DK status is clean
    (not Out/Doubtful/Questionable). Passed to the props run so a late-cleared star without a line keeps his fallback."""
    f = folder / "feeds_log.csv"
    if not f.exists():
        return set()
    last = {}
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r.get("source") == "nba_lineups":
            last[_nm(r.get("player"))] = r
    dk = {}
    try:
        for p in (json.load(open(folder / "news_state.json")).get("players") or {}).values():
            dk[_nm(p.get("name"))] = (p.get("status") or "").upper()
    except Exception:  # noqa: BLE001
        pass
    return {k for k, r in last.items() if str(r.get("starter")) == "1" and (r.get("lineup_status") or "") in ("Expected", "Confirmed")
            and (r.get("roster_status") or "").lower() != "inactive" and dk.get(k, "") not in OUT_STATUS | {"Q", "GTD", "DTD"}}


def _lineup_sets(path: Path) -> list[frozenset]:
    if not path.exists():
        return []
    rows = list(csv.reader(open(path, encoding="utf-8")))
    return [frozenset(r) for r in rows[1:] if r]


def rebuild(date: str, log=print, build=None) -> str:
    """Near-lock lineups from lock/projections.csv. Returns: built | no-lock | no-3pm | failed | exists."""
    folder = BASE / date
    lock_dir = folder / "lock"
    proj = lock_dir / "projections.csv"
    dk = folder / f"DKSalaries_NBA_{date}.csv"
    if not proj.exists() or not dk.exists():
        return "no-lock"
    if not (folder / "lineups.csv").exists():
        return "no-3pm"
    if (lock_dir / "lineups.csv").exists():
        return "exists"
    outs = out_now(folder)
    projected = {_nm(r["name"]) for r in csv.DictReader(open(proj, encoding="utf-8")) if r.get("proj")}
    names = {_nm(r.get("Name")): r.get("Name") for r in csv.DictReader(open(dk, encoding="utf-8-sig"))}
    excl = sorted(names[k] for k in outs if k in projected and k in names)
    from sports import nba_daily as nd
    games = 0
    try:
        games = int(json.load(open(proj.with_name("projections_info.json"))).get("games") or 0)
    except Exception:  # noqa: BLE001
        pass
    rank, max_exp = nd.slate_settings(games, None, None)
    d = nd.DEFAULTS
    a = argparse.Namespace(n=d["n"], sims=d["sims"], rank=rank, max_exp=max_exp, min_uniq=d["min_uniq"], candidates=d["candidates"],
                           ctx=d["ctx"], own_tie=d["own_tie"], stack=d["stack"], seed=None, lock=[], exclude=excl, allow_guard=False)
    lines = folder / "lines.csv"
    try:
        (build or nd.step_lineups)(dk, proj, lock_dir, a, log, lines if lines.exists() else None)
    except BaseException as e:  # noqa: BLE001  (step_lineups raises SystemExit on a failed build)
        log(f"  near-lock rebuild failed: {e}")
        return "failed"
    old, new = _lineup_sets(folder / "lineups.csv"), _lineup_sets(lock_dir / "lineups.csv")
    changed = sum(1 for L in new if L not in set(old))
    byid = {}
    for r in csv.DictReader(open(dk, encoding="utf-8-sig")):
        byid[(r.get("ID") or "").strip()] = r.get("Name") or ""
    cnt = lambda sets: {pid: sum(pid in L for L in sets) for L in sets for pid in L}
    co, cn = cnt(old), cnt(new)
    moves = sorted(((cn.get(p, 0) - co.get(p, 0), byid.get(p, p)) for p in set(co) | set(cn)), key=lambda x: (-abs(x[0]), x[1]))
    moves = [m for m in moves if m[0]][:12]
    info = {}
    try:
        info = json.load(open(proj.with_name("projections_info.json")))
    except Exception:  # noqa: BLE001
        pass
    md = [f"# NBA {date} near-lock rebuild", "",
          f"- Props re-pulled {info.get('min_before_tip', '?')} min before the first tip ({info.get('pulled_at', '?')}); "
          f"same builder settings as the 3 PM build (rank {rank}, max exposure {max_exp}, stack {d['stack']}).",
          f"- Ruled out at rebuild time and removed: {', '.join(f'{names[k]} ({outs[k]})' for k in outs if k in projected and k in names) or 'none'}",
          f"- {changed} of {len(new)} lineups differ from the 3 PM set (lineups.csv). Re-upload lock/lineups.csv to use them.", "",
          "## Exposure changes (lineups, near-lock minus 3 PM)", ""] + [f"- {n}: {dlt:+d}" for dlt, n in moves]
    (lock_dir / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    try:
        now = dt.datetime.now(props_nba.ET)
        with open(folder / "news.md", "a", encoding="utf-8") as f:
            f.write(f"- {now:%I:%M %p} **NEAR-LOCK REBUILD** ready: {changed} of {len(new)} lineups changed -> lock/lineups.csv"
                    + (f" (top moves: {', '.join(f'{n} {dlt:+d}' for dlt, n in moves[:5])})" if moves else "") + "\n")
    except Exception:  # noqa: BLE001
        pass
    log(f"  near-lock rebuild: {changed} of {len(new)} lineups changed -> {lock_dir / 'lineups.csv'}")
    if changed:                                        # phone alert (best-effort): only when the near-lock set differs
        try:
            from notify import send, repo_link
            send(f"NBA near-lock rebuild: {changed} of {len(new)} lineups changed",
                 "\n".join(md[2:5]) + ("\nTop moves: " + ", ".join(f"{n} {dlt:+d}" for dlt, n in moves[:6]) if moves else ""),
                 4, tags="basketball", click=repo_link(lock_dir))
        except Exception as e:  # noqa: BLE001
            log(f"  phone alert skipped: {e}")
    return "built"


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
        keep = starters_now(folder)
        info = (run or props_nba.run)(str(dk), str(out), date=date, log=log, keep_no_props=keep)
    except Exception as e:  # noqa: BLE001
        log(f"  near-lock props failed: {e}")
        return "failed"
    info["pulled_at"] = now.isoformat()
    try:
        rem = int(info.get("remaining")) if info.get("remaining") not in (None, "") else None
    except (TypeError, ValueError):
        rem = None
    if rem is not None and rem < LOW_CREDITS:
        log(f"  WARNING: only {rem} Odds API credits left")
        with open(folder / "news.md", "a", encoding="utf-8") as f:
            f.write(f"- **WARNING: only {rem} Odds API credits left** (near-lock pull)\n")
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
    lu = {}
    try:   # actual DK points of the 3 PM and the near-lock lineups (when both were built)
        dk = folder / f"DKSalaries_NBA_{folder.name}.csv"
        idn = {(r.get("ID") or "").strip(): norm_name(r.get("Name") or "") for r in csv.DictReader(open(dk, encoding="utf-8-sig"))}
        for tag, f in (("3pm", folder / "lineups.csv"), ("lock", folder / "lock" / "lineups.csv")):
            sc = [sum(act.get(idn.get(x, ""), 0.0) for x in L) for L in _lineup_sets(f)]
            if sc:
                lu[f"lu_mean_{tag}"], lu[f"lu_best_{tag}"] = round(float(np.mean(sc)), 2), round(float(max(sc)), 2)
    except Exception:  # noqa: BLE001
        pass
    return lu | dict(date=folder.name, games=info.get("games", ""), players=len(names), sp_3pm=r3(_spearman(x, z)), sp_lock=r3(_spearman(y, z)),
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
    ap.add_argument("--no-rebuild", action="store_true", help="save the near-lock props only, no lineups")
    a = ap.parse_args(argv)
    date = a.date or dt.datetime.now(props_nba.ET).date().isoformat()
    res = snapshot(date, min_credits=a.min_credits, window=(10 ** 6, -10 ** 6) if a.force else WINDOW)
    print(f"near-lock props {date}: {res}")
    if res == "saved" and not a.no_rebuild:
        print(f"near-lock rebuild {date}: {rebuild(date)}")
    grade()


if __name__ == "__main__":
    main()

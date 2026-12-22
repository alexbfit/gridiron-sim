"""
Battle Royale weekly update: learn from each finished week, then re-tune what the draft board runs.

Runs every night (it only does work when there is something new). For each week of the season that has stored
sims and graded results and is not in the ledger yet (or was logged before it was graded):

  1. Strategy lab on that week (battle_royale_lab.run_week): the fixed strategies and every pick-engine variant,
     drafted from every seat, scored in the sims and on what actually happened. Rows go to
     data/battle_royale/ledger.json.
  2. If a real DraftKings standings file for that week is in data/battle_royale/standings/ (see `import`): the
     real room size (the most drafted player's %Drafted is one room in N), the real lines (1st, 3rd, top 1%, last
     paid) next to what our sims expected, and a fit of the field model: how far real drafters stray from
     DraftKings' default rank (`noise`) and how hard they stack (`stack_pull`), found by comparing real draft rates
     with simulated ones. Needs that week's Snake pool (data/battle_royale/snake/, kept by battle_royale_board.py).

Then it rewrites data/battle_royale/settings.json, which the engine, the lab and the board read:
  * engine: the variant with the most real points over the field across all graded weeks. It moves away from the
    current one only when the lead is bigger than one standard error of the week-by-week difference and at least
    MIN_WEEKS weeks are graded, so one lucky week does not flip it.
  * field: the median of the weekly fits (room size, noise, stack pull).
and writes data/battle_royale/report.md.

Nothing here uses information from after a week's first kickoff to draft that week; real results only grade.

Usage:
  python jobs/battle_royale_weekly.py                               # nightly: grade what is new, re-tune
  python jobs/battle_royale_weekly.py import standings.zip --slate DK-2026-13-main
  python jobs/battle_royale_weekly.py --dry-run                     # show what would change, write nothing
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

import battle_royale as br
import battle_royale_engine as eng
import battle_royale_lab as lab
import build_lineups as bl
from common import fetch_all

DIR = Path(__file__).resolve().parents[1] / "data" / "battle_royale"
LEDGER, SETTINGS, REPORT = DIR / "ledger.json", DIR / "settings.json", DIR / "report.md"
STANDINGS, SNAKE = DIR / "standings", DIR / "snake"
MIN_WEEKS = 6                     # graded weeks needed before the engine variant may change
MIN_FIT_WEEKS = 2                 # weeks of real standings before the field model's noise and stack pull change
NOISE_GRID = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
PULL_GRID = (0.0, 3.0, 6.0)


# ----------------------------------------------------------------------------- standings
def import_standings(src, slate_key, contest_id=None):
    """Reduce a DraftKings contest standings export (.csv or the .zip DraftKings gives) to what the update needs:
    every entry's points (no names: the repository is public) and each player's %Drafted and points."""
    raw = Path(src).read_bytes()
    if zipfile.is_zipfile(io.BytesIO(raw)):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            raw = z.read(name)
            contest_id = contest_id or "".join(c for c in name if c.isdigit()) or None
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    head, body = rows[0], rows[1:]
    col = {h: i for i, h in enumerate(head)}
    pts = sorted((float(r[col["Points"]]) for r in body if r and r[col["Rank"]].strip()), reverse=True)
    drafted, fpts = {}, {}
    for r in body:
        if len(r) > col["FPTS"] and r[col["Player"]].strip():
            drafted[r[col["Player"]].strip()] = float(r[col["%Drafted"]].rstrip("%") or 0) / 100.0
            fpts[r[col["Player"]].strip()] = float(r[col["FPTS"]] or 0)
    if not pts or not drafted:
        raise SystemExit("this does not look like a DraftKings standings file (no Points / %Drafted columns)")
    out = {"slate": slate_key, "contest": contest_id, "entries": len(pts), "points": pts, "drafted": drafted, "fpts": fpts,
           "imported": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    STANDINGS.mkdir(parents=True, exist_ok=True)
    path = STANDINGS / f"{slate_key}.json"
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    return path, out


def pod_from(drafted):
    """Room size: a player taken in every room is drafted by one roster in N."""
    top = max(drafted.values())
    return int(round(1.0 / top)) if top > 0 else None


def real_lines(st, contest):
    pts = st["points"]
    n = len(pts)
    at = lambda k: pts[min(n, max(1, k)) - 1]
    return {"first": at(1), "third": at(3), "top1": at(max(1, n // 100)), "top10": at(max(1, n // 10)),
            "last_paid": at(int(round(contest["paid"] * n / contest["entries"]))), "median": at(n // 2), "entries": n}


def fit_field(pool, adp, st, pod, rooms=1500, seed=5):
    """The (noise, stack_pull) whose simulated draft rates come closest to the real ones (squared error over every
    player either side drafted), and the error at the current settings for comparison."""
    fmt = br.Format(pod, br.FORMATS["dk"]["slots"], "dk")
    real = np.array([st["drafted"].get(n, 0.0) for n in pool["name"]])
    grid = []
    for noise in NOISE_GRID:
        for pull in PULL_GRID:
            ro = br.draft_rooms(pool, adp, fmt, rooms, np.random.default_rng(seed), noise=noise, stack_pull=pull)
            sim = np.bincount(ro.reshape(-1), minlength=len(real))[:len(real)] / float(rooms * pod)
            keep = (real > 0) | (sim > 0)
            grid.append((float(((sim - real)[keep] ** 2).sum()), noise, pull))
    grid.sort()
    return {"noise": grid[0][1], "stack_pull": grid[0][2], "err": grid[0][0],
            "grid": [{"noise": n, "stack_pull": p, "err": round(e, 5)} for e, n, p in grid]}


# ----------------------------------------------------------------------------- ledger
def load_json(path, default):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def graded_slates(client, season):
    """Main-slate keys of the season that have graded results, oldest first."""
    rows = fetch_all(client.table("slates").select("slate_id,slate_key").like("slate_key", f"DK-{season}-%-main"), order="slate_key")
    out = []
    for r in rows:
        got = client.table("slate_results").select("site_player_id").eq("slate_id", r["slate_id"]).limit(1).execute().data
        if got:
            out.append(r["slate_key"])
    return out


def grade_week(client, key, settings, pod, args, log):
    """Strategy lab on one week. Returns the ledger entry or None when the week cannot be run."""
    fmt = br.Format(pod, br.FORMATS["dk"]["slots"], "dk")
    contest = br.make_contest(args.contest)
    snake_dir = SNAKE if (SNAKE / f"DKSnake_{key}.csv").exists() else None
    try:
        got = lab.load_week(client, key, fmt, "/tmp", snake_dir)
    except SystemExit as e:
        log(f"{key}: skipped ({e})")
        return None
    if got is None:
        log(f"{key}: no stored sims")
        return None
    slate, pool, adp, act, info = got
    fm = {k: settings["field"][k] for k in ("noise", "stack_pull")}
    which = list(range(len(eng.VARIANTS)))
    extra = lambda p, f, a, field: eng.lab_rows(p, f, a, field, contest, args.engine_rooms, which, noise=fm["noise"])
    wk = int(key.split("-")[2])
    rows, fld = lab.run_week(pool, adp, act, fmt, contest, args.rooms, args.hero_rooms, args.seed + wk, extra, log, field_model=fm)
    entry = {"slate": key, "graded": act is not None, "pod": pod, "rank_from": "snake" if snake_dir else "salary order",
             "field_model": fm, "setup": info["setup"], "rows": rows, "field": fld,
             "run": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    st = load_json(STANDINGS / f"{key}.json", None)
    if st:
        entry["real"] = standings_read(pool, adp, st, contest, fld, log)
    return entry


def standings_read(pool, adp, st, contest, fld, log):
    pod = pod_from(st["drafted"])
    out = {"pod": pod, "lines": real_lines(st, contest), "sim_line01": fld.get("line01")}
    if pod and pod >= 2:
        out["fit"] = fit_field(pool, adp, st, pod)
        log(f"    real rooms: {pod} drafters; field fit noise {out['fit']['noise']}, stack pull {out['fit']['stack_pull']}")
    return out


# ----------------------------------------------------------------------------- choosing
def choose_engine(ledger, current):
    """The variant to run, the table it was chosen from, and why. Paired week-by-week real points over the field."""
    weeks = [w for w in ledger.values() if w.get("graded")]
    names = [v[0] for v in eng.VARIANTS]
    table = []
    for n in names:
        d = [w["rows"][n]["a_pts"] for w in weeks if n in w["rows"] and w["rows"][n].get("a_pts") is not None]
        if d:
            table.append({"variant": n, "weeks": len(d), "real_pts": float(np.mean(d)),
                          "se": float(np.std(d, ddof=1) / np.sqrt(len(d))) if len(d) > 1 else None,
                          "ahead": int(sum(x > 0 for x in d))})
    table.sort(key=lambda r: -r["real_pts"])
    if not table:
        return current, table, "no graded weeks yet"
    best = table[0]["variant"]
    if best == current:
        return current, table, f"{current} still leads"
    both = [w for w in weeks if best in w["rows"] and current in w["rows"]
            and w["rows"][best].get("a_pts") is not None and w["rows"][current].get("a_pts") is not None]
    diff = np.array([w["rows"][best]["a_pts"] - w["rows"][current]["a_pts"] for w in both])
    if len(diff) < MIN_WEEKS:
        return current, table, f"{best} leads but only {len(diff)} weeks are graded for both (need {MIN_WEEKS}); kept {current}"
    se = float(diff.std(ddof=1) / np.sqrt(len(diff)))
    if diff.mean() <= se:
        return current, table, f"{best} leads by {diff.mean():+.1f} pts a week, inside the noise (±{se:.1f}); kept {current}"
    return best, table, f"switched to {best}: {diff.mean():+.1f} pts a week over {current} (±{se:.1f}, {len(diff)} weeks)"


def choose_field(ledger, current):
    """Room size straight from the standings (it is observed, not fitted). Noise and stack pull: the median of the
    weekly fits, once MIN_FIT_WEEKS weeks of standings are in."""
    reals = [w["real"] for w in ledger.values() if w.get("real")]
    out = dict(current)
    pods = [r["pod"] for r in reals if r.get("pod")]
    if pods:
        out["pod"] = int(np.median(pods))
    fits = [r["fit"] for r in reals if r.get("fit")]
    if not fits:
        return out, "no standings imported yet: field model unchanged"
    med = {"noise": float(np.median([f["noise"] for f in fits])), "stack_pull": float(np.median([f["stack_pull"] for f in fits]))}
    if len(fits) < MIN_FIT_WEEKS:
        return out, (f"{len(fits)} week of real standings fits noise {med['noise']}, stack pull {med['stack_pull']}; "
                     f"applied once {MIN_FIT_WEEKS} weeks agree")
    out.update(med)
    return out, f"median of {len(fits)} weeks of real standings"


def new_settings(ledger, settings):
    var, table, why_e = choose_engine(ledger, settings["engine"].get("variant") or eng.DEFAULTS["engine"]["variant"])
    share, lean, rounds = eng.variant_params(var)
    field, why_f = choose_field(ledger, settings["field"])
    out = {"engine": {"variant": var, "share": share, "lean": lean, "reach_rounds": rounds},
           "field": field, "plan": dict(settings.get("plan") or eng.DEFAULTS["plan"]), "why": {"engine": why_e, "field": why_f}, "engine_table": table,
           "weeks_graded": sum(1 for w in ledger.values() if w.get("graded")),
           "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    return out


def write_report(ledger, settings, contest):
    weeks = sorted(ledger.values(), key=lambda w: w["slate"])
    summ = lab.summarize(weeks, contest) if weeks else []
    L = ["# Battle Royale: weekly update", "", f"Updated {settings['updated']}. {settings['weeks_graded']} graded weeks.", "",
         "## What the draft board runs", "",
         f"- Engine: **{settings['engine']['variant']}**. {settings['why']['engine']}.",
         f"- Field model: {settings['field'].get('pod')}-person rooms, drafters stray from DraftKings' rank by noise "
         f"{settings['field']['noise']}, stack pull {settings['field']['stack_pull']} ({settings['why']['field']}).", ""]
    if settings["engine_table"]:
        L += ["## Engine variants on real results", "", "Points over the simulated field's real scores, per week.", "",
              br.md_table(["Variant", "Weeks", "Real pts vs field", "Weeks ahead"],
                          [[r["variant"], r["weeks"], f"{r['real_pts']:+.1f}" + (f" ± {r['se']:.1f}" if r["se"] else ""), f"{r['ahead']}/{r['weeks']}"]
                           for r in settings["engine_table"]]), ""]
    real = [w for w in weeks if w.get("real")]
    if real:
        L += ["## Real contests", "", br.md_table(
            ["Week", "Entries", "Rooms", "1st", "3rd", "Top 1%", "Last paid", "Our sims' top 0.1% line", "Field fit (noise, stack)"],
            [[w["slate"], w["real"]["lines"]["entries"], w["real"].get("pod"), f"{w['real']['lines']['first']:.1f}", f"{w['real']['lines']['third']:.1f}",
              f"{w['real']['lines']['top1']:.1f}", f"{w['real']['lines']['last_paid']:.1f}",
              f"{w['real']['sim_line01']:.1f}" if w["real"].get("sim_line01") else "",
              f"{w['real']['fit']['noise']}, {w['real']['fit']['stack_pull']}" if w["real"].get("fit") else ""] for w in real]), ""]
    if summ:
        L += ["## Every strategy, all weeks", "", "Multiples of an average entry's rate in the sims; real points over the field.", "",
              br.md_table(["Group", "Strategy", "Top 3 (sims)", "Real pts vs field", "Weeks ahead"],
                          [[s["group"], s["strategy"], f"{s['podium_x']:.2f}x",
                            "" if s.get("actual_pts") is None else f"{s['actual_pts']:+.1f}", "" if s.get("actual_pts") is None else f"{s['actual_ahead']}/{s['graded']}"]
                           for s in sorted(summ, key=lambda s: -(s.get("actual_pts") or -99))]), ""]
    REPORT.write_text("\n".join(L), encoding="utf-8")


# ----------------------------------------------------------------------------- main
def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Battle Royale weekly update.")
    ap.add_argument("cmd", nargs="?", default="update", choices=("update", "import"))
    ap.add_argument("file", nargs="?", help="import: DraftKings standings .csv or .zip")
    ap.add_argument("--slate", help="import: the slate the standings belong to, e.g. DK-2026-13-main")
    ap.add_argument("--season", type=int, default=None)
    ap.add_argument("--contest", choices=sorted(br.CONTESTS), default="opening-drive")
    ap.add_argument("--rooms", type=int, default=1500)
    ap.add_argument("--hero-rooms", type=int, default=150)
    ap.add_argument("--engine-rooms", type=int, default=15)
    ap.add_argument("--max-weeks", type=int, default=2, help="weeks to grade in one run (the rest wait for the next night)")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retune", action="store_true", help="re-choose the settings even when no week is new")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    log = lambda *a: print(*a, file=sys.stderr, flush=True)
    DIR.mkdir(parents=True, exist_ok=True)
    if args.cmd == "import":
        if not args.file or not args.slate:
            raise SystemExit("import needs the standings file and --slate")
        path, st = import_standings(args.file, args.slate)
        print(f"wrote {path}: {st['entries']:,} entries, {len(st['drafted'])} players, rooms of {pod_from(st['drafted'])}")
        led = load_json(LEDGER, {})
        if args.slate in led:                          # re-read that week with the standings on the next run
            led[args.slate]["stale"] = True
            LEDGER.write_text(json.dumps(led, separators=(",", ":")), encoding="utf-8")
        return 0
    client = bl.get_client()
    season = args.season or dt.date.today().year - (1 if dt.date.today().month < 6 else 0)
    ledger = load_json(LEDGER, {})
    settings = eng.load_settings(SETTINGS)
    graded = set(graded_slates(client, season))
    have = sorted(graded)
    have += [f.stem for f in sorted(STANDINGS.glob(f"DK-{season}-*.json")) if f.stem not in have]   # real standings, results not in yet
    todo = [k for k in have
            if k not in ledger or (not ledger[k].get("graded") and k in graded) or ledger[k].get("stale")
            or ((STANDINGS / f"{k}.json").exists() and not ledger[k].get("real"))]
    log(f"{len(ledger)} weeks in the ledger; to grade: {', '.join(todo) or 'none'}")
    pod = int(settings["field"].get("pod") or 6)
    done = 0
    for key in todo[:args.max_weeks]:
        st = load_json(STANDINGS / f"{key}.json", None)
        entry = grade_week(client, key, settings, (pod_from(st["drafted"]) if st else None) or pod, args, log)
        if entry:
            ledger[key] = entry
            done += 1
            log(f"{key}: graded")
    if not done and SETTINGS.exists() and not args.dry_run and not args.retune:
        print("nothing new")
        return 0
    contest = br.make_contest(args.contest)
    new = new_settings(ledger, settings)
    print(f"engine: {new['engine']['variant']} ({new['why']['engine']})")
    print(f"field: {new['field']} ({new['why']['field']})")
    if args.dry_run:
        return 0
    LEDGER.write_text(json.dumps(ledger, separators=(",", ":")), encoding="utf-8")
    SETTINGS.write_text(json.dumps(new, indent=1), encoding="utf-8")
    write_report(ledger, new, contest)
    print(f"wrote {SETTINGS}, {LEDGER}, {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""One command for an NBA slate day: DK salaries -> props -> projections -> 20 DK lineups -> data/sports/nba/<date>/.

    python jobs/sports/nba_daily.py                         # today's (ET) main slate, live DraftKings + props
    python jobs/sports/nba_daily.py --date 2026-10-21
    python jobs/sports/nba_daily.py --dk DK.csv --props-json props.json --out-dir /tmp/x    # fully offline (tests)

Steps (each one a separate module, so any of them can be re-run by hand):
  1. jobs/sports/fetch_dk.py        the main Classic slate CSV            -> <out>/DKSalaries_NBA_<date>.csv
  1b. jobs/sports/nba_lines.py      game lines: spread / total / ML     -> <out>/lines.csv (Odds API median, ESPN fallback)
  2. jobs/sports/props_nba.py       props (Odds API + Kalshi) -> MC       -> <out>/projections.csv (+ projections_info.json)
  3. jobs/build_lineups_sport.py    --sport NBA with the NBA settings     -> <out>/lineups.csv (DK upload) + lineups.txt
  4. <out>/README.md                a short slate report
  5. Supabase sport_projections (method 'props_nba') - only with SUPABASE_SERVICE_ROLE_KEY set AND the table from
     supabase/pending/018_sport_slates.sql applied; otherwise skipped silently.

Lineup settings come from the multisport backtest (data/sports_backtest/SUMMARY.txt, 348 NBA slates replayed in the
real DK fields): for 20-max contests the p98 ranking (+71% ROI) beat the game stack (+46%) and base p90 (+29%), and
p98 was the only mode above water in the flagship (+2.6%); the stack was second there. Default here: --rank p98 with
a 3-player game stack, exposure cap .35, min 3 unique players between lineups - all overridable.

Small slates (--small-slate N): rank by projected mean with no exposure cap on slates of N games or fewer. OFF by
default since 2026-12-15. The 12/9 replay (research/ledger-nba.md N15-N17) favored it, but it used SaberSim projections
that already knew which Questionable players sat and had no projection error. Re-tested in N41 with the scratch leak
removed and props-sized projection error (3 paired draws), the p98 + 35%-cap default beat it on the 2025-26 hold-out
(big-room top-1% 1.40% vs 0.85%, small rooms 2.91% vs 2.12%) and on 36 fresh 2026-27 slates (1.07% vs 0.48%, top-3s
12 vs 7). Pass --small-slate 4 to bring it back. Explicit --rank / --max-exp win.

Big slates (--big-slate N): rank by projected mean, same .35 cap, on slates of N games or more. ON at 5 since 2026-12-22.
Replayed on 245 real slates of 5+ games x 8 projection draws with live-like errors (research/ledger-nba.md N90): 20-max
return per $1 .75 -> .94 (90% CI of the gain +.13 to +.27), top-1% 1.01% -> 1.24%, top-0.1% .18% -> .25%. The p98 stat
over-rates lineups packed into one game and lineups with weak fill-ins. --big-slate 0 turns it off.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
JOBS = HERE.parent
ROOT = JOBS.parent
ET = ZoneInfo("America/New_York")
sys.path.insert(0, str(JOBS))

DEFAULTS = dict(n=20, rank="p98", stack="3", max_exp=0.35, min_uniq=3, sims=5000, candidates=4, ctx=0.0, own_tie=0.0)
SMALL = dict(games=0, rank="mean", max_exp=1.0)      # small-slate settings, off by default (see docstring)
BIG = dict(games=5, rank="mean")      # big-slate ranking (the exposure cap stays at the default)


def slate_settings(n_games: int, rank: str | None, max_exp: float | None, small_games: int = SMALL["games"],
                   big_games: int = BIG["games"]) -> tuple[str, float]:
    """(rank, max_exp) for a slate: explicit values win, else the small-slate settings on <= small_games games, the big-slate
    ranking on >= big_games games (0 = off), else DEFAULTS."""
    small = 0 < n_games <= small_games
    big = not small and 0 < big_games <= n_games
    r = rank or (SMALL["rank"] if small else BIG["rank"] if big else DEFAULTS["rank"])
    m = max_exp if max_exp is not None else (SMALL["max_exp"] if small else DEFAULTS["max_exp"])
    return r, m


def today_et() -> str:
    return dt.datetime.now(ET).date().isoformat()


def step_fetch(date: str, out_dir: Path, dk: str | None, group: int | None, log) -> Path:
    dst = out_dir / f"DKSalaries_NBA_{date}.csv"
    if dk:
        text = Path(dk).read_text(encoding="utf-8-sig")
        dst.write_text(text, encoding="utf-8")
        log(f"[1/4] salaries: copied {dk}")
        return dst
    from sports.fetch_dk import run as fetch_run
    log("[1/4] salaries: DraftKings lobby")
    p = fetch_run("NBA", date=date, group=group, out_path=str(dst))
    if not p:
        raise SystemExit("no salary file")
    return dst


def step_lines(date: str, out_dir: Path, a, log) -> Path | None:
    """Spread / total for every game (feeds the game-context correlations and the ownership model)."""
    from sports.nba_lines import live, read_csv, write_csv
    out = out_dir / "lines.csv"
    if a.lines:
        rows = read_csv(a.lines)
    elif a.props_json:          # offline run (tests / replays): no live pulls
        return None
    else:
        log("[1b] game lines")
        rows = live(date, log=lambda *x: log("   ", *x))
    if not rows:
        return None
    write_csv(str(out), rows)
    return out


def step_actuals(date: str, log, days_back: int = 3) -> list[str]:
    """Write actuals.csv (ESPN box lines + DK points) into the last few slate folders that have projections but no
    actuals yet, so props projections can be graded against what happened. Never fails the run."""
    from sports.nba_minutes import actuals
    done = []
    try:
        d0 = dt.date.fromisoformat(date)
        for k in range(1, days_back + 1):
            d = d0 - dt.timedelta(days=k)
            folder = ROOT / "data" / "sports" / "nba" / d.isoformat()
            if not (folder / "projections.csv").exists() or (folder / "actuals.csv").exists():
                continue
            rows = actuals(d, log=lambda *x: log("   ", *x))
            if not rows:
                continue
            with open(folder / "actuals.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader(); w.writerows(rows)
            done.append(f"{d} ({len(rows)} players)")
    except Exception as e:  # noqa: BLE001
        log(f"   actuals step failed: {e}")
    return done


def step_props(date: str, dk_csv: Path, out_dir: Path, a, log) -> tuple[Path, dict]:
    from sports.props_nba import run as props_run
    out = out_dir / "projections.csv"
    log("[2/4] projections from props")
    from sports.proj_guard import GuardBlocked
    try:
        info = props_run(str(dk_csv), str(out), date=date, props_json=a.props_json, use_odds_api=not a.no_odds_api,
                         use_kalshi=not a.no_kalshi, max_games=a.max_games, sims=a.props_sims, seed=a.seed,
                         fallback_proj=a.fallback_proj, auto_fallback=not a.no_box_fallback, log=lambda *x: log("   ", *x),
                         allow_guard=a.allow_guard)
    except GuardBlocked as e:
        raise SystemExit(f"projection guard blocked the build (see {out_dir / 'guard.md'}): {e}")
    json.dump(info, open(out_dir / "projections_info.json", "w"), indent=1)
    if info.get("players", 0) < 16:
        raise SystemExit(f"only {info.get('players', 0)} projected players - not enough for lineups")
    return out, info


def step_lineups(dk_csv: Path, proj: Path, out_dir: Path, a, log, lines: Path | None = None) -> tuple[Path, str]:
    out = out_dir / "lineups.csv"
    cmd = [sys.executable, str(JOBS / "build_lineups_sport.py"), "--sport", "NBA", "--dk", str(dk_csv), "--proj", str(proj),
           "--n", str(a.n), "--sims", str(a.sims), "--rank", a.rank, "--max-exp", str(a.max_exp), "--min-uniq", str(a.min_uniq),
           "--candidates", str(a.candidates), "--ctx", str(a.ctx), "--own-tie", str(a.own_tie), "--out", str(out)]
    if lines:
        cmd += ["--lines", str(lines)]
    if a.stack and a.stack not in ("0", "none"):
        cmd += ["--stack", a.stack]
    if a.seed is not None:
        cmd += ["--seed", str(a.seed)]
    if a.allow_guard:
        cmd += ["--skip-guard"]
    for x in a.lock:
        cmd += ["--lock", x]
    for x in a.exclude:
        cmd += ["--exclude", x]
    log("[3/4] lineups: " + " ".join(cmd[1:]))
    r = subprocess.run(cmd, text=True, capture_output=True, cwd=str(ROOT))
    (out_dir / "lineups.txt").write_text(r.stdout + ("\n--- stderr ---\n" + r.stderr if r.stderr else ""), encoding="utf-8")
    if r.returncode != 0 or not out.exists():
        log(r.stderr[-2000:])
        raise SystemExit(f"build_lineups_sport failed ({r.returncode})")
    return out, r.stdout


def step_report(date: str, out_dir: Path, dk_csv: Path, proj: Path, info: dict, lineups_txt: str, a, lines: Path | None = None) -> Path:
    rows = list(csv.DictReader(open(proj, encoding="utf-8")))
    top = sorted(rows, key=lambda r: -float(r["proj"] or 0))[:15]
    n_lineups = max(0, sum(1 for _ in open(out_dir / "lineups.csv")) - 1)
    md = [f"# NBA {date} - props projections + {n_lineups} DK lineups", "",
          f"- DK file: `{dk_csv.name}` ({info.get('dk_rows')} rows, {info.get('games')} games)",
          f"- Sources: {', '.join(info.get('sources') or []) or 'none'}",
          f"- Projected: {info.get('players')} players ({info.get('full')} full props, {info.get('partial')} partial, {info.get('fallback')} fallback)",
          f"- Builder: rank {a.rank}, game stack {a.stack or 'none'}, max exposure {a.max_exp}, min uniq {a.min_uniq}, {a.sims} sims, "
          f"game-context correlation x{a.ctx}, ownership tie-break {a.own_tie or 'off'}",
          ""]
    g = out_dir / "guard.md"
    if g.exists():      # the projection guard's findings go first: they are what to check before lock
        gi = info.get("guard") or {}
        md += [f"## Projection guard: {gi.get('quarantined', 0)} props lines quarantined, {gi.get('flags', 0)} flags"
               + (" (BLOCK overridden with --allow-guard)" if gi.get("blocked") else ""), ""]
        md += [x for x in g.read_text(encoding="utf-8").splitlines()[1:] if x.strip()][:40] + [""]
    if lines:
        md += ["## Game lines", "", "| game | home spread | total |", "|---|---|---|"]
        for r in csv.DictReader(open(lines, encoding="utf-8")):
            md.append(f"| {r['away_team']}@{r['home_team']} | {r['home_spread']} | {r['total']} |")
        md.append("")
    else:
        md += ["- Game lines: none found (sim ran with role correlations at the average spread)", ""]
    if info.get("dd_check"):
        md.append(f"- Double-double check vs Kalshi: {info['dd_check']['n']} players, mean |dP| {info['dd_check']['mean_abs_diff']}")
        md.append("")
    md += ["## Top projections", "", "| player | team | pos | salary | proj | p85 | p99 | P(DD) | value |", "|---|---|---|---|---|---|---|---|---|"]
    for r in top:
        sal = float(r.get("salary") or 0)
        val = float(r["proj"]) / (sal / 1000) if sal else 0
        md.append(f"| {r['name']} | {r['team']} | {r['pos']} | {int(sal) if sal else ''} | {float(r['proj']):.1f} | {r['p85'] or ''} | {r['p99'] or ''} | {r['p_dd'] or ''} | {val:.2f} |")
    md += ["", "## Lineups", "", "```", lineups_txt.strip()[:6000], "```", ""]
    p = out_dir / "README.md"
    p.write_text("\n".join(md), encoding="utf-8")
    return p


def step_supabase(date: str, proj: Path, log) -> str:
    """Upsert the projections as method 'props_nba' when a service key is set and sport_projections exists."""
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    if not key or not url:
        return "skipped (no service key)"
    rows = []
    for r in csv.DictReader(open(proj, encoding="utf-8")):
        def f(k):
            v = r.get(k)
            return float(v) if v not in (None, "") else None
        rows.append({"sport": "NBA", "slate_date": date, "player_name": r["name"], "team": r.get("team") or None, "opp": r.get("opp") or None,
                     "proj": f("proj"), "p25": f("p25"), "p50": f("p50"), "p75": f("p75"), "p85": f("p85"), "p95": f("p95"), "p99": f("p99"),
                     "source": r.get("source") or "props_nba", "updated_at": dt.datetime.now(dt.timezone.utc).isoformat()})
    req = urllib.request.Request(f"{url}/rest/v1/sport_projections?on_conflict=sport,slate_date,player_name,source", data=json.dumps(rows).encode(),
                                 method="POST", headers={"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                         "Prefer": "resolution=merge-duplicates,return=minimal"})
    try:
        with urllib.request.urlopen(req, timeout=60):
            return f"upserted {len(rows)} rows"
    except urllib.error.HTTPError as e:
        if e.code in (404, 406):
            return "skipped (sport_projections table missing - apply supabase/pending/018_sport_slates.sql)"
        body = e.read().decode(errors="replace")[:300]
        log(f"   supabase write failed: {e.code} {body}")
        return f"failed ({e.code})"
    except Exception as e:  # noqa: BLE001
        log(f"   supabase write failed: {e}")
        return "failed"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="slate date (ET), default today")
    ap.add_argument("--out-dir", help="default data/sports/nba/<date>/")
    ap.add_argument("--dk", help="use this DK salary CSV instead of fetching")
    ap.add_argument("--group", type=int, help="DraftKings DraftGroupId to fetch instead of the main slate")
    ap.add_argument("--props-json", help="offline props outcomes JSON (skips the live APIs)")
    ap.add_argument("--no-odds-api", action="store_true")
    ap.add_argument("--no-kalshi", action="store_true")
    ap.add_argument("--max-games", type=int, default=0, help="cap Odds API per-game calls")
    ap.add_argument("--fallback-proj", help="CSV (name, proj) for players without props")
    ap.add_argument("--no-box-fallback", action="store_true", help="leave players without props unprojected (no ESPN box-score fallback)")
    ap.add_argument("--props-sims", type=int, default=20000)
    ap.add_argument("--n", type=int, default=DEFAULTS["n"])
    ap.add_argument("--rank", default="", help="p98 (default) | p90 | mean | p50; '' = default (mean on --big-slate and --small-slate slates)")
    ap.add_argument("--stack", default=DEFAULTS["stack"], help="game stack size (0 = none)")
    ap.add_argument("--max-exp", type=float, default=None, help="default .35 (1.0 on small slates when --small-slate is on)")
    ap.add_argument("--small-slate", type=int, default=SMALL["games"], help="games at or below which the small-slate settings apply (0 = off, the default since 2026-12-15)")
    ap.add_argument("--big-slate", type=int, default=BIG["games"], help="games at or above which lineups rank by projected mean (0 = off)")
    ap.add_argument("--min-uniq", type=int, default=DEFAULTS["min_uniq"])
    ap.add_argument("--sims", type=int, default=DEFAULTS["sims"])
    ap.add_argument("--candidates", type=int, default=DEFAULTS["candidates"])
    ap.add_argument("--lock", action="append", default=[])
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--lines", help="game lines CSV to use instead of fetching (nba_lines.py format)")
    ap.add_argument("--ctx", type=float, default=DEFAULTS["ctx"], help="game-context correlation scale (0 = off)")
    ap.add_argument("--own-tie", type=float, default=DEFAULTS["own_tie"], help="ownership tie-break window in DK points (0 = off)")
    ap.add_argument("--no-supabase", action="store_true")
    ap.add_argument("--allow-guard", action="store_true", help="build even if the projection guard blocks (read guard.md first)")
    a = ap.parse_args(argv)
    if a.rank and a.rank not in ("p90", "p98", "mean", "p50"):
        ap.error(f"--rank must be p90 | p98 | mean | p50, not {a.rank!r}")
    date = a.date or today_et()
    out_dir = Path(a.out_dir) if a.out_dir else ROOT / "data" / "sports" / "nba" / date
    out_dir.mkdir(parents=True, exist_ok=True)
    log = lambda *x: print(*x, flush=True)
    log(f"NBA daily {date} -> {out_dir}")
    if not a.props_json:
        log("actuals for earlier slates: " + (", ".join(step_actuals(date, log)) or "none new"))
        try:  # predicted vs box minutes by bucket (info only, Q632)
            from sports.nba_minutes_grade import grade as minutes_grade, grade_proj
            minutes_grade(log=log)
            grade_proj(log=log)   # DK projection vs actual, rolling 7-slate Spearman flag (info only, Q571)
        except Exception as e:  # noqa: BLE001
            log(f"   minutes grade failed: {e}")
        try:  # team-aware bench projections vs the live ones (info only, N80)
            from sports.nba_team_minutes import grade as bench_grade
            bench_grade(log=log)
        except Exception as e:  # noqa: BLE001
            log(f"   bench shadow grade failed: {e}")
    dk_csv = step_fetch(date, out_dir, a.dk, a.group, log)
    try:
        lines = step_lines(date, out_dir, a, log)
    except Exception as e:  # noqa: BLE001 - lines are an input to the sim, never a reason to skip the slate
        log(f"   game lines failed: {e}")
        lines = None
    proj, info = step_props(date, dk_csv, out_dir, a, log)
    try:  # timestamped minutes log (info only, Q632)
        from sports.nba_minutes_grade import log_minutes
        log(f"   minutes log: {log_minutes(out_dir, '3pm', proj)} rows")
    except Exception as e:  # noqa: BLE001
        log(f"   minutes log failed: {e}")
    if not a.props_json:
        try:  # team-aware bench projections, logged next to the live ones and never used in lineups (N80)
            from sports.nba_team_minutes import log_shadow
            log(f"   bench shadow: {log_shadow(out_dir, dt.date.fromisoformat(date), dk_csv, proj, log=log)} rows")
        except Exception as e:  # noqa: BLE001
            log(f"   bench shadow failed: {e}")
    a.rank, a.max_exp = slate_settings(int(info.get("games") or 0), a.rank, a.max_exp, a.small_slate, a.big_slate)
    log(f"    builder: rank {a.rank}, max exposure {a.max_exp} ({info.get('games')} games)")
    lineups, txt = step_lineups(dk_csv, proj, out_dir, a, log, lines)
    rep = step_report(date, out_dir, dk_csv, proj, info, txt, a, lines)
    log(f"[4/4] report {rep}")
    if not a.no_supabase:
        log("supabase: " + step_supabase(date, proj, log))
    n = max(0, sum(1 for _ in open(lineups)) - 1)
    log(f"done: {info.get('players')} projections, {n} lineups in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

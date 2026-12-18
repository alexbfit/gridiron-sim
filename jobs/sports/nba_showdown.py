"""NBA Showdown (DraftKings Captain Mode: 1 CPT at 1.5x salary and points + 5 UTIL, $50K, both teams) for one game or
every single-game Showdown of a day, on the same full pipeline as the nightly classic build.

    python jobs/sports/nba_showdown.py                          # every NBA Showdown in today's (ET) lobby
    python jobs/sports/nba_showdown.py --date 2026-12-12 --game LAL@BOS
    python jobs/sports/nba_showdown.py --group 160123 --n 20
    python jobs/sports/nba_showdown.py --sal-file DK_sd.csv --props-json props.json --out-dir /tmp/x     # offline (tests)

Steps per game (folder data/sports/nba/<date>/showdown/<AWAY>-<HOME>/):
  1. salaries   DraftKings' public CSV for the Showdown draft group (lobby GameType "Showdown Captain Mode")
  2. props      jobs/sports/props_nba.py on the UTIL rows: Odds API (6 markets, this game only) + Kalshi -> per-player
                stat Monte Carlo -> mean + p25..p99; players without props get the ESPN box-score fallback model
  3. sim        jobs/sports/sim.py, 10,000 draws from each player's quantile curve (NBA: independent draws; the NBA
                backtests found correlation is not a pick lever, research/ledger-nba.md N26)
  4. lineups    every legal Captain lineup (jobs/showdown.py enumerate_lineups), ranked by --rank, 20 distinct picks
  5. field      softmax stand-in field over the legal lineups: win % / cash % per lineup and estimated copies (info only),
                plus "Copies (trained)": jobs/field_model.py's NBA model fitted to 564 real DK NBA Showdown fields (info only)
  Output: dk_upload.csv (CPT, UTIL x5 DK IDs), lineups.md, players.csv, projections.csv, build.json, salaries.csv.

Ranking (--rank): see RANK_NOTE below for the backtest behind the default.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
JOBS = HERE.parent
ROOT = JOBS.parent
ET = ZoneInfo("America/New_York")
sys.path.insert(0, str(JOBS))

CAP = 50000
SHOWDOWN_FALLBACK = 81          # DraftKings' NBA "Showdown Captain Mode" game type id; discovered from the lobby when posted
OUT_STATUSES = {"O", "OUT", "INJ", "SUSP"}      # DK Status column: dropped. Q / GTD players stay in and are flagged in lineups.md
MIN_BUMP_MINUTES, MAX_BUMP = 10.0, 1.35     # Out-minutes bump: only for players with a real role, and at most +35%
CSV_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId={ct}&draftGroupId={dg}"
DEFAULTS = dict(n=20, rank="mean", sims=10000, field=5000, temp=10.0, min_sal=44000, cash_pct=0.22, max_cpt=1000)
RANK_NOTE = ("mean = highest projected score first (default; the NBA classic small-slate rule and the best rule in the 2026-12-11 "
             "pseudo-Showdown backtest, research/nba-showdown/); near = most sims within --near of that sim's best legal "
             "lineup (the NFL Showdown default); p90 / p98 = sim percentile of the lineup score")


# ------------------------------------------------------------------ salaries
def showdown_type_id(data: dict) -> int:
    for g in data.get("GameTypes", []):
        if "showdown" in (g.get("Name") or "").lower():
            return int(g["GameTypeId"])
    return SHOWDOWN_FALLBACK


def find_groups(date: dt.date, data: dict | None = None) -> list[dict]:
    """Single-game NBA Showdown draft groups starting on `date` (ET), earliest first."""
    from fetch_dk_salaries import list_groups, lobby
    data = data if data is not None else lobby("NBA")
    ct = showdown_type_id(data)
    gs = [g for g in list_groups("NBA", data) if g["contest_type"] == ct and g["start"] and g["start"].astimezone(ET).date() == date
          and (g["games"] or 1) == 1]
    gs.sort(key=lambda g: (g["start"], g["id"]))
    return gs


def load_salaries(group: int | None, path: str | None, ct: int = SHOWDOWN_FALLBACK) -> list[dict]:
    if path:
        text = open(path, encoding="utf-8-sig").read()
    else:
        from fetch_dk_salaries import fetch
        text = fetch(CSV_URL.format(ct=ct, dg=group)).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or "Roster Position" not in rows[0]:
        raise SystemExit(f"unexpected salary file: {text[:200]!r}")
    if not any(r["Roster Position"] == "CPT" for r in rows):
        raise SystemExit("no CPT rows: this is not a Showdown draft group")
    return rows


def game_of(rows: list[dict]) -> tuple[str, str]:
    """(away, home) from Game Info ("LAL@BOS 12/12/2026 07:30PM ET"), else the two team abbreviations."""
    for r in rows:
        m = re.match(r"(\w+)@(\w+)", r.get("Game Info") or "")
        if m:
            return m.group(1), m.group(2)
    t = sorted({r["TeamAbbrev"] for r in rows})
    return t[0], t[-1]


# ------------------------------------------------------------------ projections
def step_props(rows: list[dict], out_dir: Path, date: str, a, log) -> tuple[Path, dict]:
    """props_nba on the UTIL rows (one per player; Roster Position replaced by the real position for the stat model)."""
    from sports.props_nba import run as props_run
    flex = [dict(r, **{"Roster Position": r.get("Position") or ""}) for r in rows if r["Roster Position"] != "CPT"]
    tmp = out_dir / "_util_rows.csv"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(flex[0])); w.writeheader(); w.writerows(flex)
    out = out_dir / "projections.csv"
    from sports.proj_guard import GuardBlocked
    try:
        info = props_run(str(tmp), str(out), date=date, props_json=a.props_json, use_odds_api=not a.no_odds_api,
                         use_kalshi=not a.no_kalshi, sims=a.props_sims, seed=a.seed or 0, fallback_proj=a.fallback_proj,
                         auto_fallback=not a.no_box_fallback, log=lambda *x: log("   ", *x),
                         allow_guard=getattr(a, "allow_guard", False))
    except GuardBlocked as e:      # the per-game SystemExit handlers skip this game and keep the others
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"projection guard blocked this game (see {out_dir / 'guard.md'}): {e}")
    tmp.unlink(missing_ok=True)
    json.dump(info, open(out_dir / "projections_info.json", "w"), indent=1)
    return out, info


def players_from(rows: list[dict], proj_csv: Path, overrides: dict, exclude: set, log=print) -> dict:
    """{name: dict(team, opp, pos, sal, csal, proj, q, id, cid, src, status)} for every DK player with a projection >= 1.

    DK Out players (and --exclude) are dropped. Their minutes go to teammates through sports.nba_redistribute (the tested
    minutes model the classic watcher uses): teammates projected from the ESPN fallback always get the bump; teammates with
    props get it only while the Out player still has a live prop (the books have not re-priced the game yet), so a
    market that already moved is not counted twice."""
    from common import norm_name
    from sports.nba_redistribute import redistribute
    pr = {norm_name(r["name"]): r for r in csv.DictReader(open(proj_csv, encoding="utf-8"))}
    cpt = {r["Name"]: r for r in rows if r["Roster Position"] == "CPT"}
    P, mins_rows, outs, stale = {}, [], set(), set()
    for r in rows:
        if r["Roster Position"] == "CPT" or r["Name"] not in cpt:
            continue
        name = r["Name"]
        status = (r.get("Status") or "").strip().upper()
        q = pr.get(norm_name(name))
        m = float(q["minutes"]) if q and (q.get("minutes") or "") not in ("",) else 0.0
        is_out = (status in OUT_STATUSES or norm_name(name) in exclude) and name not in overrides
        if m > 0:
            mins_rows.append(dict(id=name, team=r["TeamAbbrev"], pos=r.get("Position") or "", minutes=m,
                                  proj=float(q.get("proj") or 0) if q else 0.0))
        if is_out:
            if m > 0:
                outs.add(name)
                if q and float(q.get("proj") or 0) > 0 and (q.get("source") or "").startswith("props"):
                    stale.add(r["TeamAbbrev"])
            continue
        if name in overrides:
            mu, qs, src = overrides[name], {}, "set"
        elif q and float(q.get("proj") or 0) > 0:
            mu, src = float(q["proj"]), q.get("source") or "props_nba"
            qs = {k: float(q.get(f"p{k}") or 0) for k in (25, 50, 75, 85, 95, 99)}
        else:
            continue
        if mu < 1.0:
            continue
        P[name] = dict(team=r["TeamAbbrev"], opp="", pos=r.get("Position") or "", sal=int(r["Salary"]), csal=int(cpt[name]["Salary"]),
                       proj=float(mu), q=qs, id=r["ID"], cid=cpt[name]["ID"], src=src, status=status, mins=m)
    if outs:
        new = redistribute(mins_rows, outs)
        bumped = []
        for n, p in P.items():
            if n not in new or p["src"] == "set":
                continue
            m0 = next(x["minutes"] for x in mins_rows if x["id"] == n)
            k = new[n][0] / m0 if m0 > 0 else 1.0
            # the minutes model is fitted on rotation players: a deep-bench player (3 min a night) gaining 3 minutes is
            # "+113%", which made a $1,000 player the best value on the board (12/11 SAS@BOS, David Jones-Garcia)
            k = 1.0 if m0 < MIN_BUMP_MINUTES else min(k, MAX_BUMP)
            if k <= 1.0001 or not (p["src"] == "fallback" or p["team"] in stale):
                continue
            p["proj"] *= k
            p["q"] = {kk: v * k for kk, v in p["q"].items()}
            p["src"] += f" +{(k - 1) * 100:.0f}% min"
            bumped.append(f"{n} +{(k - 1) * 100:.0f}%")
        log(f"   out: {', '.join(sorted(outs))}; minutes redistributed: {', '.join(bumped) or 'none (market already re-priced)'}")
    teams = sorted({p["team"] for p in P.values()})
    for p in P.values():
        p["opp"] = next((t for t in teams if t != p["team"]), "")
    return P


def sim_draws(P: dict, names: list[str], sims: int, seed: int | None) -> np.ndarray:
    """sims x players draws (sports.sim: quantile curves, NBA = independent). Missing percentiles get the NBA shape."""
    from build_lineups_sport import fill_quantiles
    from sports.sim import sim_matrix
    eng = []
    for n in names:
        p = P[n]
        e = dict(name=n, team=p["team"], opp=p["opp"], pos={"UTIL"}, base=n, proj=p["proj"],
                 q={k: float(p["q"].get(k) or 0) for k in (25, 50, 75, 85, 95, 99)})
        fill_quantiles("NBA", e)
        eng.append(e)
    _, D = sim_matrix({"sport": "NBA"}, sims, seed=seed, players=eng)
    return np.ascontiguousarray(D.T)


# ------------------------------------------------------------------ lineups
def pick(L, means, X, rank: str, n: int, near: float = 0.97, max_cpt: int = 1000, pool: int = 20000) -> list[int]:
    """Indices into L of the `n` picks (distinct lineups) under the ranking rule."""
    import showdown as SD
    if rank == "mean":
        order = np.argsort(-means, kind="stable")
    elif rank == "near":
        nc = SD.near_counts(X, L, near)
        order = np.lexsort((-means, -nc))
    elif rank in ("p90", "p98"):
        cand = np.argsort(-means, kind="stable")[:pool]
        c = np.quantile(SD.scores(X, L[cand]), 0.90 if rank == "p90" else 0.98, axis=0)
        order = cand[np.lexsort((-means[cand], -np.round(c, 1)))]
    else:
        raise ValueError(rank)
    out, cn = [], Counter()
    for j in order:
        if len(out) >= n:
            break
        if cn[int(L[j, 0])] >= max_cpt:
            continue
        out.append(int(j)); cn[int(L[j, 0])] += 1
    return out


def build_game(rows: list[dict], out_dir: Path, date: str, a, log) -> dict:
    import showdown as SD
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "salaries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    away, home = game_of(rows)
    log(f"== {away} @ {home} ({date}) -> {out_dir}")
    proj, info = step_props(rows, out_dir, date, a, log)
    overrides = {s.split("=")[0].strip(): float(s.split("=")[1]) for s in a.set}
    from common import norm_name
    P = players_from(rows, proj, overrides, {norm_name(x) for x in a.exclude}, log)
    if len(P) < 8 or len({p["team"] for p in P.values()}) < 2:
        raise SystemExit(f"only {len(P)} projected players for {away}@{home} - not enough for Showdown lineups")
    names = sorted(P, key=lambda n: -P[n]["proj"])
    X = sim_draws(P, names, a.sims, a.seed)
    L, means, sals = SD.enumerate_lineups(P, names, a.min_sal)
    log(f"   {len(P)} players ({info.get('full')} full props, {info.get('partial')} partial, {info.get('fallback')} fallback), "
        f"{len(L):,} legal lineups, {X.shape[0]:,} sims")
    picks = pick(L, means, X, a.rank, a.n, a.near, a.max_cpt)

    # stand-in field (info only): softmax on projected mean with an unspent-salary penalty
    rng = np.random.default_rng(a.seed)
    logit = (means - means.max()) / a.temp - (CAP - sals) / 1000 * 0.25
    pf = np.exp(logit - logit.max()); pf /= pf.sum()
    rivals = max(1, a.field - 1)
    copies = pf * rivals
    copies_t = None
    try:   # trained copies (info only; picks and the stand-in field are unchanged)
        import field_model
        pl = [dict(pos=P[n]["pos"], team=P[n]["team"], sal=P[n]["sal"], proj=P[n]["proj"], mins=P[n].get("mins", 0),
                   p99=(P[n]["q"] or {}).get(99, 0)) for n in names]
        copies_t = field_model.nba_lineup_pf(pl, L, means, sals, a.field, getattr(a, "max_entries", 150)) * rivals
    except Exception as e:  # noqa: BLE001 - an info column must never stop a build
        log(f"   trained copies model skipped: {e}")
    FS = SD.scores(X, L[rng.choice(len(L), size=min(rivals, 20000), p=pf)])
    fmax = FS.max(1)
    cash_line = np.quantile(FS, 1 - a.cash_pct, axis=1)
    CS = SD.scores(X, L[picks])
    n_top = (FS == fmax[:, None]).sum(1)
    win = (CS > fmax[:, None]).astype(np.float32) + (CS == fmax[:, None]) / (n_top[:, None] + 1.0)
    cash = CS >= cash_line[:, None]
    p90 = np.quantile(CS, 0.90, axis=0)

    out, md = [], []
    md.append(f"# NBA Showdown {away} @ {home} ({date}): {len(picks)} lineups\n")
    md.append(f"Projections: props ({', '.join(info.get('sources') or []) or 'none'}); {info.get('players')} players projected, "
              f"{len(P)} in the pool. Sims {X.shape[0]:,}. Rank: {a.rank}. Stand-in field {a.field:,} (softmax T {a.temp:g}).\n")
    tc = copies_t is not None
    md.append("| # | CPT | UTIL | Salary | Mean | p90 | Win % | Cash % | Est. copies |" + (" Copies (trained) |" if tc else ""))
    md.append("|---|---|---|---|---|---|---|---|---|" + ("---|" if tc else ""))
    for r, j in enumerate(picks, 1):
        li = L[j]; nm = [names[i] for i in li]
        out.append(dict(rank=r, cpt=nm[0], util=nm[1:], salary=int(sals[j]), mean=round(float(means[j]), 1), p90=round(float(p90[r - 1]), 1),
                        win=float(win[:, r - 1].mean()), cash=float(cash[:, r - 1].mean()), copies=round(float(copies[j]), 2),
                        copies_trained=None if not tc else round(float(copies_t[j]), 1),
                        ids=[P[nm[0]]["cid"]] + [P[x]["id"] for x in nm[1:]]))
        md.append(f"| {r} | {nm[0]} | {', '.join(nm[1:])} | ${int(sals[j]):,} | {means[j]:.1f} | {p90[r - 1]:.1f} | "
                  f"{win[:, r - 1].mean():.2%} | {cash[:, r - 1].mean():.1%} | {copies[j]:.1f} |" + (f" {copies_t[j]:.0f} |" if tc else ""))
    set_win = float(win.max(1).mean()) if picks else 0.0
    cpts = Counter(o["cpt"] for o in out)
    md.append(f"\nCaptains: " + ", ".join(f"{k} x{v}" for k, v in cpts.most_common()))
    md.append(f"Chance one of these {len(picks)} wins the stand-in field (ties split): {set_win:.2%} (one random entry: {1 / a.field:.3%}).")
    md.append("Win/cash/Est. copies come from a softmax stand-in field, so treat them as rough. Copies (trained) is the model fitted "
              f"to real DK NBA Showdown fields, for a {a.field:,}-entry room with {getattr(a, 'max_entries', 150)} max entries (real rooms duplicate far "
              "more than the stand-in says).")
    q = [f"{n} ({P[n]['status']})" for n in names if P[n]["status"]]
    if q:
        used = Counter(x for o in out for x in [o["cpt"]] + o["util"])
        md.append("**Injury tags at build time:** " + ", ".join(f"{x}, in {used[x.split(' (')[0]]} of {len(out)} lineups" for x in q)
                  + ". Re-run after news (push data/sports/nba/SHOWDOWN_REQUEST or dispatch with --exclude \"Name\").")
    md.append("\n## Players\n\n| player | team | pos | status | salary | CPT salary | proj | p90 | p99 | source |\n|---|---|---|---|---|---|---|---|---|---|")
    for i, n in enumerate(names):
        p = P[n]
        md.append(f"| {n} | {p['team']} | {p['pos']} | {p['status']} | {p['sal']} | {p['csal']} | {p['proj']:.1f} | {np.quantile(X[:, i], .9):.1f} | "
                  f"{np.quantile(X[:, i], .99):.1f} | {p['src']} |")
    (out_dir / "lineups.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(out_dir / "dk_upload.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["CPT", "UTIL", "UTIL", "UTIL", "UTIL", "UTIL"])
        for o in out:
            w.writerow(o["ids"])
    with open(out_dir / "players.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["name", "team", "pos", "salary", "cpt_salary", "proj", "source"])
        for n in names:
            p = P[n]; w.writerow([n, p["team"], p["pos"], p["sal"], p["csal"], round(p["proj"], 2), p["src"]])
    args = {k: v for k, v in vars(a).items() if k not in ("func",)}
    json.dump(dict(date=date, game=f"{away}@{home}", rank=a.rank, sims=int(X.shape[0]), legal=int(len(L)), lineups=out,
                   set_win=set_win, props=info, args=args), open(out_dir / "build.json", "w"), indent=1, default=str)
    log("\n".join(md[:len(picks) + 6]))
    snap = snapshot_build(out_dir)
    if snap:
        log(f"   build inputs saved to {snap}")
    return dict(game=f"{away}@{home}", dir=str(out_dir), lineups=len(out))


SNAP_FILES = ("salaries.csv", "projections.csv", "projections_info.json", "props_raw.json", "guard.json", "guard.md",
              "build.json", "dk_upload.csv", "lineups.md", "players.csv")


def snapshot_build(out_dir: Path) -> Path | None:
    """Copy this build's inputs and outputs to <game>/builds/<UTC time>/: a recheck rebuild overwrites the game folder,
    and without this the earlier build (the one that may have been uploaded) could not be replayed (12/16)."""
    import shutil
    try:
        d = out_dir / "builds" / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        d.mkdir(parents=True, exist_ok=True)
        for f in SNAP_FILES:
            if (out_dir / f).exists():
                shutil.copyfile(out_dir / f, d / f)
        return d
    except Exception:  # noqa: BLE001 - never stops a build
        return None


def recheck(date: str, a, log, data: dict | None = None, fetch_rows=None, now: dt.datetime | None = None,
            base: Path | None = None) -> list[str]:
    """Late news for the day's Showdown builds: re-pull each built game's DK salaries (Status column) and, when a player
    turns Out (or comes back) before lock, rebuild that game on the full pipeline with the same settings. Every status
    change is logged to <game folder>/news.md. Returns the games rebuilt. Run every 10 minutes by nba-news.yml."""
    base = base or ROOT / "data" / "sports" / "nba" / date / "showdown"
    folders = {f.name: f for f in sorted(base.glob("*-*")) if (f / "salaries.csv").exists() and (f / "build.json").exists()}
    if not folders:
        log(f"showdown recheck {date}: no Showdown builds")
        return []
    if fetch_rows is None:
        from fetch_dk_salaries import lobby
        data = data if data is not None else lobby("NBA")
        ct = showdown_type_id(data)
        fetch_rows = lambda gid: load_salaries(gid, None, ct)
        groups = [g["id"] for g in find_groups(dt.date.fromisoformat(date), data)]
    else:
        groups = list(fetch_rows.keys()) if isinstance(fetch_rows, dict) else []
        fetch_rows = fetch_rows.get if isinstance(fetch_rows, dict) else fetch_rows
    now = now or dt.datetime.now(ET)
    rebuilt = []
    for gid in groups:
        rows = fetch_rows(gid)
        if not rows:
            continue
        away, home = game_of(rows)
        f = folders.get(f"{away}-{home}")
        if not f:
            continue
        gi = next((r.get("Game Info") or "" for r in rows if r.get("Game Info")), "")
        m = re.search(r"(\d\d/\d\d/\d{4})\s+(\d\d:\d\d[AP]M)", gi)
        lock = dt.datetime.strptime(f"{m.group(1)} {m.group(2)}", "%m/%d/%Y %I:%M%p").replace(tzinfo=ET) if m else None
        old = {r["Name"]: (r.get("Status") or "").strip().upper() for r in csv.DictReader(open(f / "salaries.csv", encoding="utf-8"))
               if r["Roster Position"] != "CPT"}
        new = {r["Name"]: (r.get("Status") or "").strip().upper() for r in rows if r["Roster Position"] != "CPT"}
        changes = [(n, old.get(n, ""), st) for n, st in new.items() if st != old.get(n, "")]
        if not changes or (lock and now >= lock):        # nothing new, or the game has locked (lineups can't change)
            tags = ", ".join(f"{n} {st}" for n, st in new.items() if st) or "none"
            log(f"showdown recheck {away}@{home}: {'locked' if changes else 'no status changes'} (DK tags: {tags})")
            continue
        stamp = now.strftime("%m/%d %I:%M %p ET")
        flips = [n for n, o, st in changes if (o in OUT_STATUSES) != (st in OUT_STATUSES)]
        lines = [f"- {stamp}: {n} {o or 'active'} -> {st or 'active'}" for n, o, st in changes]
        if flips:
            b = json.load(open(f / "build.json"))
            ns = parser().parse_args([])
            for k, v in (b.get("args") or {}).items():
                if hasattr(ns, k) and k not in ("date", "game", "group", "sal_file", "out_dir", "extra"):
                    setattr(ns, k, v)
            for k in ("props_json", "no_odds_api", "no_kalshi"):
                setattr(ns, k, getattr(a, k))
            log(f"showdown recheck: {away}@{home} rebuild ({', '.join(flips)} changed Out status)")
            try:
                build_game(rows, f, date, ns, log)
                lines.append(f"- {stamp}: REBUILT the lineups ({', '.join(flips)}); upload the new dk_upload.csv")
                rebuilt.append(f"{away}@{home}")
            except SystemExit as e:
                lines.append(f"- {stamp}: rebuild failed: {e}")
        else:
            with open(f / "salaries.csv", "w", newline="", encoding="utf-8") as fh:      # keep the latest tags as the baseline
                w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        news = f / "news.md"
        head = "" if news.exists() else f"# {away} @ {home} Showdown late news\n\n"
        with open(news, "a", encoding="utf-8") as fh:
            fh.write(head + "\n".join(lines) + "\n")
        log("\n".join(lines))
        if flips:                                      # phone alert: rebuilt (upload the new file) or rebuild failed
            try:
                from notify import send, repo_link
                ok = f"{away}@{home}" in rebuilt
                send(f"NBA Showdown {away}@{home} {'REBUILT: upload new file' if ok else 'rebuild FAILED'}",
                     "\n".join(lines) + ("\nRe-upload dk_upload.csv before lock." if ok else "\nThe old lineups still hold the changed player."),
                     5 if ok else 4, tags="basketball,arrows_counterclockwise", click=repo_link(f))
            except Exception as e:                     # noqa: BLE001
                log(f"phone alert skipped: {e}")
    return rebuilt


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", default="", help="slate date (ET), default today")
    ap.add_argument("--game", default="", help="only this game, e.g. LAL@BOS or LAL (any team in it); blank = every Showdown of the day")
    ap.add_argument("--group", type=int, help="one DraftKings Showdown DraftGroupId")
    ap.add_argument("--sal-file", help="a DK Showdown salary CSV instead of fetching")
    ap.add_argument("--out-dir", help="default data/sports/nba/<date>/showdown/<AWAY>-<HOME>/ (with --sal-file: exactly this folder)")
    ap.add_argument("--props-json", help="offline props outcomes JSON (skips the live APIs)")
    ap.add_argument("--no-odds-api", action="store_true")
    ap.add_argument("--no-kalshi", action="store_true")
    ap.add_argument("--fallback-proj", help="CSV (name, proj) for players without props")
    ap.add_argument("--no-box-fallback", action="store_true")
    ap.add_argument("--allow-guard", action="store_true", help="build even if the projection guard blocks (read guard.md first)")
    ap.add_argument("--props-sims", type=int, default=20000)
    ap.add_argument("--n", type=int, default=DEFAULTS["n"])
    ap.add_argument("--rank", default=DEFAULTS["rank"], choices=["mean", "near", "p90", "p98"], help=RANK_NOTE)
    ap.add_argument("--near", type=float, default=0.97)
    ap.add_argument("--max-cpt", type=int, default=DEFAULTS["max_cpt"], help="most lineups per captain (default: no limit)")
    ap.add_argument("--sims", type=int, default=DEFAULTS["sims"])
    ap.add_argument("--field", type=int, default=DEFAULTS["field"], help="contest size for the stand-in field")
    ap.add_argument("--temp", type=float, default=DEFAULTS["temp"])
    ap.add_argument("--max-entries", type=int, default=150, help="the room's max entries per user (trained copies column only)")
    ap.add_argument("--cash-pct", type=float, default=DEFAULTS["cash_pct"])
    ap.add_argument("--min-sal", type=int, default=DEFAULTS["min_sal"])
    ap.add_argument("--set", action="append", default=[], help='"Name=points" projection override')
    ap.add_argument("--exclude", action="append", default=[], help="leave this player out (late scratch)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--extra", default="", help="more flags as one string (the workflow's free-text input)")
    ap.add_argument("--recheck", action="store_true", help="late news: rebuild any of the day's built Showdowns whose players changed Out status")
    return ap


def main(argv=None):
    ap = parser()
    a = ap.parse_args(argv)
    if a.extra.strip():
        import shlex
        a = ap.parse_args((argv if argv is not None else sys.argv[1:]) + shlex.split(a.extra))
    log = lambda *x: print(*x, flush=True)
    date = a.date or dt.datetime.now(ET).date().isoformat()
    base = ROOT / "data" / "sports" / "nba" / date / "showdown"
    if a.recheck:
        return recheck(date, a, log)
    done = []
    if a.sal_file or a.group:
        rows = load_salaries(a.group, a.sal_file)
        away, home = game_of(rows)
        out = Path(a.out_dir) if a.out_dir else base / f"{away}-{home}"
        done.append(build_game(rows, out, date, a, log))
    else:
        from fetch_dk_salaries import lobby
        data = lobby("NBA")
        ct = showdown_type_id(data)
        gs = find_groups(dt.date.fromisoformat(date), data)
        log(f"NBA Showdown groups on {date}: " + (", ".join(str(g["id"]) for g in gs) or "none"))
        if not gs:
            raise SystemExit(f"no NBA Showdown draft groups in the DraftKings lobby for {date}")
        want = a.game.upper().replace(" ", "")
        for g in gs:
            rows = load_salaries(g["id"], None, ct)
            away, home = game_of(rows)
            if want and want not in (f"{away}@{home}", away, home):
                continue
            try:
                out = (Path(a.out_dir) / f"{away}-{home}") if a.out_dir else base / f"{away}-{home}"
                done.append(build_game(rows, out, date, a, log))
            except SystemExit as e:
                log(f"   {away}@{home} skipped: {e}")
        if want and not done:
            raise SystemExit(f"no Showdown built for {a.game}")
    log("done: " + "; ".join(f"{d['game']} {d['lineups']} lineups" for d in done))
    return done


if __name__ == "__main__":
    main()

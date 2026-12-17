"""Pre-build guardrails for NBA projections (classic and Showdown): catch input bugs before they reach a lineup.

Why: on 12/12-12/16 a loose name match gave slate players another player's props line (Aaron <- Andrew Wiggins,
Keyonte <- Kyshawn George, Ausar <- Amen Thompson ...). Those players were in 12-20 of the 20 built lineups and nothing
flagged it. Every check below is one way a projection can be silently wrong.

    from sports.proj_guard import check_props, check_build
    g = check_props(dk_rows, rows, ctx)      # inside props_nba.run, right after the projections are built
    g = check_build(dk_rows, proj_rows)      # inside build_lineups_sport, before any lineup is built (any projection file)

Levels
  block       the inputs are broken (projection for a player not in the DK file, team differs from DK, duplicate rows,
              NaN / negative / absurd projections, most props lines failing their team check). The build stops with
              exit code 4 and the report says why. Override only by hand: --allow-guard (props_nba / nba_daily) or
              --skip-guard (build_lineups_sport), and only after reading the report.
  quarantine  one props line can't be trusted for one player (its Kalshi ticker or sportsbook game puts it on another
              team, two DK players share the name, or two DK players would get the same line). props_nba drops that
              line and rebuilds, so the player falls back to the box-score model (or 0) instead of a wrong number.
  flag        worth a look before lock, never changes anything: projection far from the player's last-10 DK average,
              far off his salary, book and Kalshi disagreeing on points, a loose (non-exact) name match, props names
              from slate games with no DK player (a missed join), expensive players left unprojected.

The report is written beside the projections as guard.json and guard.md, and printed.
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import name_key, norm_name  # noqa: E402

ABBR_ALIASES = {"GSW": "GS", "NOP": "NO", "NYK": "NY", "SAS": "SA", "PHX": "PHO", "UTAH": "UTA", "BRK": "BKN", "CHO": "CHA", "WSH": "WAS"}
OUT = {"O", "OUT", "INJ", "SUSP"}

# thresholds (DK NBA classic points)
MAX_PROJ = 90.0                 # nobody projects above this; a number like it is a units / join bug
L10_ABS, L10_REL = 12.0, 0.6    # flag |proj - last-10 avg| > max(12, 60% of the avg)
VALUE_HI = 7.0                  # flag proj per $1K above this at $4K+ (a real NBA ceiling projection is ~6)
VALUE_LO, VALUE_LO_SAL = 2.4, 7000   # flag a $7K+ player projected under 2.4x
SRC_GAP = 0.30                  # flag book vs Kalshi points means more than 30% apart (two different players?)
UNPROJ_SAL = 6000               # flag $6K+ players without a projection who are not listed Out
QUARANTINE_BLOCK_SHARE = 0.25   # more than this share of props players quarantined = the join itself is broken: block


def team(t: str) -> str:
    t = (t or "").strip().upper()
    return ABBR_ALIASES.get(t, t)


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


class GuardBlocked(RuntimeError):
    """props_nba.run refused to write projections. A RuntimeError on purpose: callers that wrap a step in
    `except Exception` (nba_lock_props inside the news watcher) keep the rest of their run going; CLIs exit 4."""


class Report:
    def __init__(self, kind: str):
        self.kind = kind
        self.block, self.quarantine, self.flags, self.info = [], [], [], []
        self.quarantine_keys: set[str] = set()

    def add(self, level: str, code: str, msg: str, **extra):
        rec = {"code": code, "msg": msg, **extra}
        {"block": self.block, "quarantine": self.quarantine, "flag": self.flags, "info": self.info}[level].append(rec)

    @property
    def blocked(self) -> bool:
        return bool(self.block)

    def to_json(self) -> dict:
        return {"kind": self.kind, "blocked": self.blocked, "block": self.block, "quarantine": self.quarantine,
                "flags": self.flags, "info": self.info}

    def summary(self) -> str:
        s = f"GUARD ({self.kind}): {'BLOCKED' if self.blocked else 'ok'} - {len(self.block)} block, " \
            f"{len(self.quarantine)} quarantined, {len(self.flags)} flags"
        return s

    def markdown(self) -> str:
        md = [f"# Projection guard ({self.kind}): {'BLOCKED' if self.blocked else 'passed'}", ""]
        for title, items in (("Blocking problems (build stopped)", self.block),
                             ("Quarantined props lines (dropped, player fell back)", self.quarantine),
                             ("Flags (check before lock, nothing changed)", self.flags), ("Info", self.info)):
            if items:
                md += [f"## {title}", ""] + [f"- [{x['code']}] {x['msg']}" for x in items] + [""]
        if len(md) == 2:
            md.append("No problems found.")
        return "\n".join(md)

    def write(self, folder, stem: str = "guard"):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        json.dump(self.to_json(), open(folder / f"{stem}.json", "w"), indent=1)
        (folder / f"{stem}.md").write_text(self.markdown(), encoding="utf-8")

    def print(self, log=print, limit: int = 25):
        log(self.summary())
        for lvl, items in (("BLOCK", self.block), ("QUARANTINE", self.quarantine), ("FLAG", self.flags)):
            for x in items[:limit]:
                log(f"  {lvl} [{x['code']}] {x['msg']}")
            if len(items) > limit:
                log(f"  ... {len(items) - limit} more {lvl.lower()} lines in guard.md")


# ------------------------------------------------------------------ structure (any projection file)
def _structure(rep: Report, dk_rows: list[dict], proj: list[dict]):
    """Projection rows vs the DK file: names, teams, duplicates, bad numbers, unprojected expensive players."""
    dk_by = defaultdict(list)
    for r in dk_rows:
        if (r.get("Roster Position") or "") == "CPT":
            continue                                           # Showdown: the UTIL row is the player
        dk_by[norm_name(r.get("Name") or "")].append(r)
    dup_dk = {n: rs for n, rs in dk_by.items() if len({r.get("ID") for r in rs}) > 1}
    for n, rs in dup_dk.items():
        rep.add("flag", "dk_same_name", f"{len(rs)} DK players named {rs[0].get('Name')} "
                f"({', '.join(sorted(team(r.get('TeamAbbrev')) for r in rs))}): projections join by name, check both")
    seen = {}
    for p in proj:
        nm = p.get("name") or p.get("Name") or ""
        n = norm_name(nm)
        v = _f(p.get("proj"))
        if n in seen:
            if v != seen[n]:
                rep.add("block", "dup_projection", f"{nm} has two projection rows ({seen[n]} and {v})")
            continue
        seen[n] = v
        if n not in dk_by:
            rep.add("block", "not_on_slate", f"projection for {nm} ({p.get('team')}), who is not in the DK file")
            continue
        if v is None or v < 0:
            rep.add("block", "bad_number", f"{nm} projection is {p.get('proj')!r}")
        elif v > MAX_PROJ:
            rep.add("block", "absurd", f"{nm} projected {v:.1f} DK points (> {MAX_PROJ:.0f})")
        dk_teams = {team(r.get("TeamAbbrev")) for r in dk_by[n]}
        if p.get("team") and team(p.get("team")) not in dk_teams:
            rep.add("block", "team_mismatch", f"{nm}: projection team {p.get('team')}, DK team {'/'.join(sorted(dk_teams))}")
        for q in ("p25", "p50", "p75", "p85", "p95", "p99"):
            qv = _f(p.get(q))
            if p.get(q) not in (None, "") and (qv is None or qv < 0 or qv > 2 * MAX_PROJ):
                rep.add("block", "bad_number", f"{nm} {q} is {p.get(q)!r}")
                break
    for n, rs in dk_by.items():
        r = rs[0]
        sal = _f(r.get("Salary")) or 0
        if n not in seen and sal >= UNPROJ_SAL and (r.get("Status") or "").strip().upper() not in OUT:
            rep.add("flag", "unprojected", f"{r.get('Name')} (${int(sal)}, {team(r.get('TeamAbbrev'))}) has no projection "
                    f"and DK doesn't list him Out: no props and no recent games? He is treated as 0")
    return dk_by, seen


def check_build(dk_rows: list[dict], proj: list[dict]) -> Report:
    """What build_lineups_sport runs on any projection file before it builds."""
    rep = Report("build")
    dk_by, _ = _structure(rep, dk_rows, proj)
    _value_flags(rep, dk_by, proj, {})
    return rep


# ------------------------------------------------------------------ props joins (props_nba)
def props_key_for(dk_name: str, means: dict) -> str | None:
    """Which props name props_nba.match_players gave this DK player (exact first, else the loose key)."""
    n = norm_name(dk_name)
    if n in means:
        return n
    ks = [k for k in means if name_key(k) == name_key(n)]
    return ks[0] if len(ks) == 1 else None


def _value_flags(rep: Report, dk_by: dict, proj: list[dict], l10: dict):
    for p in proj:
        nm = p.get("name") or ""
        n = norm_name(nm)
        v, sal = _f(p.get("proj")), _f(p.get("salary"))
        if n not in dk_by or v is None:
            continue
        sal = sal or _f(dk_by[n][0].get("Salary")) or 0
        if sal >= 4000 and v / (sal / 1000) > VALUE_HI:
            rep.add("flag", "value_high", f"{nm} ${int(sal)} projected {v:.1f} = {v / (sal / 1000):.1f}x salary ({p.get('source')})")
        if sal >= VALUE_LO_SAL and v / (sal / 1000) < VALUE_LO and v > 0:
            rep.add("flag", "value_low", f"{nm} ${int(sal)} projected only {v:.1f} = {v / (sal / 1000):.1f}x salary ({p.get('source')})")
        a = l10.get(n)
        if a is not None and abs(v - a) > max(L10_ABS, L10_REL * a):
            rep.add("flag", "vs_last10", f"{nm} projected {v:.1f} vs last-10 DK avg {a:.1f} ({p.get('source')})")


def check_props(dk_rows: list[dict], proj: list[dict], means: dict, book: dict | None = None, kalshi: dict | None = None,
                kalshi_teams: dict | None = None, book_games: dict | None = None, l10: dict | None = None) -> Report:
    """props_nba's projections + the props they came from.

    means         merged {norm_name: {stat: mean}} used for the build
    book, kalshi  the two sources before the merge (to spot one name hiding two players)
    kalshi_teams  {norm_name: team} read from Kalshi tickers (props_nba.from_kalshi.teams)
    book_games    {norm_name: [away, home]} of the sportsbook event each line came from
    l10           {norm_name: last-10 DK points average}"""
    rep = Report("props")
    book, kalshi = book or {}, kalshi or {}
    kalshi_teams, book_games, l10 = kalshi_teams or {}, book_games or {}, l10 or {}
    dk_by, _ = _structure(rep, dk_rows, proj)
    users = defaultdict(list)            # props key -> DK players using it
    n_props = 0
    for p in proj:
        if not str(p.get("source") or "").startswith("props"):
            continue
        nm = p.get("name") or ""
        n = norm_name(nm)
        if n not in dk_by:
            continue
        n_props += 1
        k = props_key_for(nm, means)
        if k is None:
            rep.add("block", "props_untraceable", f"{nm} has a props projection but no single props line matches his name")
            continue
        users[k].append(nm)
        rp, kp0 = _f(p.get("pts")), _f((means.get(k) or {}).get("pts"))
        if rp is not None and kp0 is not None and abs(rp - kp0) > 0.05:
            src = [x for x, v in means.items() if _f((v or {}).get("pts")) is not None and abs(_f(v["pts"]) - rp) < 0.01 and x != k]
            rep.add("block", "props_mismatch", f"{nm}'s projection uses points {rp:.2f}, but his own props line '{k}' says "
                    f"{kp0:.2f}" + (f" (same points as '{src[0]}')" if src else "") + ": the props join gave him another line")
            continue
        my_team = team(p.get("team") or dk_by[n][0].get("TeamAbbrev"))
        kt = kalshi_teams.get(k)
        bg = book_games.get(k)
        evidence = None
        if kt and k in kalshi:
            if team(kt) != my_team:
                rep.quarantine_keys.add(k)
                rep.add("quarantine", "kalshi_team", f"{nm} ({my_team}) got the Kalshi line of '{k}' on {team(kt)}")
                continue
            evidence = "kalshi"
        if bg and k in book:
            if my_team not in {team(t) for t in bg}:
                rep.quarantine_keys.add(k)
                rep.add("quarantine", "book_game", f"{nm} ({my_team}) got the sportsbook line of '{k}' from {'@'.join(bg)}")
                continue
            evidence = evidence or "books"
        if k != n:
            rep.add("flag", "loose_match", f"{nm} <- props name '{k}' (not exact; team {'checked by ' + evidence if evidence else 'NOT checked'})")
        if len(dk_by[n]) > 1:
            rep.quarantine_keys.add(k)
            rep.add("quarantine", "dk_same_name", f"'{k}' props: {len(dk_by[n])} DK players share the name {nm} - can't tell whose line it is")
        bp, kp = (book.get(k) or {}).get("pts"), (kalshi.get(k) or {}).get("pts")
        if bp and kp and abs(bp - kp) / max(bp, kp) > SRC_GAP:
            rep.add("flag", "source_gap", f"{nm}: sportsbook points mean {bp:.1f} vs Kalshi {kp:.1f} - same player in both?")
    for k, who in users.items():
        if len(set(who)) > 1:
            rep.quarantine_keys.add(k)
            rep.add("quarantine", "shared_line", f"props line '{k}' feeds {len(set(who))} DK players: {', '.join(sorted(set(who)))}")
    # props names from the slate's own sportsbook games with no DK player: a missed join (name spelled differently)
    dk_keys = {name_key(n) for n in dk_by}
    for k in sorted(set(book) - set(dk_by)):
        if k in users:
            continue
        g = book_games.get(k)
        rep.add("info", "book_unmatched", f"sportsbook line for '{k}'{' (' + '@'.join(g) + ')' if g else ''} matched no DK player"
                + (" - a DK player has the same initial + last name" if name_key(k) in dk_keys else ""))
    # off-slate Kalshi names that look like a slate player (the 12/16 bug shape): info, they are not used
    for k in sorted(set(kalshi) - set(dk_by) - set(users)):
        if name_key(k) in dk_keys:
            rep.add("info", "lookalike", f"Kalshi line for '{k}' ({kalshi_teams.get(k) or 'team ?'}) not used: "
                    f"a slate player shares the initial + last name")
    if n_props >= 10 and len(rep.quarantine_keys) > QUARANTINE_BLOCK_SHARE * n_props:
        rep.add("block", "join_broken", f"{len(rep.quarantine_keys)} of {n_props} props lines failed their team check - "
                f"the props join itself looks broken")
    _value_flags(rep, dk_by, proj, l10)
    return rep


def rows_to_dicts(header: list[str], rows: list[list]) -> list[dict]:
    return [dict(zip(header, r)) for r in rows]

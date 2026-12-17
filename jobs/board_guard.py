"""Pre-build guardrails for the NFL board (build_lineups.py): catch input bugs before they reach a lineup.

The NFL props join is exact-name with a team check (props.pick_candidate), so the 12/16 NBA bug shape (a player
getting another player's line) is guarded at the source. This runs on what the builder actually loaded, right before it
builds, and catches what a join or a refresh can still get wrong:

  block  duplicate players on the board, NaN / negative / absurd projections, the sim file missing more than 20% of
         the projected players. The build stops (exit 4)
         unless --skip-guard is passed after reading the report.
  flag   props far from the sim (x2.5 / x0.4), projection far off salary, an expensive starter projected near 0 while
         not listed Out, a player with no opponent (not in a slate game), sportsbook props missing for most players.

    python jobs/build_lineups.py ... --guard-out research/live/wk15/guard_0930.md
"""
from __future__ import annotations

import math
from collections import Counter

MAX_MEAN = 60.0
PROPS_HI, PROPS_LO = 2.5, 0.4
VALUE_HI = 4.2                 # NFL DK points per $1K: the best real projections sit near 3.5
STARTER_SAL = {"QB": 6000, "RB": 6500, "WR": 6500, "TE": 5500}
OUT = {"OUT", "IR", "O", "SUSP", "PUP"}


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def check_board(rows: list[dict], matrix: dict | None = None, ext: dict | None = None, status=None):
    from sports.proj_guard import Report
    rep = Report("nfl board")
    status = status or (lambda r: (r.get("status") or "").upper())
    ids = Counter(r.get("site_player_id") for r in rows)
    for i, c in ids.items():
        if c > 1:
            rep.add("block", "dup_player", f"site_player_id {i} is on the board {c} times")
    names = Counter((r.get("player_name"), r.get("team"), r.get("position")) for r in rows)
    for (n, t, p), c in names.items():
        if c > 1:
            rep.add("flag", "dup_name", f"{n} ({t} {p}) is on the board {c} times with different ids")
    projected = 0
    for r in rows:
        nm = f"{r.get('player_name')} ({r.get('team')} {r.get('position')})"
        m, sal = _f(r.get("mean")), _f(r.get("salary")) or 0
        st = status(r)
        if r.get("mean") is not None and (m is None or m < 0):
            rep.add("block", "bad_number", f"{nm} mean is {r.get('mean')!r}")
            continue
        if m is not None and m > MAX_MEAN:
            rep.add("block", "absurd", f"{nm} projected {m:.1f}")
        if m is None:
            continue
        if m > 0 and st not in OUT:
            projected += 1
        if not r.get("opponent") and m > 0:
            rep.add("flag", "no_game", f"{nm} has no opponent: not in a slate game?")
        pv = _f(r.get("props"))
        if pv is not None and m >= 1 and st not in OUT and max(pv, m) >= 6 and (pv / m > PROPS_HI or pv / m < PROPS_LO):
            rep.add("flag", "props_vs_sim", f"{nm} props {pv:.1f} vs sim {m:.1f} - wrong line, or a role change the sim missed?")
        if r.get("position") != "DST" and sal >= 4000 and m / (sal / 1000) > VALUE_HI:
            rep.add("flag", "value_high", f"{nm} ${int(sal)} projected {m:.1f} = {m / (sal / 1000):.1f}x")
        if st not in OUT and sal >= STARTER_SAL.get(r.get("position"), 99999) and m < 3:
            rep.add("flag", "starter_zero", f"{nm} ${int(sal)} projected {m:.1f} but not listed Out")
    if matrix is not None and projected:
        miss = [r for r in rows if (_f(r.get("mean")) or 0) > 2 and status(r) not in OUT and r.get("site_player_id") not in matrix]
        if len(miss) > 0.2 * projected:
            rep.add("block", "sim_missing", f"{len(miss)} of {projected} projected players are not in the sim file")
        elif miss:
            rep.add("flag", "sim_missing", f"{len(miss)} projected players not in the sim file: "
                    + ", ".join(str(r.get("player_name")) for r in miss[:8]))
    skill = [r for r in rows if r.get("position") in ("QB", "RB", "WR", "TE") and (_f(r.get("mean")) or 0) >= 8 and status(r) not in OUT]
    books = sum(1 for r in skill if "odds" in (r.get("props_src") or []))
    if skill and books < 0.5 * len(skill):
        rep.add("flag", "few_book_props", f"only {books} of {len(skill)} fantasy-relevant players have sportsbook props")
    return rep

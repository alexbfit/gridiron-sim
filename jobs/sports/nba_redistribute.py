"""Redistribute a ruled-out NBA player's minutes (and projection) to his teammates.

NOT USED LIVE since 2026-12-22: with actual injury-report outs it was less accurate than leaving teammates alone in all
three seasons, because the team total it preserves averages 264 minutes, not 240 (research ledger N82). Kept for the labs.

    from sports.nba_redistribute import redistribute
    new = redistribute(players, out_ids)      # {id: (minutes, proj)} for every player in `players`

players: list of dicts with id, team, pos (DK string like "PG/SG" or a list), minutes (pre-news projected minutes),
proj (pre-news DK projection). out_ids: ids newly ruled out. Out players get (0, 0).

Each out minute goes to an active teammate at a rate that depends on the teammate's projected minutes and on how
close his position is to the out player's (same group G/F/C, adjacent G-F or F-C, or far G-C). The rates are fitted
on ESPN box scores 2023-25 (1,583 team-games with a 20+ mpg player out). On held-out 2025-27 games (906 events,
10,899 teammate-games) they cut teammates' minutes MAE from 6.04 to 5.64 and DK MAE from 8.78 to 8.58, and lift the
per-game rank correlation with actual DK points from .571 to .574. A same-position proportional split does worse
than no change (7.55 vs 7.14 minutes MAE), so it is not used. Projections scale with minutes (per-minute production
unchanged: a usage bump made MAE worse on the hold-out). Team minutes are then rescaled to the pre-news team total,
with no one above 42. Backtest code: backtests/nbapbp (absence.py, redist_fit.py) on branch claude/project-thread-iakk2a.
"""
from __future__ import annotations

# rate per out minute by teammate projected-minutes bin (<12, 12-20, 20-28, 28-34, 34+) x (same, adjacent, far)
RATES = [[0.1406, 0.0985, 0.0645], [0.1097, 0.0861, 0.0567], [0.0570, 0.0249, 0.0096], [0.0197, 0.0039, 0.0], [0.0, 0.0, 0.0049]]
BINS = (12, 20, 28, 34)
MAX_MIN = 42.0


def pos_group(pos) -> str:
    s = "/".join(pos) if isinstance(pos, (list, tuple, set)) else str(pos or "")
    if "C" in s.replace("UTIL", ""):
        return "C"
    if "G" in s:
        return "G"
    return "F"


def _rel(a: str, b: str) -> int:
    if a == b:
        return 0
    return 1 if {a, b} in ({"G", "F"}, {"F", "C"}) else 2


def _bin(m: float) -> int:
    return sum(m >= x for x in BINS)


def redistribute(players: list[dict], out_ids) -> dict:
    out_ids = set(out_ids)
    res = {p["id"]: (float(p.get("minutes") or 0.0), float(p.get("proj") or 0.0)) for p in players}
    teams = {p["team"] for p in players if p["id"] in out_ids}
    for t in teams:
        mates = [p for p in players if p["team"] == t]
        outs = [p for p in mates if p["id"] in out_ids]
        act = [p for p in mates if p["id"] not in out_ids and (p.get("minutes") or 0) > 0]
        before = sum(float(p.get("minutes") or 0) for p in mates)
        new = {}
        for p in act:
            m = float(p["minutes"]); g = pos_group(p.get("pos")); b = _bin(m)
            add = sum(RATES[b][_rel(g, pos_group(o.get("pos")))] * float(o.get("minutes") or 0) for o in outs)
            new[p["id"]] = m + max(add, 0.0)
        # keep the team total, cap individual minutes
        tot = sum(new.values())
        if tot > 0 and before > 0:
            k = before / tot
            for _ in range(5):
                capped = {i: min(v * k, MAX_MIN) for i, v in new.items()}
                free = sum(v for i, v in new.items() if v * k < MAX_MIN)
                over = before - sum(capped.values())
                if over <= 1e-6 or free <= 0:
                    break
                k *= 1 + over / (free * k)
            new = {i: min(v * k, MAX_MIN) for i, v in new.items()}
        for p in mates:
            if p["id"] in out_ids:
                res[p["id"]] = (0.0, 0.0)
            elif p["id"] in new:
                m0 = float(p["minutes"])
                res[p["id"]] = (new[p["id"]], float(p.get("proj") or 0.0) * new[p["id"]] / m0)
    return res


if __name__ == "__main__":       # tiny self-check
    ps = [dict(id=i, team="BOS", pos=pos, minutes=m, proj=m * 1.0) for i, (pos, m) in enumerate(
        [("PG", 36), ("SG", 32), ("SF", 34), ("PF", 30), ("C", 28), ("PG", 18), ("SF", 20), ("C", 16), ("SG", 14), ("PF", 12)])]
    r = redistribute(ps, {0})
    print({i: round(v[0], 1) for i, v in r.items()}, round(sum(v[0] for v in r.values()), 1))

"""Projected field ownership per player, written per slate (roadmap Q534).

H2 = per-position softmax of a*z(value) + b*z(proj) over the eligible players, x roster slots x 100, capped at 60%.
Coefficients were fit on OUR blend projection (the builder's proj) against real Millionaire %drafted, 2026 weeks 3-13,
with the softmax over every eligible pool player (live-like support). Hold-out (fit wks 3-8, test 9-13; 2,739 matched
player-weeks): MAE 1.93 / corr .600 vs the live heuristic 2.14 / .576. A Q-tag term did not help on our blend (our
projection already discounts Q players), so it is left out. Informational only: nothing in selection reads it yet.

Use from build_lineups (--own-out PATH) so it sees the exact projection the build used, then grade the file after the
contest with jobs/own_grade.py against the DK standings export."""
import csv

import numpy as np

H2 = {  # per position: a (value), b (projection)
    "QB": (0.096, 1.588), "RB": (0.701, 0.629), "WR": (0.530, 0.763), "TE": (0.658, 0.628), "DST": (0.137, -0.204)}
SLOTS = {"QB": 1.0, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1.0}
CAP = 60.0


def h2_own(rows, proj, eff_status, out_statuses):
    """{site_player_id: projected own%} for the eligible players of a classic slate."""
    out = {}
    for pos, slots in SLOTS.items():
        pool = [r for r in rows if r["position"] == pos and proj(r) > 0 and r.get("salary") and eff_status(r) not in out_statuses]
        if not pool:
            continue
        pr = np.array([proj(r) for r in pool]); val = pr / (np.array([r["salary"] for r in pool]) / 1000)
        z = lambda a: (a - a.mean()) / (a.std() or 1)
        a, b = H2[pos]; w = np.exp(a * z(val) + b * z(pr))
        for r, wi in zip(pool, w):
            out[r["site_player_id"]] = float(min(CAP, 100 * slots * wi / w.sum()))
    return out


def write(path, slate_key, rows, proj, own_used, eff_status, out_statuses, rooms=None):
    """CSV: one row per board player with the build's projection, the ownership the build used, and H2's.
    rooms: optional {label: {site_player_id: own %}} (own_model.by_room), written as own_<label> columns."""
    rooms = {k: v for k, v in (rooms or {}).items() if v}
    h2 = h2_own(rows, proj, eff_status, out_statuses)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["slate_key", "site_player_id", "player_name", "position", "team", "salary", "status", "proj", "own_used", "own_h2"]
                   + [f"own_{k}" for k in rooms])
        for r in sorted(rows, key=lambda r: -(h2.get(r["site_player_id"], 0))):
            i = r["site_player_id"]
            w.writerow([slate_key, i, r["player_name"], r["position"], r["team"], int(r["salary"] or 0), eff_status(r) or "",
                        round(proj(r), 2), round(own_used.get(i, 0.0), 2), round(h2.get(i, 0.0), 2)]
                       + [round(v.get(i, 0.0), 2) for v in rooms.values()])
    return len(rows)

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


def write(path, slate_key, rows, proj, own_used, eff_status, out_statuses):
    """CSV: one row per board player with the build's projection, the ownership the build used, and H2's."""
    h2 = h2_own(rows, proj, eff_status, out_statuses)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["slate_key", "site_player_id", "player_name", "position", "team", "salary", "status", "proj", "own_used", "own_h2"])
        for r in sorted(rows, key=lambda r: -(h2.get(r["site_player_id"], 0))):
            i = r["site_player_id"]
            w.writerow([slate_key, i, r["player_name"], r["position"], r["team"], int(r["salary"] or 0), eff_status(r) or "",
                        round(proj(r), 2), round(own_used.get(i, 0.0), 2), round(h2.get(i, 0.0), 2)])
    return len(rows)


# ------------------------------------------------------------------ Showdown (roadmap Q542)
# Per game and slot: softmax of w0*z(proj) + w1*z(value) + a position term (QB = 0), x 100 for CPT (one slot) and
# x 500 for FLEX (five slots), FLEX capped at 100. value = proj / (FLEX salary / 1000). Fit on 38 real 2024 Showdown boards
# (largest contest per game, SaberSim archive) with SaberSim projections; kickers labelled from nflverse rosters.
# 5-fold CV by game: CPT MAE 1.16 / corr .914, FLEX MAE 5.44 / corr .888. Live feeds our projection, so expect some drift.
SD_POS = ("RB", "WR", "TE", "K", "DST")
SD_W = {"cpt": (1.402, -0.025, 0.276, 0.334, 0.367, 0.127, 0.835),
        "flex": (0.866, 0.035, -0.040, 0.138, 0.242, 0.611, 0.454)}
SD_TOT = {"cpt": (100.0, 100.0), "flex": (500.0, 100.0)}   # (slot total, per-player cap)


def sd_own(players):
    """players: {name: dict(pos, sal (FLEX salary), proj)} -> {name: (cpt %, flex %)}; players with proj <= 0 get 0."""
    pool = [n for n, p in players.items() if p["proj"] > 0 and p["sal"] > 0]
    out = {n: (0.0, 0.0) for n in players}
    if not pool:
        return out
    pr = np.array([players[n]["proj"] for n in pool], float); val = pr / (np.array([players[n]["sal"] for n in pool]) / 1000)
    z = lambda a: (a - a.mean()) / (a.std() or 1)
    res = {}
    for slot, w in SD_W.items():
        lin = w[0] * z(pr) + w[1] * z(val) + sum(w[2 + k] * np.array([players[n]["pos"] == q for n in pool]) for k, q in enumerate(SD_POS))
        e = np.exp(lin - lin.max()); tot, cap = SD_TOT[slot]
        res[slot] = np.minimum(cap, tot * e / e.sum())
    for i, n in enumerate(pool):
        out[n] = (float(res["cpt"][i]), float(res["flex"][i]))
    return out


def sd_write(path, label, players):
    """CSV for a Showdown build: name, position, team, FLEX salary, proj, own_cpt, own_flex, own_total (sorted by total)."""
    own = sd_own(players)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "player_name", "position", "team", "salary", "proj", "own_cpt", "own_flex", "own_total"])
        for n in sorted(players, key=lambda n: -sum(own[n])):
            p = players[n]; c, x = own[n]
            w.writerow([label, n, p["pos"], p["team"], p["sal"], round(p["proj"], 2), round(c, 2), round(x, 2), round(c + x, 2)])
    return own

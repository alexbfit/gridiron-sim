"""NBA DraftKings classic ownership model: a conditional logit fitted on real field ownership.

    share_i = exp(w . x_i) / sum_j exp(w . x_j)  over the slate's projected players;  own_i = 800% * share_i

Features (standardised with the fit's mu / sd, nba_own.json): value (proj per $1K) and its square, proj, salary,
value for <= $4.5K players, ceiling ratio p95 / proj, implied team total vs the slate mean, |spread|, log rank of
the player's value and projection on the slate, C / G flags. Fitted on the 2024-25 SaberSim archive (119 DK main
slates, the largest 150-max field's actual ownership); on the 2025-26 hold-out (70 slates) it matches the real
field at corr .88 / rank corr .94 / MAE 2.5 points, against SaberSim's own pre-lock projection at .90 / .93 / 2.3.

Used ONLY as a tie-break (Opts.own_tie): lineups are ranked by the ceiling stat first, ownership breaks near-ties.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

# The raw softmax has no ceiling: on live nights with many stars unprojected it put single players at 100-170%. Real
# 150-max fields top out near 70%. Graded on 4 live December nights against the real mini-MAX fields, a 65% cap cut the
# average miss from 2.65 to 2.43 points (better or equal on every night); a softer softmax did not help.
CAP = 65.0
_MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nba_own.json")


def _x(p: dict, vrank: float, prank: float, tt_mean: float) -> list[float]:
    proj, sal = p["proj"], max(p["salary"], 1)
    value = proj / (sal / 1000)
    ceil = min(3.0, max(1.0, (p["q"].get(95) or proj) / max(proj, 1)))
    tt = p.get("team_total")
    sp = p.get("spread")
    pos = p.get("pos") or set()
    return [value, value ** 2, proj / 10, sal / 1000, value * (sal <= 4500), ceil,
            ((tt if tt is not None else tt_mean) - tt_mean) / 5, (abs(sp) if sp is not None else 5) / 5,
            math.log1p(vrank), math.log1p(prank), float("C" in pos), float(bool(pos & {"PG", "SG", "G"}))]


def _cap(own: np.ndarray, cap: float = CAP) -> np.ndarray:
    """No player above `cap` %; the excess is spread over the others in proportion, so the slate still sums to 800%."""
    own = own.copy()
    for _ in range(50):
        over = own > cap
        if not over.any() or over.all():
            break
        extra = float((own[over] - cap).sum()); own[over] = cap
        free = own < cap
        own[free] += extra * own[free] / own[free].sum()
    return own


def predict(players: list[dict], model_path: str = _MODEL) -> list[float]:
    """Projected ownership % for each player (0 for proj 0). Also stores it as p['own_pred']."""
    m = json.load(open(model_path))
    w, mu, sd = (np.array(m[k]) for k in ("w", "mu", "sd"))
    live = [p for p in players if p["proj"] > 0 and p["salary"] > 0 and not p.get("cpt")]
    if not live:
        return [0.0] * len(players)
    vals = sorted((p["proj"] / (p["salary"] / 1000) for p in live), reverse=True)
    projs = sorted((p["proj"] for p in live), reverse=True)
    tts = [p["team_total"] for p in live if p.get("team_total") is not None]
    tt_mean = sum(tts) / len(tts) if tts else 112.0
    X = []
    for p in live:
        v = p["proj"] / (p["salary"] / 1000)
        vrank = 1 + sum(1 for x in vals if x > v)              # rank with ties -> best rank (pandas 'average' is close)
        prank = 1 + sum(1 for x in projs if x > p["proj"])
        X.append(_x(p, vrank, prank, tt_mean))
    s = ((np.array(X) - mu) / sd) @ w
    e = np.exp(s - s.max())
    own = _cap(800.0 * e / e.sum())
    by_id = {id(p): float(o) for p, o in zip(live, own)}
    for p in players:
        p["own_pred"] = by_id.get(id(p), 0.0)
    return [p["own_pred"] for p in players]

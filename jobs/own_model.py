"""Trained classic (salary-cap) field ownership for NFL DraftKings main slates (LightGBM, jobs/models/cl_own.txt).

One row per eligible player; the model predicts the share of Millionaire-type field lineups that roster him from
pre-lock inputs only: salary, projection, value, ranks within position, team / game projection totals, the role inside
his team's position room and the H2 softmax (jobs/ownership.py form) as a feature. Predictions are scaled so the slate
sums to 900% (9 roster slots).

Training (research/field-own-2/ in project files): 39 SaberSim-archive main slates 2024-25 (SaberSim projection, real
Millionaire %drafted) plus 2026 weeks 3-13 with OUR blend projection (weight 3). Leave-one-week-out on 2026 weeks 3-13
with our projection (4,547 pool players, real Millionaire ownership):

    model                         avg miss   corr   top-10 chalk found (of 110)
    old build heuristic             1.53     .81     56
    H2 (leave-week-out refit)       1.00     .88     69
    this model                      0.89     .90     75
    SaberSim pre-lock ownership     0.81     .93     76

It is calibrated where it says 15%+ (bias -0.1 pts; H2 +2.0, heuristic -4.9). What is left against SaberSim is the
projection itself: fed SaberSim's projection the same model reaches 0.82.

    own = predict(rows, proj)        # {site_player_id: own %}, {} if the model can't load
"""
from __future__ import annotations

import os

import numpy as np

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "cl_own.txt")
POS = ["QB", "RB", "WR", "TE", "DST"]
H2 = {"QB": (0.096, 1.588), "RB": (0.701, 0.629), "WR": (0.530, 0.763), "TE": (0.658, 0.628), "DST": (0.137, -0.204)}
SLOTS = {"QB": 1.0, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1.0}
FEATS = ["salary", "p", "value", "z_proj", "z_value", "r_proj", "r_value", "r_sal", "n_pos", "pos_i", "team_proj", "game_proj",
         "n_games", "game_rank", "qb_team", "val_gap_top", "proj_gap_top", "tp_rank", "tp_share", "h2"]
_booster = None


def _rank_desc(a, method="average"):
    from scipy.stats import rankdata
    return rankdata(-np.asarray(a, float), method=method)


def _z(a):
    s = a.std(ddof=1) if len(a) > 1 else 0.0
    return (a - a.mean()) / (s if s > 0 else 1.0)


def features(pos, salary, team, opp, proj):
    """Feature matrix (n x len(FEATS)) for players that all have proj > 0, salary > 0 and a position in POS."""
    pos = np.asarray(pos, object); team = np.asarray(team, object); opp = np.asarray(opp, object)
    sal = np.asarray(salary, float); p = np.asarray(proj, float)
    n = len(p); value = p / sal * 1000
    f = {k: np.zeros(n) for k in FEATS}
    f["salary"], f["p"], f["value"] = sal, p, value
    for q in set(pos):
        m = pos == q
        f["z_proj"][m] = _z(p[m]); f["z_value"][m] = _z(value[m])
        f["r_proj"][m] = _rank_desc(p[m]); f["r_value"][m] = _rank_desc(value[m]); f["r_sal"][m] = _rank_desc(sal[m])
        f["n_pos"][m] = m.sum(); f["pos_i"][m] = POS.index(q)
        f["val_gap_top"][m] = value[m] - value[m].max(); f["proj_gap_top"][m] = p[m] - p[m].max()
        a, b = H2[q]
        w = np.exp(a * f["z_value"][m] + b * f["z_proj"][m]); f["h2"][m] = np.minimum(60.0, 100 * SLOTS[q] * w / w.sum())
    tt = {t: p[team == t].sum() for t in set(team)}
    f["team_proj"] = np.array([tt[t] for t in team])
    f["game_proj"] = f["team_proj"] + np.array([tt.get(o, tt[t]) for t, o in zip(team, opp)])
    f["n_games"][:] = len(tt) / 2
    f["game_rank"] = _rank_desc(f["game_proj"], "dense")
    qb = {t: (p[(team == t) & (pos == "QB")].max() if ((team == t) & (pos == "QB")).any() else 0.0) for t in tt}
    f["qb_team"] = np.array([qb[t] for t in team])
    for t in tt:
        for q in set(pos[team == t]):
            m = (team == t) & (pos == q)
            f["tp_rank"][m] = _rank_desc(p[m]); f["tp_share"][m] = p[m] / p[m].sum()
    return np.column_stack([f[k] for k in FEATS])


def _load():
    global _booster
    if _booster is None:
        import lightgbm as lgb
        _booster = lgb.Booster(model_file=MODEL)
    return _booster


def predict(rows, proj, eff_status=None, out_statuses=()):
    """{site_player_id: projected own %} over the eligible players (proj > 0, salary, classic position, not ruled out).

    rows: board dicts with site_player_id, position, salary, team, opponent. proj: callable row -> projection.
    Returns {} when the model or LightGBM is unavailable, so callers can fall back to the heuristic."""
    pool = [r for r in rows if r.get("position") in POS and r.get("salary") and proj(r) > 0
            and (eff_status is None or eff_status(r) not in out_statuses)]
    if len(pool) < 20:
        return {}
    try:
        booster = _load()
    except Exception:
        return {}
    X = features([r["position"] for r in pool], [r["salary"] for r in pool], [r.get("team") or "" for r in pool],
                 [r.get("opponent") or "" for r in pool], [proj(r) for r in pool])
    y = booster.predict(X)
    y = y / y.sum() * 900.0
    return {r["site_player_id"]: float(v) for r, v in zip(pool, y)}

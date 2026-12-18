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

Ownership by room (jobs/models/cl_own_size.txt): the model above predicts a Millionaire-type field. by_room() reshapes
it for a room's entries, max entries per user and entry fee. Fitted on real ownership in 21,212 DraftKings main-slate
rooms on 50 Sundays 2024-26 (SaberSim public leaderboards; research/own-by-size/ in project files). Small and
single-entry rooms sit 15-35% heavier on the top chalk than the Millionaire; big 20-max and 150-max rooms look like it.
Fitted on 2024-25, tested on 2026 weeks 3-13 with OUR projection (leave-week-out base), average miss per player:

    room                     rooms   Millionaire-type own   by_room   where we say 20%+: bias before / after
    single entry             1,436        1.66                1.51        -7.8 / -0.8
    3-max                    1,225        1.50                1.45        -5.3 / -0.9
    4 to 19-max              1,369        1.27                1.24        -3.7 / -1.0
    20-max                     656        1.10                1.09        -1.7 / -0.3
    150-max                    200        1.00                1.00        -0.2 / -0.3

It is a reshape of the same ranking (the top-10 chalk it finds does not change), so the gain is in how MUCH of a small
room sits on the chalk. SaberSim's own pre-lock ownership is still closer in every room (0.69-1.43), because of the
projection underneath, not the room step: fed the real Millionaire ownership, by_room cuts single entry 1.05 -> 0.86.

Week 14 (12/13, never seen, 411 rooms, lock-time projection): single entry 1.27 -> 1.14, 3-max 1.16 -> 1.06, 20-max and
150-max unchanged.

    own_se = by_room(own, rows, *ROOMS["se"])       # or by_room(own, rows, entries, max_per_user, entry_fee)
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
SIZE_MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "cl_own_size.txt")
# Typical rooms (entries, max entries per user, entry fee $) for the per-room columns in the ownership file.
ROOMS = {"se": (100, 1, 20.0), "3max": (118, 3, 5.0), "20max": (150000, 20, 3.0), "150max": (120000, 150, 5.0)}
_booster = None
_size_booster = None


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


def room_features(base, pos, salary, n_games, entries, max_per_user, entry_fee):
    """Feature matrix for the room-size model: base ownership (Millionaire-type %), its rank / share within position,
    salary, slate size and the room (log entries, max per user capped at 150, log fee, log entries per allowed entry)."""
    b = np.clip(np.asarray(base, float), 0, None); pos = np.asarray(pos, object); n = len(b)
    rank = np.zeros(n); rel = np.zeros(n); pos_i = np.zeros(n)
    for q in set(pos):
        m = pos == q
        rank[m] = _rank_desc(b[m]); rel[m] = b[m] / max(b[m].max(), 0.01); pos_i[m] = POS.index(q)
    mx = max(1, int(max_per_user))
    one = np.ones(n)
    return np.column_stack([b, np.log(b + 0.05), rank, rel, pos_i, np.asarray(salary, float), one * n_games,
                            one * np.log(entries), one * min(mx, 150), one * np.log(max(float(entry_fee), 0.25)),
                            one * np.log(entries / mx)])


def by_room(own, rows, entries, max_per_user, entry_fee):
    """Reshape Millionaire-type ownership {site_player_id: %} for one room. Returns {} if it can't (model missing,
    fewer than 20 owned classic players, bad room), so callers keep the base ownership."""
    global _size_booster
    pool = [r for r in rows if r.get("position") in POS and r.get("salary") and own.get(r["site_player_id"], 0) > 0]
    if len(pool) < 20 or not entries or entries < 2 or not max_per_user:
        return {}
    try:
        if _size_booster is None:
            import lightgbm as lgb
            _size_booster = lgb.Booster(model_file=SIZE_MODEL)
    except Exception:
        return {}
    n_games = len({r.get("team") for r in pool if r.get("team")}) / 2
    X = room_features([own[r["site_player_id"]] for r in pool], [r["position"] for r in pool], [r["salary"] for r in pool],
                      n_games, float(entries), max_per_user, entry_fee)
    y = _size_booster.predict(X)
    y = y / y.sum() * sum(own[r["site_player_id"]] for r in pool)
    return {r["site_player_id"]: float(v) for r, v in zip(pool, y)}

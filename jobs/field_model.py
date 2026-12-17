"""Trained Showdown field model: player CPT/FLEX ownership and lineup duplicate counts (LightGBM).

Stage 1 predicts each player's CPT and FLEX ownership from pre-lock features (salary, projection, value, ranks, team share,
position, contest size, max entries). Stage 2 is a Poisson model of each legal lineup's copy count, offset by the
independence estimate from stage 1; its main signals are unspent salary, the old softmax logit, a CPT with his own QB,
captain position and the least-owned flex. Lineup probabilities are normalised over the legal lineups passed in.

Trained on 92 real 2024 DK NFL Showdown contests (SaberSim leaderboards, 1K-143K entries; stage 2 on out-of-fold stage 1
predictions). Held out on the three 2026 real fields (12/3 KC-LAR 70K, 12/7 DAL-SEA 65K, 12/10 MIN-NE 79K): the field
log-likelihood per entry beat the softmax (T 4, pen .25) on all three (+.39, +.39, +.83 nats). On TNF 12/10 the 32
lineups we entered had 5,934 real copies; the softmax said 509, this model 3,372 (median ratio to real .55 vs .09).
Research code and full results: project files research/field-own/.

    pf = lineup_pf(players, L, means, sals, field=79270, max_entries=20)   # sums to 1 over L
    copies = pf * (field - 1)
"""
from __future__ import annotations

import os

import numpy as np

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
POS = ["QB", "RB", "WR", "TE", "K", "DST"]
FEATS = ["sal", "proj", "value", "proj_rank", "sal_rank", "value_rank", "proj_rel", "z_proj", "z_value", "pos_i", "team_share",
         "fav", "team_pos_rank", "qb_proj_team", "logN", "log_mu", "n_play", "proj_gap_next"]
LF = ["f_ind", "live_lp", "gap", "lrank", "left", "n_fav", "n_k", "n_dst", "cpt_pos", "cpt_prank", "n_qb", "cpt_own_l",
      "min_flex_own_l", "logN", "log_mu", "stack_cpt_qb", "sum_prank"]
CAP = 50000
_boosters: dict = {}


def _booster(name):
    if name not in _boosters:
        import lightgbm as lgb
        _boosters[name] = lgb.Booster(model_file=os.path.join(MODELS, name))
    return _boosters[name]


def _rank_desc(a):
    """Average ranks, 1 = largest (pandas rank(ascending=False))."""
    from scipy.stats import rankdata
    return rankdata(-np.asarray(a, float), method="average")


def player_features(players, field, max_entries):
    """players: list of dicts with pos, team, sal (FLEX salary), proj. Returns (n x len(FEATS)) array."""
    proj = np.array([p["proj"] for p in players], float); sal = np.array([p["sal"] for p in players], float)
    team = np.array([p["team"] for p in players], object)
    pos = np.array([p["pos"] if p["pos"] in POS else ("DST" if p["pos"] in ("D", "DEF") else "WR") for p in players], object)
    value = proj / sal * 1000
    z = lambda a: (a - a.mean()) / (a.std(ddof=1) or 1)
    ts = {t: proj[team == t].sum() for t in set(team)}
    share = np.array([ts[t] for t in team]) / proj.sum()
    tpr = np.zeros(len(players))
    for t in set(team):
        for q in set(pos):
            m = (team == t) & (pos == q)
            if m.any():
                tpr[m] = _rank_desc(proj[m])
    qb = {t: proj[(team == t) & (pos == "QB")].max() if ((team == t) & (pos == "QB")).any() else 0.0 for t in set(team)}
    s = np.sort(proj)[::-1]
    gap = {v: (s[i] - s[i + 1] if i + 1 < len(s) else 0.0) for i, v in enumerate(s)}
    cols = dict(sal=sal, proj=proj, value=value, proj_rank=_rank_desc(proj), sal_rank=_rank_desc(sal), value_rank=_rank_desc(value),
                proj_rel=proj / proj.max(), z_proj=z(proj), z_value=z(value), pos_i=np.array([POS.index(p) for p in pos], float),
                team_share=share, fav=(share > .5).astype(float), team_pos_rank=tpr, qb_proj_team=np.array([qb[t] for t in team]),
                logN=np.full(len(players), np.log(field)), log_mu=np.full(len(players), np.log(max_entries)),
                n_play=np.full(len(players), float((proj >= 3).sum())), proj_gap_next=np.array([gap[v] for v in proj]))
    return np.column_stack([cols[f] for f in FEATS]), pos, team


def player_own(players, field, max_entries):
    """(cpt, flex) predicted ownership fractions; cpt sums to 1, flex to 5 over the players passed (proj > 0)."""
    X, _, _ = player_features(players, field, max_entries)
    oc = _booster("sd_own_cpt.txt").predict(X); of = _booster("sd_own_flex.txt").predict(X)
    return oc / oc.sum(), of / of.sum() * 5


HEAD_AT, HEAD_EXP = 40.0, 0.83


def head_shrink(pf, field):
    """Pull in the most-copied lineups: above HEAD_AT expected copies, copies grow as (c / HEAD_AT) ** HEAD_EXP.

    On 22 real 2026 fields of 20K+ entries (12/7, 12/10, 12/14 games; the model never saw 2026) expected copies were right
    from 1 to 100 (real/expected .91-1.12) but high above that: .77 at 100-300 and .63 at 300+. With the shrink those
    buckets read .89-1.10 and .80-1.06 per game, and the model's own top 20 lineups go from .72 to .95 real/expected."""
    c = np.asarray(pf, float) * field
    c = np.where(c > HEAD_AT, HEAD_AT * (c / HEAD_AT) ** HEAD_EXP, c)
    return c / c.sum()


def lineup_pf(players, L, means, sals, field, max_entries, temp=4.0, pen=0.25, head=True):
    """Probability that a field entry is each lineup in L (rows: CPT index, 5 FLEX indexes into players)."""
    L = np.asarray(L); means = np.asarray(means, float); sals = np.asarray(sals, float)
    _, pos_s, team = player_features(players, field, max_entries)
    oc, of = player_own(players, field, max_entries)
    oc = np.clip(oc, 1e-5, 1); of = np.clip(of, 1e-5, 1)
    proj = np.array([p["proj"] for p in players], float)
    pos = np.array([POS.index(p) for p in pos_s])
    ts = {t: proj[team == t].sum() for t in set(team)}; fav = max(ts, key=ts.get); isfav = (team == fav).astype(int)
    prank = _rank_desc(proj)
    lg = (means - means.max()) / temp - (CAP - sals) / 1000 * pen
    live_lp = lg - lg.max() - np.log(np.exp(lg - lg.max()).sum())
    lrank = np.log1p(np.argsort(np.argsort(-means, kind="stable"), kind="stable"))
    F = dict(
        f_ind=np.log(field) + np.log(oc[L[:, 0]]) + np.log(of[L[:, 1:]]).sum(1) - 5 * np.log(5) + np.log(120),
        live_lp=live_lp, gap=means.max() - means, lrank=lrank, left=(CAP - sals) / 1000.,
        n_fav=isfav[L].sum(1), n_k=(pos[L] == 4).sum(1), n_dst=(pos[L] == 5).sum(1), cpt_pos=pos[L[:, 0]], cpt_prank=prank[L[:, 0]],
        n_qb=(pos[L] == 0).sum(1), cpt_own_l=np.log(oc[L[:, 0]]), min_flex_own_l=np.log(of[L[:, 1:]]).min(1),
        logN=np.full(len(L), np.log(field)), log_mu=np.full(len(L), np.log(max_entries)),
        stack_cpt_qb=((pos[L[:, 1:]] == 0) & (team[L[:, 1:]] == team[L[:, 0]][:, None])).any(1).astype(int),
        sum_prank=prank[L].sum(1))
    X = np.column_stack([np.asarray(F[f], float) for f in LF])
    r = _booster("sd_dupes.txt").predict(X, raw_score=True) + F["f_ind"]
    p = np.exp(r - r.max())
    return head_shrink(p / p.sum(), field) if head else p / p.sum()


# ------------------------------------------------------------------ NBA Showdown
# Same two stages, fitted to 564 real DK NBA Showdown contests (SaberSim leaderboards, 2026-10-20 to 12-15, 169 games,
# up to 4 contest sizes per game). 5-fold leave-games-out: field log-likelihood per entry -7.04 vs the softmax's -7.45
# (T 4, pen .25), better in 98% of contests; real top-20 lineups got 58% of their copies predicted vs 33%.
# Caveat: fitted on SaberSim projections / minutes / p99; live feeds ours (props), which track them closely.
NBA_POS = ["PG", "SG", "SF", "PF", "C"]
NBA_FEATS = ["sal", "proj", "value", "proj_rank", "sal_rank", "value_rank", "proj_rel", "z_proj", "z_value", "pos_i", "team_share",
             "fav", "team_pos_rank", "logN", "log_mu", "n_play", "proj_gap_next", "mins", "p99r"]
NBA_LF = ["f_ind", "live_lp", "gap", "lrank", "left", "n_fav", "cpt_pos", "cpt_prank", "cpt_own_l", "min_flex_own_l", "logN", "log_mu",
          "sum_prank", "lrank_cpt", "gap_cpt", "left0", "left_le1", "n_top5", "own_sum_l", "n_cheap", "lrank_ceil"]


def _nba_pos(p):
    p = (p or "").split("/")[0].strip().upper()
    return p if p in NBA_POS else "SF"


def nba_player_features(players, field, max_entries):
    """players: dicts with pos (DK, e.g. "PG/SG"), team, sal, proj, mins (projected minutes, 0 if unknown), p99 (0 if unknown)."""
    proj = np.array([p["proj"] for p in players], float); sal = np.array([p["sal"] for p in players], float)
    team = np.array([p["team"] for p in players], object); pos = np.array([_nba_pos(p.get("pos")) for p in players], object)
    mins = np.array([float(p.get("mins") or 0) for p in players]); p99 = np.array([float(p.get("p99") or 0) for p in players])
    value = proj / sal * 1000
    z = lambda a: (a - a.mean()) / (a.std(ddof=1) or 1)
    ts = {t: proj[team == t].sum() for t in set(team)}
    share = np.array([ts[t] for t in team]) / proj.sum()
    tpr = np.zeros(len(players))
    for t in set(team):
        for q in set(pos):
            m = (team == t) & (pos == q)
            if m.any():
                tpr[m] = _rank_desc(proj[m])
    s = np.sort(proj)[::-1]
    gap = {v: (s[i] - s[i + 1] if i + 1 < len(s) else 0.0) for i, v in enumerate(s)}
    n = len(players)
    cols = dict(sal=sal, proj=proj, value=value, proj_rank=_rank_desc(proj), sal_rank=_rank_desc(sal), value_rank=_rank_desc(value),
                proj_rel=proj / proj.max(), z_proj=z(proj), z_value=z(value), pos_i=np.array([NBA_POS.index(p) for p in pos], float),
                team_share=share, fav=(share > .5).astype(float), team_pos_rank=tpr, logN=np.full(n, np.log(field)),
                log_mu=np.full(n, np.log(max_entries)), n_play=np.full(n, float((proj >= 10).sum())),
                proj_gap_next=np.array([gap[v] for v in proj]), mins=mins, p99r=np.where(p99 > 0, p99 / proj, 1.0))
    return np.column_stack([cols[f] for f in NBA_FEATS]), pos, team


def nba_player_own(players, field, max_entries):
    """(cpt, util) predicted ownership fractions; cpt sums to 1, util to 5."""
    X, _, _ = nba_player_features(players, field, max_entries)
    oc = _booster("sd_nba_own_cpt.txt").predict(X); of = _booster("sd_nba_own_flex.txt").predict(X)
    return oc / oc.sum(), of / of.sum() * 5


def nba_lineup_pf(players, L, means, sals, field, max_entries, temp=4.0, pen=0.25):
    """Probability that a field entry is each lineup in L (rows: CPT index, 5 UTIL indexes into players)."""
    L = np.asarray(L); means = np.asarray(means, float); sals = np.asarray(sals, float)
    _, pos_s, team = nba_player_features(players, field, max_entries)
    oc, of = nba_player_own(players, field, max_entries)
    oc = np.clip(oc, 1e-5, 1); of = np.clip(of, 1e-5, 1)
    proj = np.array([p["proj"] for p in players], float); sal = np.array([p["sal"] for p in players], float)
    p99 = np.array([float(p.get("p99") or 0) or p["proj"] for p in players], float)
    pos = np.array([NBA_POS.index(p) for p in pos_s])
    ts = {t: proj[team == t].sum() for t in set(team)}; fav = max(ts, key=ts.get); isfav = (team == fav).astype(int)
    prank = _rank_desc(proj)
    lg = (means - means.max()) / temp - (CAP - sals) / 1000 * pen
    live_lp = lg - lg.max() - np.log(np.exp(lg - lg.max()).sum())
    rk = lambda a: np.argsort(np.argsort(-a, kind="stable"), kind="stable")
    cpt = L[:, 0]
    # rank / gap of each lineup among the lineups with the same captain
    order = np.lexsort((-means, cpt)); rc = np.empty(len(L)); starts = np.r_[0, np.nonzero(np.diff(cpt[order]))[0] + 1]
    within = np.arange(len(L)) - np.repeat(starts, np.diff(np.r_[starts, len(L)])); rc[order] = within
    cmax = np.zeros(len(players)); np.maximum.at(cmax, cpt, means)
    left = (CAP - sals) / 1000.
    F = dict(
        f_ind=np.log(field) + np.log(oc[cpt]) + np.log(of[L[:, 1:]]).sum(1) - 5 * np.log(5) + np.log(120),
        live_lp=live_lp, gap=means.max() - means, lrank=np.log1p(rk(means)), left=left, n_fav=isfav[L].sum(1),
        cpt_pos=pos[cpt], cpt_prank=prank[cpt], cpt_own_l=np.log(oc[cpt]), min_flex_own_l=np.log(of[L[:, 1:]]).min(1),
        logN=np.full(len(L), np.log(field)), log_mu=np.full(len(L), np.log(max_entries)), sum_prank=prank[L].sum(1),
        lrank_cpt=np.log1p(rc), gap_cpt=cmax[cpt] - means, left0=(left <= 1e-4).astype(int), left_le1=(left <= 1).astype(int),
        n_top5=(prank[L] <= 5).sum(1), own_sum_l=np.log(oc[cpt] + of[L[:, 1:]].sum(1)), n_cheap=(sal[L[:, 1:]] <= 2000).sum(1),
        lrank_ceil=np.log1p(rk(1.5 * p99[cpt] + p99[L[:, 1:]].sum(1))))
    X = np.column_stack([np.asarray(F[f], float) for f in NBA_LF])
    r = _booster("sd_nba_dupes.txt").predict(X, raw_score=True) + F["f_ind"]
    p = np.exp(r - r.max())
    return p / p.sum()

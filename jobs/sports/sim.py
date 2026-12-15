"""Monte Carlo draws for a slate from per-player projection percentiles, with player-to-player correlation.

Each player's score distribution is his quantile curve (SaberSim's p25/50/75/85/95/99 plus the mean), extended
with a lower and an upper tail anchor and sampled by inverse transform. Correlation comes from a Gaussian copula:
the uniforms are built from correlated normals whose correlation matrix is set by sport-specific rules
(CORR below). The rule values are the empirical correlations of standardized residuals (actual - projection)
measured on the archive itself (jobs/sports/corr_est.py):

  MLB   hitters of one team +.12 (adjacent batting-order spots +.15), hitter vs the opposing pitcher -.05
  NHL   same even-strength line F-F +.25 / D-F +.06 / D-D +.08, same team skaters +.03..+.05, G vs opposing skaters -.2 (F) / -.14 (D)
  TEN / MMA   opponents -.85 / -.80 (one wins)        LOL  teammates +.58, players vs the opposing TEAM slot -.5
  F1    teammates +.15                                WNBA / CBB / CFB  ~0 (measured -.01..+.03; not modelled)
  NBA   ~0 by default. Optional (ctx > 0): role table NBA_CTX (below): pairs by team (same / opponent) x role (S = top-3 projection on his team,
        R = 4th-6th, B = the rest) x the game's closing |spread| (close <= 4, mid <= 8, big). Measured as copula
        correlations of SaberSim quantile-curve normal scores on the 2024-25 archive (backtests/nba/copula.py):
        same-team bench vs star -.11, bench vs rotation -.07, opponents' stars +.02 and opponents' benches +.05
        (minutes trade-offs: one side's starters sitting is the bench's gain). Replicated on 2025-26; the |spread|
        gradient and the game total (pace) showed no stable pair effect, so the table is flat across spreads.
        Real-field backtest (backtest.py ctx1_* modes): neutral on 2024-25 (119 slates) and slightly worse on the
        2025-26 + 2026-27 hold-out (212 slates, 20-max prize/cost -0.35 +- 0.21 vs the live build), so it is OFF.
  UFL / NFL   DST vs the opposing offense -.15; NFL QB with his own pass catchers +.3 (from the NFL engine)

NBA game shock (2026-12-12, research/nba/gameshock/): opposing stars boom together more than independent draws allow
(real field lineups beat the independent sim's q99.9 6x too often). Per game and draw, with probability NBA_SHOCK_P a
shootout/overtime shock lifts the latent normal of each team's top-3 projected players by NBA_SHOCK_D (next 3: x0.6,
bench: 0). Uniforms come from the mixture CDF, so every player's marginal (and mean) is unchanged; only joint tails move.
Replay of the live NBA builder on 239 5+ game slates, 5 seeds + re-draw control: biggest-GPP top-1% 1.64 -> 2.15%
(2024-25) and 1.19 -> 1.68% (2025-27 hold-out); <= 4-game slates and NBA Showdown rank by mean and are unaffected.
Env SIM_NBA_SHOCK=0 turns it off.

sim_matrix(slate, n) -> (idx array of simulated players, draws[n_players, n]) ; players with proj 0 are skipped.
"""
from __future__ import annotations

import os

import numpy as np

LOWER_P, UPPER_P = 0.02, 0.999


def _bucket(sport, p):
    pos = p["pos"]
    if sport == "MLB":
        return "P" if "P" in pos else "H"
    if sport == "NHL":
        return "G" if "G" in pos else ("D" if "D" in pos else "F")
    if sport in ("CFB", "UFL", "NFL"):
        for t in ("QB", "RB", "WR", "TE", "DST"):
            if t in pos:
                return t
        return "X"
    if sport == "LOL":
        return "TEAM" if "TEAM" in pos else "P"
    return "X"


# NBA: (same team?, sorted role pair) -> correlation at |spread| close / mid / big. Fitted on 2024-25 only.
# The per-bucket 2024-25 values differed (e.g. opposing stars -.02 / +.02 / +.06), but on the 2025-26 hold-out the
# spread gradient did not repeat (opposing stars +.06 / +.04 / +.05) while the role pattern did, so every bucket now
# carries the 2024-25 average. Keep the shape: re-split it if a later season shows a stable gradient.
NBA_CTX = {
    (True, "SS"): (0.04, 0.04, 0.04), (True, "RS"): (-0.02, -0.02, -0.02), (True, "BS"): (-0.11, -0.11, -0.11),
    (True, "RR"): (-0.03, -0.03, -0.03), (True, "BR"): (-0.07, -0.07, -0.07), (True, "BB"): (0.03, 0.03, 0.03),
    (False, "SS"): (0.02, 0.02, 0.02), (False, "RS"): (0.00, 0.00, 0.00), (False, "BS"): (-0.06, -0.06, -0.06),
    (False, "RR"): (0.00, 0.00, 0.00), (False, "BR"): (-0.02, -0.02, -0.02), (False, "BB"): (0.05, 0.05, 0.05),
}
SPREAD_CUTS = (4.0, 8.0)


def nba_roles(ps: list[dict]) -> list[str]:
    """S / R / B by projection rank inside each team (top 3 / 4-6 / rest)."""
    by = {}
    for k, p in enumerate(ps):
        by.setdefault(p["team"], []).append(k)
    role = ["B"] * len(ps)
    for ks in by.values():
        for r, k in enumerate(sorted(ks, key=lambda k: -ps[k]["proj"])):
            role[k] = "S" if r < 3 else ("R" if r < 6 else "B")
    return role


def _nba_ctx(ps: list[dict], R: np.ndarray, same_team: np.ndarray, opp_m: np.ndarray, table: dict, scale: float = 1.0) -> None:
    role = nba_roles(ps)
    sb = []
    for p in ps:
        sp = p.get("spread")
        sb.append(1 if sp is None else (0 if abs(sp) <= SPREAD_CUTS[0] else (1 if abs(sp) <= SPREAD_CUTS[1] else 2)))
    n = len(ps)
    for i in range(n):
        for j in range(i + 1, n):
            if same_team[i, j]:
                key = (True, "".join(sorted(role[i] + role[j])))
            elif opp_m[i, j]:
                key = (False, "".join(sorted(role[i] + role[j])))
            else:
                continue
            v = table.get(key)
            if v:
                R[i, j] = R[j, i] = scale * v[sb[i]]


def corr_matrix(sport: str, ps: list[dict], ctx: float = 0.0) -> np.ndarray:
    """ctx scales the NBA role table NBA_CTX (0 = off, the default: it did not improve real-field results)."""
    n = len(ps)
    R = np.eye(n, dtype=np.float64)
    if n < 2:
        return R
    team = np.array([p["team"] or f"_{p['base']}" for p in ps])
    opp = np.array([p["opp"] for p in ps])
    b = np.array([_bucket(sport, p) for p in ps])
    same_team = (team[:, None] == team[None, :]) & (team[:, None] != "")
    opp_m = (opp[:, None] == team[None, :]) & (opp[:, None] != "")
    opp_m = opp_m | opp_m.T
    if sport == "TEN" or sport == "MMA":
        # individual sports: "team" is the player, opp names the opponent
        name = np.array([p["name"] for p in ps])
        vs = np.array([p["opp"] for p in ps])
        m = (vs[:, None] == name[None, :]) & (vs[:, None] != "")
        R[m | m.T] = -0.85 if sport == "TEN" else -0.80
    elif sport == "MLB":
        H = b == "H"
        hh = same_team & H[:, None] & H[None, :]
        R[hh] = 0.12
        order = np.array([int(p["order"]) if p["order"].isdigit() else -9 for p in ps])
        adj = hh & (order[:, None] > 0) & (order[None, :] > 0) & (np.abs(order[:, None] - order[None, :]) % 9 <= 1) & (np.abs(order[:, None] - order[None, :]) % 9 > 0)
        adj |= hh & (order[:, None] > 0) & (order[None, :] > 0) & (np.abs(order[:, None] - order[None, :]) == 8)
        R[adj] = 0.15
        P = b == "P"
        R[opp_m & ((H[:, None] & P[None, :]) | (P[:, None] & H[None, :]))] = -0.05
    elif sport == "NHL":
        G = b == "G"; D = b == "D"; F = b == "F"
        sk = ~G
        R[same_team & sk[:, None] & sk[None, :]] = 0.03
        R[same_team & ((D[:, None] & F[None, :]) | (F[:, None] & D[None, :]))] = 0.05
        line = np.array([f"{p['team']}|{p['line']}" if p["line"] and p["line"] not in ("—", "-", "0") else f"_{i}" for i, p in enumerate(ps)])
        same_line = same_team & (line[:, None] == line[None, :]) & sk[:, None] & sk[None, :]
        R[same_line & F[:, None] & F[None, :]] = 0.25
        R[same_line & ((D[:, None] & F[None, :]) | (F[:, None] & D[None, :]))] = 0.06
        R[same_line & D[:, None] & D[None, :]] = 0.08
        R[same_team & ((G[:, None] & sk[None, :]) | (sk[:, None] & G[None, :]))] = 0.07
        R[opp_m & ((G[:, None] & F[None, :]) | (F[:, None] & G[None, :]))] = -0.20
        R[opp_m & ((G[:, None] & D[None, :]) | (D[:, None] & G[None, :]))] = -0.14
        R[opp_m & G[:, None] & G[None, :]] = -0.30
    elif sport == "NBA" and ctx:
        _nba_ctx(ps, R, same_team, opp_m, NBA_CTX, float(ctx))
    elif sport == "LOL":
        P = b == "P"; T = b == "TEAM"
        R[same_team & P[:, None] & P[None, :]] = 0.58
        R[opp_m & ((P[:, None] & T[None, :]) | (T[:, None] & P[None, :]))] = -0.50
    elif sport == "F1":
        R[same_team] = 0.15          # teammates, and a constructor with its own drivers
    elif sport in ("UFL", "NFL"):
        DST = b == "DST"
        off = ~DST
        R[opp_m & ((DST[:, None] & off[None, :]) | (off[:, None] & DST[None, :]))] = -0.15
        if sport == "NFL":
            QB = b == "QB"; PC = (b == "WR") | (b == "TE")
            R[same_team & ((QB[:, None] & PC[None, :]) | (PC[:, None] & QB[None, :]))] = 0.30
    np.fill_diagonal(R, 1.0)
    # CPT and base rows of the same player are the same score: perfectly correlated
    base = np.array([p["base"] for p in ps])
    dup = (base[:, None] == base[None, :])
    R[dup] = 1.0
    return R


NBA_SHOCK_P, NBA_SHOCK_D = 0.08, 1.5
NBA_SHOCK_ROLE = (1.0, 0.6, 0.0)      # top-3 projected on the team, 4th-6th, rest


def _shock_weights(ps: list[dict]) -> tuple[np.ndarray, list[np.ndarray]]:
    """Per-row shock weight (by the base player's projection rank on his team) and row groups per game."""
    base_proj = {}
    for p in ps:
        v = p["proj"] / 1.5 if p.get("cpt") else p["proj"]
        if not p.get("cpt") or p["base"] not in base_proj:
            base_proj[p["base"]] = v
    team_of = {p["base"]: p["team"] or "" for p in ps}
    by_team = {}
    for b, t in team_of.items():
        by_team.setdefault(t, []).append(b)
    role = {}
    for t, bs in by_team.items():
        for j, b in enumerate(sorted(bs, key=lambda b: -base_proj[b])):
            role[b] = NBA_SHOCK_ROLE[0 if j < 3 else 1 if j < 6 else 2] if t else 0.0
    w = np.array([role[p["base"]] for p in ps]) * NBA_SHOCK_D
    games = {}
    for k, p in enumerate(ps):
        g = p.get("game") or ("@".join(sorted([p["team"], p["opp"]])) if p.get("team") and p.get("opp") else "")
        if g:
            games.setdefault(g, []).append(k)
    return w, [np.array(ks) for ks in games.values()]


def _norm_cdf(z: np.ndarray) -> np.ndarray:
    from math import erf
    return 0.5 * (1.0 + np.vectorize(erf)(z / np.sqrt(2.0)))


def _chol(R: np.ndarray) -> np.ndarray:
    try:
        return np.linalg.cholesky(R)
    except np.linalg.LinAlgError:
        w, V = np.linalg.eigh(R)
        w = np.clip(w, 1e-6, None)
        A = (V * np.sqrt(w)) @ V.T
        d = np.sqrt(np.diag(A))
        A = A / d[:, None] / d[None, :]
        return np.linalg.cholesky(A + 1e-8 * np.eye(len(A)))


def quantile_curve(p: dict) -> tuple[np.ndarray, np.ndarray]:
    """(probabilities, values) of the player's score distribution, monotone, with tail anchors."""
    q = p["q"]
    ps = [0.25, 0.50, 0.75, 0.85, 0.95, 0.99]
    vs = [q[25], q[50], q[75], q[85], q[95], q[99]]
    if max(vs) <= 0:
        vs = [p["proj"] * f for f in (0.6, 0.95, 1.3, 1.5, 1.85, 2.3)]
    lo = q[25] - max(q[50] - q[25], 0.25 * p["proj"])
    lo = min(lo, q[25])
    hi = vs[-1] + 0.5 * max(vs[-1] - vs[-2], 0.1 * p["proj"])
    probs = np.array([LOWER_P] + ps + [UPPER_P])
    vals = np.maximum.accumulate(np.array([lo] + vs + [hi], dtype=np.float64))
    return probs, vals


def sim_matrix(slate: dict, n: int = 10000, seed: int | None = None, players: list[dict] | None = None, ctx: float = 0.0):
    """Correlated score draws for every projected player. Returns (players_simulated, draws[np, n], mean_shift)."""
    rng = np.random.default_rng(seed)
    ps = players if players is not None else [p for p in slate["players"] if p["proj"] > 0]
    if not ps:
        return ps, np.zeros((0, n), dtype=np.float32)
    R = corr_matrix(slate["sport"], ps, ctx=ctx)
    L = _chol(R)
    # one normal per BASE player so CPT rows reuse their driver's / player's draw exactly
    Z = L @ rng.standard_normal((len(ps), n))
    if slate["sport"] == "NBA" and NBA_SHOCK_P > 0 and os.environ.get("SIM_NBA_SHOCK", "1") != "0":
        w, groups = _shock_weights(ps)
        J = np.zeros((len(ps), n))
        for ks in groups:
            J[ks] = (rng.random(n) < NBA_SHOCK_P)[None, :]
        X = Z + J * w[:, None]
        U = (1 - NBA_SHOCK_P) * _norm_cdf(X) + NBA_SHOCK_P * _norm_cdf(X - w[:, None])
    else:
        U = _norm_cdf(Z)
    out = np.empty((len(ps), n), dtype=np.float32)
    for k, p in enumerate(ps):
        probs, vals = quantile_curve(p)
        x = np.interp(U[k], probs, vals, left=vals[0], right=vals[-1])
        shift = p["proj"] - x.mean()          # keep SaberSim's mean as the mean of the draws
        out[k] = np.maximum(x + shift, vals[0] + min(shift, 0.0))
    return ps, out

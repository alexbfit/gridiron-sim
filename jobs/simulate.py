"""
Monte Carlo game simulation for a slate (Phase 3).

For every game on the slate, each simulation draws:
  1. the score (margin ~ N(spread, 13.5), total ~ N(total, 10.5)) -> team points
  2. plays and pass rate (team pace, shifted by game script: trailing teams pass more)
  3. team touchdowns ~ Poisson(points / 7.3), split into pass / rush TDs
  4. each player's target / carry share (noisy around their recent usage; OUT players
     are removed and their share flows to teammates; D/Q players are active in 50% / 90% of sims)
  5. targets, receptions, carries, yards, TDs, INTs, fumbles per player
  6. DK and FD fantasy points, including yardage bonuses
DST scoring comes from the opponent's simulated points, sacks, INTs and turnovers.
Because every player's line comes from the same drawn game, outcomes are correlated:
a QB's big day is his receivers' big day, a blowout feeds the favourite's RB, etc.

Outputs:
  * slate_projections rows with method = 'sim' (the board prefers these over baseline)
  * a gzip JSON player x sim matrix (STORE_SIMS columns) in the public 'sims' storage, and a second file with every
    draw (<slate>_full.json.gz, sim_meta.url_full) that only the lineup builder reads
    bucket, which the lineup builder uses to score whole lineups
  * slates.sim_meta

Usage:
  python jobs/simulate.py --slate-key DK-2026-02-main [--sims 10000]
  python jobs/simulate.py --latest
  python jobs/simulate.py --slate-key DK-2026-02-main --dry-run     # no writes; prints checks
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import math
import os
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

from common import chunked, fetch_all, get_client, norm_name, slate_started

N_SIMS = 10000
DIAG = {}
FORCE_ACTIVE = {norm_name(x.strip()) if not x.strip().isdigit() else x.strip() for x in os.environ.get("SIM_FORCE_ACTIVE", "").split(",") if x.strip()}
PLAY_USED = {}       # site_player_id -> play chance the sim used (written to components.play; edges.py reads it)
COMPONENTS = None      # set to {} to collect per-player mean stat lines (backtest diagnostics)
STORE_SIMS = 2000
DECAY, PRIOR_SEASON_W, MAX_GAMES = 0.90, 0.5, 20
MARGIN_SD, TOTAL_SD, PLAYS_SD = 12.5, 13.0, 5.0   # Q203 (12/9): real 2022-26 game residuals give margin SD ~12.5, total SD ~13 and team-score corr ~+0.05; the old 13.5 / 10.5 forced -0.25
PTS_PER_TD = 8.8                   # calibrated on 2025 wk 5-18 backtest (QB pass-TD bias -> 0)
SCRIPT_PASS_SLOPE = 0.005          # pass-rate change per point of deficit
# Chance a tagged QB/RB/WR/TE plays (12/11, same fit as the Battle Royale builder, PR 5): 2023-25 regular seasons, nflverse
# injury reports x snap counts, fantasy regulars. Questionable 70% overall (585 player-weeks), Doubtful ~1% (80). 2026 hold-out
# (wk 1-14, regulars): Q full 92% (24), limited 71% (62), DNP 43% (23); Doubtful 0 of 18 played (0 of 66 incl. part-timers).
# The old numbers (Q 90%, D 50%; 100/85/55% by practice) played Doubtful players in half the sims.
ACTIVE_PROB = {"OUT": 0.0, "IR": 0.0, "O": 0.0, "D": 0.02, "Q": 0.70}
INJURY_MAP = {"Out": "OUT", "Doubtful": "D", "Questionable": "Q"}   # official report -> site-style status
FUMBLE_RATE = 0.010                # lost fumbles per touch
OTHER_TGT = (0.05, 0.15)           # share of targets left for players not on the slate (min, max)
OTHER_CAR = (0.03, 0.12)
YDS_BASE, YDS_PER_PT, YDS_SD = 140.0, 8.5, 45.0   # team yards ~ N(base + per_pt * points, sd)
OTHER_YPT = 0.65 * 9.0             # yards per target for the "other" receiving bucket
RB_TD_PRIOR, QB_TD_PRIOR = 0.03, 0.045
SHARE_CV_MIN = 0.20                # floor on per-sim usage-share noise (CV); 0.15->0.20 with TAIL_STRETCH: r .455->.468, p90 cov .88->.91 (2025 backtest)
TAIL_STRETCH = 0.15                # stretch draws above the mean by this fraction; fixes the thin upper tail (actuals beat p90 12% of the time)
SNAP_ALPHA = {"QB": 0.0, "RB": 0.0, "WR": 0.0, "TE": 1.0}    # damping exponent on the snap-share change, per position
                                   # (backtest 2025: helps TE, hurts RB/WR where snaps don't track touches)
SNAP_RECENT_W = (0.6, 0.4)         # weights on the last two games' snap share
YDS_COUPLING = 1.0                 # 1 = force team yards to the score-implied total, 0.5 = half-way
# depth-chart usage multipliers by (position, rank): the chart says who the starters are this week
# backups only — boosting starters or trimming TE2s tested worse; the chart is best at saying who is buried
DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}
DEPTH_STRENGTH = 1.0               # 0 = ignore depth charts; 1 = full multiplier (tuned by backtest: r .455->.460)
SEVERITY = {"OUT": 3, "IR": 3, "O": 3, "D": 2, "Q": 1}


def eff_status(site_status, report):
    """Most severe of the site's tag and the official NFL injury report. DK often still shows 'Q' for a
    player the team ruled Out on Friday (week 2: Kyler Murray Q/Out, Penix Q/Out, Darnold D/Out)."""
    a = (site_status or "").upper()
    b = INJURY_MAP.get(report or "", "")
    if a == "IR" and b == "Q":
        # DK's IR tag comes from the salary import early in the week; a Questionable on this week's official report
        # means he was designated to return / practiced. 2026 wk 4-13: 21 of 31 such players played (Harvey 17.6,
        # Bryant 15.6, Hollins 12.6, Cooper 25.3) and the IR tag zeroed every one of them.
        return "Q"
    return a if SEVERITY.get(a, 0) >= SEVERITY.get(b, 0) else b


QB_DEFAULT = {"pos": "QB", "n": 0, "n_team": 0, "tgt_share": 0.0, "tgt_share_sd": 0.01, "carry_share": 0.10,
              "carry_share_sd": 0.05, "att_share": 0.0, "att_share_recent": 0.0, "qb_carries": 3.0,
              "catch_rate": 0.6, "ypr": 8.0, "ypc": 4.5, "rec_td": 0.03, "rush_td": QB_TD_PRIOR}   # a QB with no NFL logs (rookie / long-time backup)
PRACTICE_PROB = {"Full Participation in Practice": 0.91, "Limited Participation in Practice": 0.68,
                 "Did Not Participate In Practice": 0.53}   # play probability for Questionable players by last practice of the week
_PRACTICE_PREFIX = (("full", 0.91), ("limited", 0.68), ("did not", 0.53))


FINAL_REPORT_HOURS = 42   # every final injury report (Fri for Sun, Sat for Mon, Wed for Thu) is out by kickoff - 42h


def cleared(site_status, inj, game, now=None):
    """DraftKings says Q, but this week's official report lists him (a practice line) with NO game status, and that report is
    final (kickoff within FINAL_REPORT_HOURS, or past). Such players play ~99% of the time (2024-26 regulars with a Full or
    Limited last practice: 1,433 player-weeks, 98-100% each season); DK's tag is left over from earlier in the week."""
    if (site_status or "").upper() != "Q" or not isinstance(inj, dict) or inj.get("status") or not inj.get("practice"):
        return False
    pr = str(inj["practice"]).strip().lower()
    if not (pr.startswith("full") or pr.startswith("limited")):
        return False
    if not game or not game.get("gameday"):
        return False
    et = ZoneInfo("America/New_York")
    h, m = ((game.get("gametime") or "13:00").split(":") + ["0"])[:2]
    ko = dt.datetime.combine(dt.date.fromisoformat(str(game["gameday"])[:10]), dt.time(int(h), int(m)), et)
    return (ko - (now or dt.datetime.now(et))).total_seconds() <= FINAL_REPORT_HOURS * 3600


def play_prob(status, practice=None):
    """Chance a player with this (resolved) injury tag plays: 0 for Out/IR, Doubtful 2%, Questionable by his last practice
    of the week (Full 91%, Limited 68%, Did Not Participate 53%, no practice line 70%), 1 for everyone else."""
    st = (status or "").upper()
    p = ACTIVE_PROB.get(st, 1.0)
    if st == "Q" and practice:
        pr = str(practice).strip().lower()
        p = next((v for k, v in _PRACTICE_PREFIX if pr.startswith(k)), p)
    return p
# weather (outdoor games only): wind cuts passing efficiency and pass rate; cold trims yards slightly
WIND_PASS_RATE = 0.004             # pass-rate drop per mph above WIND_FLOOR
WIND_YPT = 0.006                   # yards-per-target / passing-yards drop per mph above WIND_FLOOR
WIND_FLOOR = 8.0
COLD_YDS = 0.0                     # no cold effect: 665 outdoor games showed nothing the Vegas total does not price
WEATHER_STRENGTH = 1.0             # on (2026-09-23): forecasts from jobs/weather.py. 2024 windy games (>= 12 mph): QB MAE 4.59 -> 4.44,
                                   # bias +1.0 -> +0.5, WR/TE MAE slightly better, RB unchanged. The level stays with the Vegas total;
                                   # this only shifts passing efficiency / pass rate.

# position priors for regression
POS = {
    "catch_rate": {"RB": 0.76, "WR": 0.64, "TE": 0.70, "QB": 0.6},
    "ypr":        {"RB": 8.0,  "WR": 13.0, "TE": 11.5, "QB": 8.0},
    "ypc":        {"RB": 4.3,  "WR": 6.0,  "TE": 4.0,  "QB": 5.0},
    "rec_td":     {"RB": 0.035, "WR": 0.055, "TE": 0.08, "QB": 0.03},    # per target
    "rush_td":    {"RB": 0.03, "WR": 0.03,  "TE": 0.03,  "QB": 0.045},   # per carry
}
K = {"catch_rate": 20, "ypr": 15, "ypc": 40, "rec_td": 60, "rush_td": 80}
BOOM = {"QB": 25, "RB": 20, "WR": 20, "TE": 15, "DST": 12}
BUST = {"QB": 12, "RB": 7, "WR": 6, "TE": 4, "DST": 3}
PA_TIERS = [(0, 10), (6, 7), (13, 4), (20, 1), (27, 0), (34, -1), (10 ** 9, -4)]


# ------------------------------------------------------------------ data
def load_slate(client, slate_key, latest):
    q = client.table("slates").select("*")
    q = q.eq("slate_key", slate_key) if slate_key else q.order("imported_at", desc=True).limit(1)
    rows = q.execute().data
    if not rows:
        raise SystemExit(f"slate not found: {slate_key or '(latest)'}")
    slate = rows[0]
    sal = fetch_all(client.table("slate_salaries").select("*").eq("slate_id", slate["slate_id"]), order="site_player_id")
    return slate, sal


def load_context(client, season, week, player_ids):
    ctx = {"games": fetch_all(client.table("games").select("*").in_("season", [season, season - 1]), order="game_id")}
    ctx["dvp"] = fetch_all(client.table("defense_vs_position").select("*")
                           .in_("season", [season, season - 1]).eq("season_type", "REG"),
                           order=["defense", "season", "position"])
    ctx["team"] = fetch_all(client.table("team_game_stats").select("*")
                            .in_("season", [season, season - 1]).eq("season_type", "REG"),
                            order=["team", "season", "week"])
    cols = ("player_id,season,week,team,position,targets,receptions,receiving_yards,receiving_tds,"
            "carries,rushing_yards,rushing_tds,attempts,passing_yards,passing_tds,interceptions")
    logs = []
    for batch in chunked(sorted(set(player_ids)), 200):
        logs += fetch_all(client.table("player_game_stats").select(cols)
                          .in_("player_id", batch).in_("season", [season, season - 1]).eq("season_type", "REG"),
                          order=["player_id", "season", "week"])
    ctx["logs"] = logs
    ctx["snaps"], ctx["injuries"] = {}, {}
    try:
        for batch in chunked(sorted(set(player_ids)), 200):
            for r in fetch_all(client.table("player_snaps").select("player_id,season,week,offense_snaps,offense_pct")
                               .in_("player_id", batch).in_("season", [season, season - 1]).eq("season_type", "REG"),
                               order=["player_id", "season", "week"]):
                ctx["snaps"][(r["player_id"], r["season"], r["week"])] = (r["offense_snaps"], float(r["offense_pct"] or 0))
        for r in fetch_all(client.table("injury_reports").select("player_id,report_status,practice_status")
                           .eq("season", season).eq("week", week).eq("season_type", "REG"), order="player_id"):
            ctx["injuries"][r["player_id"]] = {"status": r["report_status"], "practice": r["practice_status"]}
        ctx["inj_out"] = set()   # (player_id, season, week) on the injury report (Out/Doubtful/Questionable): injury absences
        for r in fetch_all(client.table("injury_reports").select("player_id,season,week,report_status")
                           .in_("season", [season, season - 1]).eq("season_type", "REG")
                           .in_("report_status", ["Out", "Doubtful", "Questionable"]), order=["player_id", "season", "week"]):
            ctx["inj_out"].add((r["player_id"], r["season"], r["week"]))
    except Exception as e:
        print(f"  (snaps/injuries unavailable: {e})")
    ctx["weather"] = {}
    for g in ctx["games"]:
        if g.get("forecast_wind") is not None and g["season"] == season and g["week"] == week:
            ctx["weather"][g["game_id"]] = {"wind": float(g["forecast_wind"]), "temp": float(g["forecast_temp"] or 60),
                                            "gust": float(g.get("forecast_gust") or 0), "precip": float(g.get("forecast_precip") or 0),
                                            "roof": g.get("roof")}
    ctx["depth"] = {}
    try:
        for r in fetch_all(client.table("depth_charts").select("player_id,position,pos_rank")
                           .eq("season", season).eq("week", week), order="player_id"):
            ctx["depth"][r["player_id"]] = [r["position"], r["pos_rank"], None]
    except Exception as e:
        print(f"  (depth charts unavailable: {e})")
    return ctx


# ------------------------------------------------------------------ parameter estimation
def weights(n, seasons, season):
    return np.array([DECAY ** i * (PRIOR_SEASON_W if s < season else 1.0) for i, s in enumerate(seasons[:n])])


def wmean(vals, w):
    vals = np.asarray(vals, float)[:len(w)]
    return float((vals * w).sum() / w.sum()) if w.sum() else 0.0


def wsd(vals, w, m):
    vals = np.asarray(vals, float)[:len(w)]
    return float(math.sqrt(((vals - m) ** 2 * w).sum() / w.sum())) if w.sum() else 0.0


def ratio(num, den, w, prior, k):
    """Weighted ratio regressed toward prior with k pseudo-denominator units."""
    num, den = np.asarray(num, float)[:len(w)], np.asarray(den, float)[:len(w)]
    n, d = (num * w).sum(), (den * w).sum()
    return (n + k * prior) / (d + k) if (d + k) > 0 else prior


def team_params(team_rows, season):
    """Per team: pace, pass rate, sack/INT rates, TD split, targets per attempt."""
    by_team = defaultdict(list)
    for r in team_rows:
        by_team[r["team"]].append(r)
    out, games_by_key = {}, {}
    for t, rows in by_team.items():
        rows.sort(key=lambda r: (r["season"], r["week"]), reverse=True)
        rows = rows[:MAX_GAMES]
        for r in rows:
            games_by_key[(t, r["season"], r["week"])] = r
        w = weights(len(rows), [r["season"] for r in rows], season)
        g = lambda c: np.array([float(r[c] or 0) for r in rows])
        att, car, sck, tgt = g("attempts"), g("carries"), g("sacks"), g("targets")
        plays = att + car + sck
        ptd, rtd, ints = g("passing_tds"), g("rushing_tds"), g("interceptions")
        pm = wmean(plays, w)
        out[t] = {
            "plays": pm, "plays_sd": max(wsd(plays, w, pm), 4.0),
            "pass_rate": ratio(att + sck, plays, w, 0.58, 60),
            "sack_rate": ratio(sck, att + sck, w, 0.065, 200),
            "int_rate": ratio(ints, att, w, 0.022, 300),
            "pass_td_share": ratio(ptd, ptd + rtd, w, 0.58, 12),
            "tgt_per_att": ratio(tgt, att, w, 0.97, 100),
        }
    return out, games_by_key


def player_params(logs, games_by_key, season, current_team, snaps=None, depth=None, inj_out=None):
    team_latest = {}
    for (t, se, wk) in games_by_key:
        if (se, wk) > team_latest.get(t, (0, 0)):
            team_latest[t] = (se, wk)
    """Per player usage/efficiency. Usage shares come from games with the player's CURRENT
    team only (old-team usage is meaningless after a move); efficiency uses all games."""
    by_p = defaultdict(list)
    for r in logs:
        by_p[r["player_id"]].append(r)
    out = {}
    for pid, rows in by_p.items():
        rows.sort(key=lambda r: (r["season"], r["week"]), reverse=True)
        rows = rows[:MAX_GAMES]
        pos = rows[0]["position"] if rows[0]["position"] in POS["ypr"] else "WR"
        team = current_team.get(pid)
        usage_rows = [r for r in rows if r["team"] == team] or rows

        def shares(rs):
            w = weights(len(rs), [r["season"] for r in rs], season)
            g = lambda c: np.array([float(r[c] or 0) for r in rs])
            tt = np.array([float((games_by_key.get((r["team"], r["season"], r["week"]), {}).get("targets") or 30)) for r in rs])
            tc = np.array([float((games_by_key.get((r["team"], r["season"], r["week"]), {}).get("carries") or 26)) for r in rs])
            ta = np.array([float((games_by_key.get((r["team"], r["season"], r["week"]), {}).get("attempts") or 33)) for r in rs])
            ts, cs, as_ = g("targets") / tt, g("carries") / tc, g("attempts") / ta
            return w, ts, cs, as_, g("carries")

        w_u, ts, cs, as_, car_u = shares(usage_rows)
        tsm, csm = wmean(ts, w_u), wmean(cs, w_u)
        # snap-count adjustment: scale usage by how the player's recent snap share compares
        # with his snap share over the usage window (damped). A new starter moves up before
        # his box score catches up; a player losing snaps moves down.
        if snaps and SNAP_ALPHA.get(pos, 0) > 0:
            sp = np.array([snaps.get((pid, r["season"], r["week"]), (None, None))[1] or 0.0 for r in usage_rows])
            have = sp > 0
            if have.sum() >= 2:
                recent = sp[:2]
                rw = np.array(SNAP_RECENT_W[:len(recent)])
                snap_recent = float((recent * rw).sum() / rw.sum())
                snap_hist = wmean(sp[have], w_u[have])
                mult = float(np.clip((snap_recent + 0.05) / (snap_hist + 0.05), 0.5, 1.6)) ** SNAP_ALPHA[pos]
                tsm, csm = tsm * mult, csm * mult
        # bench haircut: shares from scattered fill-in weeks overstate a player's role once the
        # starters are all active. If he didn't appear in the team's most recent game, halve it,
        # unless he was on that game's injury report: an injury absence, not a demotion.
        # 2024-26 (nflverse): players who returned from a listed absence scored .95x their prior
        # 4-game average (snap share >= .6, n 146) and .92x part-time (n 137), not 0.5x.
        latest = team_latest.get(team)
        if latest and (usage_rows[0]["season"], usage_rows[0]["week"]) != latest \
                and not (inj_out and (pid, latest[0], latest[1]) in inj_out):
            tsm, csm = 0.5 * tsm, 0.5 * csm
        # depth chart: pull usage toward what this week's chart implies (starter vs backup)
        if depth and DEPTH_STRENGTH > 0 and pid in depth:
            dpos, rank = depth[pid][0], depth[pid][1]
            m = DEPTH_MULT.get(dpos, {}).get(rank, 0.3 if rank else 1.0)
            mult = 1 + DEPTH_STRENGTH * (m - 1)
            tsm, csm = tsm * mult, csm * mult
        sd_floor = 0.35 if len(usage_rows) < 3 else 0.25

        w = weights(len(rows), [r["season"] for r in rows], season)
        g = lambda c: np.array([float(r[c] or 0) for r in rows])
        tgt, rec, ryd, rtd = g("targets"), g("receptions"), g("receiving_yards"), g("receiving_tds")
        car, cyd, ctd = g("carries"), g("rushing_yards"), g("rushing_tds")
        out[pid] = {
            "pos": pos, "n": len(rows), "n_team": len(usage_rows),
            "tgt_share": tsm, "tgt_share_sd": max(wsd(ts, w_u, tsm), sd_floor * tsm, 0.01),
            "carry_share": csm, "carry_share_sd": max(wsd(cs, w_u, csm), sd_floor * csm, 0.01),
            "att_share": wmean(as_, w_u), "att_share_recent": float(as_[0]) if len(as_) else 0.0,
            "qb_carries": wmean(car_u, w_u) if pos == "QB" else 0.0,
            "catch_rate": ratio(rec, tgt, w, POS["catch_rate"][pos], K["catch_rate"]),
            "ypr": ratio(ryd, rec, w, POS["ypr"][pos], K["ypr"]),
            "ypc": ratio(cyd, car, w, POS["ypc"][pos], K["ypc"]),
            "rec_td": ratio(rtd, tgt, w, POS["rec_td"][pos], K["rec_td"]),
            "rush_td": ratio(ctd, car, w, (QB_TD_PRIOR if pos == "QB" else RB_TD_PRIOR if pos == "RB" else POS["rush_td"][pos]), K["rush_td"]),
        }
    return out


def dvp_factors(dvp, season):
    cur = {(d["defense"], d["position"]): d for d in dvp if d["season"] == season}
    prev = {(d["defense"], d["position"]): d for d in dvp if d["season"] == season - 1}
    blended, by_pos = {}, defaultdict(list)
    for key in set(cur) | set(prev):
        c, p = cur.get(key), prev.get(key)
        gc = float(c["games"]) if c else 0.0
        vc = float(c["dk_allowed_pg"]) if c else 0.0
        vp = float(p["dk_allowed_pg"]) if p else vc
        blended[key] = (gc * vc + 4.0 * vp) / (gc + 4.0)
        by_pos[key[1]].append(blended[key])
    avg = {pos: float(np.mean(v)) for pos, v in by_pos.items()}
    return {k: min(1.15, max(0.85, 1 + 0.5 * (v / avg[k[1]] - 1))) for k, v in blended.items()}


# ------------------------------------------------------------------ sim helpers
def allocate(counts, weights_):
    """counts: (N,) ints; weights_: (N, P) >= 0. Returns (N, P) ints — each count assigned
    to one column with probability proportional to its weight (vectorised multinomial)."""
    N, P = weights_.shape
    out = np.zeros((N, P), dtype=np.int32)
    tot = weights_.sum(axis=1, keepdims=True)
    ok = tot[:, 0] > 0
    if not ok.any():
        return out
    cum = np.cumsum(weights_[ok] / tot[ok], axis=1)
    kmax = int(counts.max()) if counts.size else 0
    idx_ok = np.where(ok)[0]
    for k in range(kmax):
        live = counts[ok] > k
        if not live.any():
            break
        u = np.random.random(live.sum())
        col = (cum[live] < u[:, None]).sum(axis=1)
        col = np.minimum(col, P - 1)
        out[idx_ok[live], col] += 1
    return out


def pa_tier(pts):
    out = np.full(pts.shape, -4.0)
    for upper, v in reversed(PA_TIERS):
        out[pts <= upper] = v
    return out


def lognoise(mu, sd, n):
    """Multiplicative share noise: mu * exp(N(0, cv)) with the mean preserved (no clipping bias)."""
    cv = np.clip(sd / np.maximum(mu, 1e-6), SHARE_CV_MIN, 0.6)
    z = np.random.normal(0, 1, (n, len(mu)))
    return mu * np.exp(cv * z - 0.5 * cv ** 2)


def clipnorm(mean, sd, lo=0.0):
    return np.maximum(lo, np.random.normal(mean, np.maximum(sd, 1e-6)))


# ------------------------------------------------------------------ the simulation
LAST_SEED = None     # the seed of the most recent simulate() call; main() records it in sim_meta so a run can be replayed


def simulate(slate, salaries, ctx, n_sims, seed=None):
    global LAST_SEED
    PLAY_USED.clear()
    LAST_SEED = int(seed) % 2 ** 31 if seed is not None else int(dt.datetime.now().timestamp()) % 2 ** 31
    np.random.seed(LAST_SEED)
    season, week, site = slate["season"], slate["week"], slate["site"]
    tp, gkey = team_params(ctx["team"], season)
    pp = player_params(ctx["logs"], gkey, season, {s["player_id"]: s["team"] for s in salaries if s["player_id"]},
                       snaps=ctx.get("snaps"), depth=ctx.get("depth"), inj_out=ctx.get("inj_out"))
    dvp = dvp_factors(ctx["dvp"], season)

    games = [g for g in ctx["games"] if g["season"] == season and g["week"] == week
             and g["game_id"] in set(slate.get("game_ids") or []) and g["total_line"] is not None]
    if not games:
        raise SystemExit("no games with lines for this slate")

    # slate players grouped by team
    by_team = defaultdict(list)
    for s in salaries:
        by_team[s["team"]].append(s)

    N = n_sims
    scores_dk, scores_fd = {}, {}      # site_player_id -> (N,) arrays
    team_pts_sim, team_sacks, team_ints, team_fum = {}, {}, {}, {}   # what the DEFENSE will need

    for g in games:
        home, away = g["home_team"], g["away_team"]
        spread, total = float(g["spread_line"]), float(g["total_line"])
        margin = np.random.normal(spread, MARGIN_SD, N)
        tot = np.maximum(np.random.normal(total, TOTAL_SD, N), 17)
        pts = {home: np.maximum((tot + margin) / 2, 0), away: np.maximum((tot - margin) / 2, 0)}

        wx = ctx.get("weather", {}).get(g["game_id"]) or {}
        outdoor = (g.get("roof") or wx.get("roof") or "outdoors") in ("outdoors", "open")
        wind = float(wx.get("wind") if wx.get("wind") is not None else (g.get("wind") or 0)) if outdoor else 0.0
        temp = float(wx.get("temp") if wx.get("temp") is not None else (g.get("temp") if g.get("temp") is not None else 60)) if outdoor else 65.0
        wind_x = max(0.0, wind - WIND_FLOOR) * WEATHER_STRENGTH
        cold_x = max(0.0, 40.0 - temp) * WEATHER_STRENGTH
        pass_eff = max(0.6, 1 - WIND_YPT * wind_x)
        yds_eff = max(0.7, 1 - COLD_YDS * cold_x)

        for team, opp in ((home, away), (away, home)):
            T = tp.get(team) or {"plays": 63, "plays_sd": 5, "pass_rate": 0.58, "sack_rate": 0.065,
                                 "int_rate": 0.022, "pass_td_share": 0.58, "tgt_per_att": 0.97}
            own, other = pts[team], pts[opp]
            plays = np.maximum(np.random.normal(T["plays"], T["plays_sd"], N) + 0.15 * (tot - total), 40)
            pass_rate = np.clip(T["pass_rate"] - WIND_PASS_RATE * wind_x + SCRIPT_PASS_SLOPE * (other - own) + np.random.normal(0, 0.03, N), 0.35, 0.78)
            dropbacks = np.round(plays * pass_rate).astype(int)
            sacks = np.random.binomial(dropbacks, T["sack_rate"])
            att = dropbacks - sacks
            rushes = np.maximum(np.round(plays).astype(int) - dropbacks, 5)
            tds = np.random.poisson(np.maximum(own, 0) / PTS_PER_TD)
            pass_tds = np.random.binomial(tds, np.clip(T["pass_td_share"], 0.3, 0.8))
            rush_tds = tds - pass_tds
            ints = np.random.binomial(att, T["int_rate"])
            targets_total = np.round(att * T["tgt_per_att"]).astype(int)

            roster = [s for s in by_team.get(team, []) if s["position"] != "DST"]
            modeled = [s for s in roster if s["player_id"] in pp]
            # starting QB: highest recent attempt share among non-OUT QBs, else highest salary
            def _rep(s):
                inj = ctx.get("injuries", {}).get(s["player_id"])
                return inj["status"] if isinstance(inj, dict) else inj
            qbs = [s for s in roster if s["position"] == "QB"
                   and ACTIVE_PROB.get(eff_status(s["status"], _rep(s)), 1.0) > 0]
            # QBs with no logs still get a stat line (a backup who starts, a rookie): give them QB priors
            for s in qbs:
                if s["player_id"] and s["player_id"] not in pp:
                    pp[s["player_id"]] = dict(QB_DEFAULT)
                    if s not in modeled:
                        modeled.append(s)

            def _pick(cands):
                # depth chart names the starter when the box score is ambiguous (new starter, bye-week trade);
                # when the depth-1 QB is out, the best-ranked QB still active is the starter
                if cands and ctx.get("depth"):
                    ranks = [ctx["depth"].get(c["player_id"], [None, None])[1] for c in cands]
                    known = [r for r in ranks if r is not None]
                    if known:
                        cands = [c for c, r in zip(cands, ranks) if r == min(known)]
                if not cands:
                    return None
                q = max(cands, key=lambda s: (pp.get(s["player_id"], {}).get("att_share_recent", 0), s["salary"]))
                if pp.get(q["player_id"], {}).get("att_share_recent", 0) < 0.3 and len(cands) > 1:
                    q = max(cands, key=lambda s: s["salary"])
                return q
            qb = _pick(qbs)
            qb2 = _pick([s for s in qbs if s is not qb]) if qb is not None else None

            # active masks (injury designations)
            act = {}
            for s in modeled:
                inj = ctx.get("injuries", {}).get(s["player_id"])
                rep = inj["status"] if isinstance(inj, dict) else inj
                st = eff_status(s["status"], rep)
                if st == "Q" and cleared(s["status"], inj, g):
                    st = ""                                  # DK's Q is stale: the final report gave him no game status
                p_act = play_prob(st, inj.get("practice") if isinstance(inj, dict) else None)
                if str(s.get("site_player_id")) in FORCE_ACTIVE or norm_name(str(s.get("player_name") or s.get("name") or "")) in FORCE_ACTIVE:
                    p_act = 1.0                              # confirmed active at the inactives list (SIM_FORCE_ACTIVE)
                if p_act < 1 or (s["status"] or "").upper() in ("Q", "D"):
                    PLAY_USED[s["site_player_id"]] = p_act
                act[s["site_player_id"]] = (np.random.random(N) < p_act) if p_act < 1 else np.ones(N, bool)

            # ---- receiving shares
            recv = [s for s in modeled if s["position"] in ("RB", "WR", "TE")]
            P = len(recv)
            if P:
                mu = np.array([pp[s["player_id"]]["tgt_share"] for s in recv])
                sd = np.array([pp[s["player_id"]]["tgt_share_sd"] for s in recv])
                mu_t = mu
                sh = lognoise(mu, sd, N) * np.stack([act[s["site_player_id"]] for s in recv], 1)
                other_sh = float(np.clip(1 - mu.sum(), *OTHER_TGT))
                sh = sh / (sh.sum(1, keepdims=True) + other_sh)
                tgts = allocate(targets_total, np.concatenate([sh, np.full((N, 1), other_sh)], 1))[:, :P]
                cr = np.array([pp[s["player_id"]]["catch_rate"] for s in recv])
                recs = np.random.binomial(tgts, np.clip(cr, 0.3, 0.95))
                ypr = np.array([pp[s["player_id"]]["ypr"] * dvp.get((opp, s["position"]), 1.0) for s in recv]) * pass_eff
                ryds = np.where(recs > 0, clipnorm(recs * ypr, np.sqrt(np.maximum(recs, 1)) * ypr * 1.1), 0)
                tdw = sh * np.array([pp[s["player_id"]]["rec_td"] for s in recv]) / 0.05
                rtds = allocate(pass_tds, np.concatenate([tdw, np.full((N, 1), other_sh)], 1))[:, :P]
            else:
                tgts = recs = ryds = rtds = np.zeros((N, 0), int)

            # ---- rushing shares: RB/WR/TE plus the starting QB, all from the same pool of rushes
            rush = [s for s in modeled if s["position"] in ("RB", "WR", "TE")]
            qb_mod = qb if (qb is not None and qb["player_id"] in pp) else None
            rushers = rush + ([qb_mod] if qb_mod else [])
            R = len(rush)
            if rushers:
                mu = np.array([pp[s["player_id"]]["carry_share"] for s in rushers])
                sd = np.array([pp[s["player_id"]]["carry_share_sd"] for s in rushers])
                csh = lognoise(mu, sd, N) * np.stack([act[s["site_player_id"]] for s in rushers], 1)
                other_c = float(np.clip(1 - mu.sum(), *OTHER_CAR))
                csh = csh / (csh.sum(1, keepdims=True) + other_c)
                cars_all = allocate(rushes, np.concatenate([csh, np.full((N, 1), other_c)], 1))
                cars, qb_car = cars_all[:, :R], (cars_all[:, R] if qb_mod else np.zeros(N, int))
                other_car = cars_all[:, -1]
                ypc_all = np.array([pp[s["player_id"]]["ypc"] * dvp.get((opp, s["position"]), 1.0) for s in rushers])
                cyds_all = np.where(cars_all[:, :-1] > 0, clipnorm(cars_all[:, :-1] * ypc_all, np.sqrt(np.maximum(cars_all[:, :-1], 1)) * ypc_all * 1.5, lo=-5), 0)
                cyds, qb_cyd = cyds_all[:, :R], (cyds_all[:, R] if qb_mod else np.zeros(N))
                rw = csh * np.array([pp[s["player_id"]]["rush_td"] for s in rushers]) / 0.03
                ctds_all = allocate(rush_tds, np.concatenate([rw, np.full((N, 1), other_c)], 1))
                ctds, qb_ctds = ctds_all[:, :R], (ctds_all[:, R] if qb_mod else np.zeros(N, int))
            else:
                cars = cyds = ctds = np.zeros((N, 0), int)
                qb_car, qb_cyd, qb_ctds, other_car = np.zeros(N, int), np.zeros(N), np.zeros(N, int), rushes

            # ---- tie yardage to the simulated score: NFL teams gain ~140 + 8.5 yds per point
            other_tg = np.maximum(targets_total - (tgts.sum(1) if P else 0), 0)
            other_yds = clipnorm(other_tg * OTHER_YPT, np.sqrt(np.maximum(other_tg, 1)) * 9.0)
            raw_total = (ryds.sum(1) if P else 0) + other_yds + (cyds.sum(1) if R else 0) + qb_cyd + other_car * 4.2
            target_yds = clipnorm((YDS_BASE + YDS_PER_PT * own) * yds_eff * (1 - 0.3 * (1 - pass_eff)), YDS_SD, lo=120)
            f = (np.clip(target_yds / np.maximum(raw_total, 80), 0.6, 1.5) ** YDS_COUPLING)[:, None]
            if P:
                ryds = ryds * f
            if R:
                cyds = cyds * f
            other_yds, qb_cyd = other_yds * f[:, 0], qb_cyd * f[:, 0]

            # ---- assemble per-player stat lines -> points
            def score(pyd, ptd, pint, cyd, ctd, rec, ryd, rtd, fum):
                dk = (pyd * 0.04 + ptd * 4 - pint + 3 * (pyd >= 300) + cyd * 0.1 + ctd * 6 + 3 * (cyd >= 100)
                      + rec + ryd * 0.1 + rtd * 6 + 3 * (ryd >= 100) - fum)
                fd = (pyd * 0.04 + ptd * 4 - pint + cyd * 0.1 + ctd * 6 + rec * 0.5 + ryd * 0.1 + rtd * 6 - 2 * fum)
                return dk, fd

            for i, s in enumerate(recv):
                j = rush.index(s)
                touches = recs[:, i] + cars[:, j]
                fum = np.random.binomial(touches, FUMBLE_RATE)
                dk, fd = score(0, 0, 0, cyds[:, j], ctds[:, j], recs[:, i], ryds[:, i], rtds[:, i], fum)
                scores_dk[s["site_player_id"]], scores_fd[s["site_player_id"]] = dk, fd
                if COMPONENTS is not None:
                    COMPONENTS[s["site_player_id"]] = {"targets": tgts[:, i].mean(), "receptions": recs[:, i].mean(),
                        "receiving_yards": ryds[:, i].mean(), "receiving_tds": rtds[:, i].mean(),
                        "carries": cars[:, j].mean(), "rushing_yards": cyds[:, j].mean(), "rushing_tds": ctds[:, j].mean()}

            # QB line: passing yards = all receiving yards incl. the "other" bucket
            pass_yds = (ryds.sum(1) if P else 0) + other_yds
            qb2_mod = qb2 if (qb2 is not None and qb2["player_id"] in pp and qb_mod is not None) else None
            for s in roster:
                if s["position"] != "QB":
                    continue
                is_qb1 = qb_mod is not None and s["site_player_id"] == qb_mod["site_player_id"]
                is_qb2 = qb2_mod is not None and s["site_player_id"] == qb2_mod["site_player_id"]
                if is_qb1 or is_qb2:
                    a = act[s["site_player_id"]] if is_qb1 else (~act[qb_mod["site_player_id"]] & act[s["site_player_id"]])
                    fum = np.random.binomial(sacks + qb_car, FUMBLE_RATE * 1.5)
                    dk, fd = score(pass_yds * a, pass_tds * a, ints * a, qb_cyd * a, qb_ctds * a, 0, 0, 0, fum * a)
                    scores_dk[s["site_player_id"]], scores_fd[s["site_player_id"]] = dk, fd
                    if COMPONENTS is not None:
                        COMPONENTS[s["site_player_id"]] = {"attempts": (att * a).mean(), "passing_yards": (pass_yds * a).mean(),
                            "passing_tds": (pass_tds * a).mean(), "interceptions": (ints * a).mean(),
                            "carries": (qb_car * a).mean(), "rushing_yards": (qb_cyd * a).mean(), "rushing_tds": (qb_ctds * a).mean()}
                elif s["player_id"] in pp:
                    scores_dk[s["site_player_id"]] = scores_fd[s["site_player_id"]] = np.zeros(N)

            DIAG[team] = {"tgt_mu_sum": float(mu_t.sum()) if P else 0, "other_sh": other_sh if P else 1, "targets_total": float(targets_total.mean()),
                          "modeled_tgts": float(tgts.sum(1).mean()) if P else 0, "pts": own.mean(), "plays": plays.mean(), "att": att.mean(), "rushes": rushes.mean(),
                          "pass_rate": pass_rate.mean(), "tds": tds.mean(), "pass_tds": pass_tds.mean(),
                          "pass_yds": pass_yds.mean(), "qb": qb["player_name"] if qb else None, "qb_car": qb_car.mean(),
                          "recv": [(s["player_name"], round(float(pp[s["player_id"]]["tgt_share"]), 3), round(float(tgts[:, i].mean()), 1),
                                    round(float(recs[:, i].mean()), 1), round(float(ryds[:, i].mean()), 1), round(float(rtds[:, i].mean()), 2)) for i, s in enumerate(recv)],
                          "rush": [(s["player_name"], round(float(pp[s["player_id"]]["carry_share"]), 3), round(float(cars[:, j].mean()), 1),
                                    round(float(cyds[:, j].mean()), 1), round(float(ctds[:, j].mean()), 2)) for j, s in enumerate(rush)]}
            team_pts_sim[team], team_sacks[team], team_ints[team] = own, sacks, ints
            team_fum[team] = np.random.binomial(np.round(plays).astype(int), 0.006)

        # ---- DST for both teams
        for team, opp in ((home, away), (away, home)):
            dst = next((s for s in by_team.get(team, []) if s["position"] == "DST"), None)
            if dst is None:
                continue
            pa = pts[opp]
            td = np.random.random(N) < 0.07
            safety = np.random.random(N) < 0.025
            blk = np.random.random(N) < 0.03
            base = team_sacks[opp] * 1 + team_ints[opp] * 2 + team_fum[opp] * 2 + td * 6 + safety * 2 + blk * 2
            dk = base + pa_tier(np.round(pa))
            scores_dk[dst["site_player_id"]] = dk
            scores_fd[dst["site_player_id"]] = dk        # FD DST scoring is the same tiers/values

    if TAIL_STRETCH > 0:                 # widen the upper tail only (backtest: actuals beat p90 ~12% of the time)
        for sc in (scores_dk, scores_fd):
            for pid, x in sc.items():
                m = x.mean()
                sc[pid] = np.where(x > m, m + (x - m) * (1.0 + TAIL_STRETCH), x)
    return (scores_dk if site == "DK" else scores_fd), scores_dk, scores_fd


# ------------------------------------------------------------------ output
def summarize(slate, salaries, scores):
    sal = {s["site_player_id"]: s for s in salaries}
    rows, now = [], dt.datetime.now(dt.timezone.utc).isoformat()
    for pid, x in scores.items():
        s = sal[pid]
        pos = s["position"]
        q = np.percentile(x, [10, 15, 50, 85, 90, 95])
        rows.append({
            "slate_id": slate["slate_id"], "site_player_id": pid, "player_id": s["player_id"],
            "player_name": s["player_name"], "position": pos, "team": s["team"], "opponent": s["opponent"],
            "salary": s["salary"], "method": "sim",
            "mean": round(float(x.mean()), 2), "stdev": round(float(x.std()), 2),
            "median": round(float(q[2]), 2), "p15": round(float(q[1]), 2), "p85": round(float(q[3]), 2),
            "p95": round(float(q[5]), 2), "floor": round(float(q[0]), 2), "ceiling": round(float(q[4]), 2),
            "boom_prob": round(float((x >= BOOM[pos]).mean()), 3), "bust_prob": round(float((x <= BUST[pos]).mean()), 3),
            "games_used": None, "components": {"n_sims": int(x.size), "status": s["status"],
                                               **({"play": PLAY_USED[pid]} if PLAY_USED.get(pid, 1.0) < 1 else {}),
                                               **({"stats": {k: round(float(v), 2) for k, v in COMPONENTS[pid].items()}}
                                                  if COMPONENTS and pid in COMPONENTS else {})},
            "updated_at": now,
        })
    return rows


def matrix_blob(slate, scores, n_store, extra=None):
    ids = sorted(scores)
    mat = np.stack([scores[i][:n_store] for i in ids]).round(1)
    payload = {"slate_key": slate["slate_key"], "n": int(mat.shape[1]), "players": ids, "scores": mat.tolist(),
               "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), **(extra or {})}
    return gzip.compress(json.dumps(payload, separators=(",", ":")).encode())


KEEP_RUN_HOURS = 36      # runs this close to the first kickoff are kept, so the build of that weekend can be replayed


def run_path(slate_key, run_at):
    """Storage path of one kept run: runs/<slate>/<UTC minute>.json.gz. A later run never overwrites an earlier one."""
    t = dt.datetime.fromisoformat(str(run_at).replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return f"runs/{slate_key}/{t.astimezone(dt.timezone.utc):%Y%m%dT%H%MZ}.json.gz"


def keep_run(games, now, hours=KEEP_RUN_HOURS):
    """True when the slate's first unplayed game kicks off within `hours` (and has not kicked off yet).
    games: rows with gameday, gametime (ET) and home_score; now: an aware datetime."""
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    ks = []
    for g in games or []:
        if g.get("home_score") is None and g.get("gameday"):
            h, m = ((g.get("gametime") or "13:00").split(":") + ["0"])[:2]
            ks.append(dt.datetime.combine(dt.date.fromisoformat(g["gameday"]), dt.time(int(h), int(m)), et))
    if not ks:
        return False
    left = (min(ks) - now).total_seconds() / 3600
    return 0 < left <= hours


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate-key")
    ap.add_argument("--latest", action="store_true")
    ap.add_argument("--force", action="store_true", help="re-run even if the slate's games have started")
    ap.add_argument("--sims", type=int, default=N_SIMS)
    ap.add_argument("--seed", type=int, help="replay a run: the seed recorded in sim_meta (default: taken from the clock)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    client = get_client(need_write=not args.dry_run)
    slate, salaries = load_slate(client, args.slate_key, args.latest)
    if not args.dry_run and not args.force and slate_started(client, slate):
        print(f"{slate['slate_key']} has started — projections frozen for results tracking (use --force to override)")
        return
    print(f"simulating {slate['slate_key']}: {len(salaries)} players, {args.sims} sims")
    pids = [s["player_id"] for s in salaries if s["player_id"] and not s["player_id"].startswith("DST_")]
    ctx = load_context(client, slate["season"], slate["week"], pids)
    global COMPONENTS
    COMPONENTS = {}                    # per-player mean stat lines -> slate_projections.components.stats (player card / Stats columns)
    scores, dk, fd = simulate(slate, salaries, ctx, args.sims, seed=args.seed)
    rows = summarize(slate, salaries, scores)
    blob = matrix_blob(slate, scores, STORE_SIMS)
    print(f"  seed {LAST_SEED}")

    for r in sorted(rows, key=lambda r: -r["mean"])[:15]:
        print(f"  {r['position']:3} {r['team']:4} {r['player_name']:<24} ${r['salary']:<5} "
              f"{r['mean']:5.1f} ± {r['stdev']:4.1f}  p85 {r['p85']:5.1f}  boom {r['boom_prob']:.2f}")
    print(f"  {len(rows)} players simulated, matrix {len(blob) / 1e6:.2f} MB gz")

    if args.dry_run:
        json.dump(DIAG, open(f"diag_{slate['slate_key']}.json", "w"), indent=1, default=str)
        json.dump(rows, open(f"sim_{slate['slate_key']}.json", "w"), indent=1)
        open(f"sim_{slate['slate_key']}.json.gz", "wb").write(blob)
        if args.sims > STORE_SIMS:
            full = matrix_blob(slate, scores, args.sims)
            open(f"sim_{slate['slate_key']}_full.json.gz", "wb").write(full)
            print(f"  full matrix ({args.sims} draws) {len(full) / 1e6:.2f} MB gz")
        print("dry run — wrote local files")
        return

    for batch in chunked(rows):
        client.table("slate_projections").upsert(batch, on_conflict="slate_id,site_player_id,method").execute()
    path = f"{slate['slate_key']}.json.gz"
    client.storage.from_("sims").upload(path, blob, {"content-type": "application/gzip", "upsert": "true",
                                                      "cache-control": "300"})
    url = client.storage.from_("sims").get_public_url(path)
    # Every draw, as a second file for the lineup builder (build_lineups.py --matrix full). The browser file above is
    # unchanged. Soft: if this upload fails the run still succeeds and the builder keeps the STORE_SIMS-draw file.
    full_meta = {}
    if args.sims > STORE_SIMS:
        try:
            full = matrix_blob(slate, scores, args.sims)
            path_full = f"{slate['slate_key']}_full.json.gz"
            client.storage.from_("sims").upload(path_full, full, {"content-type": "application/gzip", "upsert": "true",
                                                                   "cache-control": "300"})
            full_meta = {"url_full": client.storage.from_("sims").get_public_url(path_full), "stored_full": int(args.sims)}
            print(f"  full matrix ({args.sims} draws) {len(full) / 1e6:.2f} MB gz")
        except Exception as e:                     # never print the exception text: it can carry request details
            print(f"  full matrix not stored ({type(e).__name__})")
    # Close to kickoff, also keep this run under its own name: the stored file above is overwritten by the next refresh,
    # and without the draws a build made from it cannot be replayed. Soft, like the full file.
    run_meta = {}
    try:
        gids = slate.get("game_ids") or []
        games = fetch_all(client.table("games").select("game_id,gameday,gametime,home_score").in_("game_id", gids), order="game_id") if gids else []
        if keep_run(games, dt.datetime.now(dt.timezone.utc)):
            means = {r["site_player_id"]: r["mean"] for r in rows}
            kept = matrix_blob(slate, scores, STORE_SIMS, extra={"seed": LAST_SEED, "n_sims": int(args.sims), "run_at": rows[0]["updated_at"], "means": means})
            path_run = run_path(slate["slate_key"], rows[0]["updated_at"])
            client.storage.from_("sims").upload(path_run, kept, {"content-type": "application/gzip", "upsert": "true"})
            run_meta = {"url_run": client.storage.from_("sims").get_public_url(path_run)}
            print(f"  run kept as {path_run}")
    except Exception as e:
        print(f"  run not kept ({type(e).__name__})")
    client.table("slates").update({"sim_meta": {"n_sims": args.sims, "stored": STORE_SIMS, "url": url, "seed": LAST_SEED,
                                                "players": len(rows), "run_at": rows[0]["updated_at"], **full_meta, **run_meta}}) \
        .eq("slate_id", slate["slate_id"]).execute()
    print(f"done — {len(rows)} sim projections written, matrix at {url}")


if __name__ == "__main__":
    main()

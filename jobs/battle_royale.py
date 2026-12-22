"""
Battle Royale: weekly snake-draft tournaments.

The format: a small room drafts one roster each, snake order, no salary cap, no swaps. Every roster in the
contest is then ranked against every other roster, not just the room.
  * DraftKings NFL (rules effective 2026-11-30, https://www.draftkings.com/help/rules/nfl/battle-royale):
    7 picks, 30 seconds each: QB, RB, WR, WR, TE, FLEX (RB/WR/TE) and one Bench (any position). The best legal
    six score and the seventh player's points are dropped. DraftKings scoring. Room size and payouts are on
    each tournament's details page, not in the rules: --teams sets the room size (default 6).
  * Underdog: 6-person rooms, QB RB WR WR TE FLEX, no bench, half-PPR.
Two things follow from the format:
  * a player can sit on only one roster per room, so nobody is on more than 1 / teams of the field
  * the question is never "what is the best lineup" but "who is the best pick now"

This job turns the slate's stored sim matrix (the same one the Sunday builder uses, with the same projection
setup applied) into three things:

  1. OPTIMAL-ROSTER TABLE. In every sim, the best roster the format allows. Per player: how often he is on it,
     how often when his own QB is on it, how often when the opposing QB is on it, how often he finishes top 5
     at his position.
  2. FIELD SIMULATOR. Thousands of rooms drafted from ADP with noise (each drafter has his own board and leans
     toward stacking). Every roster is scored in every sim, which gives the contest's top-1% and top-0.1% lines
     per sim. From that: each player's top-1% rate when rostered, the same by draft seat and by roster
     structure (QB alone / +1 / +2, bring-back or not), and the odds for any roster you name (--roster).
  3. BOARD TESTS (--hero). One seat drafts from a different board (or stacks harder / not at all) while the
     other seats draft like the field; its top-finish rate is compared with the field's 1% / 0.1%.

ADP: --adp-source dk uses DraftKings' default draft rank (the "Salary" column of its Snake pool for the same
games, fetched from the public lobby, or --snake FILE): the list every drafter sees and auto-draft follows.
--adp-file takes any CSV with a player-name column and an ADP column. With neither, ADP is a stand-in built
from DraftKings salaries (salary-implied points over a replacement player; --adp-source proj uses our own
projection). Treat draft rates and the board tests as rough until real draft data exists.

Injuries: no lineup changes are allowed, so a questionable player is a bet on his status. Each injury-tagged player
plays with a chance fitted on 2023-25 injury reports (questionable: 91% / 68% / 53% after a full / limited / no
practice, 70% without a practice line; doubtful 2%) and scores zero in the sims he sits; when he plays he keeps
ROLE_IF_PLAYS of his output. His tag is the most severe of ours and DraftKings' (the Snake pool, fetched at build
time, so a rebuild after inactives settles it). Override with --play "Q=0.6" or, from the news, --play-player
"Name=0.9". The bench (best six of seven score) is the hedge, and the sims price it.

Scoring: the stored sims are DraftKings points. --scoring dk uses them as they are. --scoring half converts
each player's draws with one factor from his simulated mean stat line (half a point per catch, no yardage
bonuses); it is an approximation, good for ranking, not exact per sim.

Read-only: nothing is written to the database.

Usage:
  python jobs/battle_royale.py --latest --adp-source dk --hero       # DraftKings rules, DraftKings' default rank
  python jobs/battle_royale.py --latest --format underdog            # Underdog rules
  python jobs/battle_royale.py --slate-key DK-2026-12-main --adp-file adp.csv --teams 12
  python jobs/battle_royale.py --latest --roster "Josh Allen, Khalil Shakir, ..."      # odds for one roster
  python jobs/battle_royale.py --latest --teams 12 --slots QB,RB,RB,WR,WR,TE,FLEX --scoring dk
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

import build_lineups as bl
import ext_projections
import simulate as sim
from common import norm_name

# Room size, roster and scoring per site. DraftKings does not publish its room size in the rules: 6 is an
# assumption (its ordinary Snake contests come in 3, 6 and 12).
FORMATS = {
    "underdog": {"teams": 6, "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX"], "scoring": "half"},
    "dk": {"teams": 6, "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX", "BENCH"], "scoring": "dk"},
}
# Known tournaments: fee, size and prize table as shown on the contest's details page ("first-last:prize").
CONTESTS = {
    "opening-drive": {"name": "Battle Royale $200K Opening Drive (NFL, week 13 2026)", "fee": 20.0, "entries": 11800, "max_entries": 150,
                      "payouts": "1:50000,2:20000,3:10000,4:7000,5:4000,6-7:2000,8-9:1000,10-11:750,12-13:500,14-15:400,16-18:300,"
                                 "19-21:200,22-26:150,27-36:100,37-56:75,57-96:60,97-171:50,172-371:45,372-766:40,767-1566:35,1567-2766:30"},
}
PODIUM = 3               # success is a first, second or third place finish
FLEX_SLOTS = {"FLEX": ("RB", "WR", "TE"), "SFLEX": ("QB", "RB", "WR", "TE"), "UTIL": None}   # None = any position
BENCH = "BENCH"          # a drafted player whose points do not count: the best legal starting lineup scores
FLEX_SHARE = {"QB": 0.0, "RB": 0.4, "WR": 0.5, "TE": 0.1}      # who usually fills a FLEX (for the ADP stand-in)
HALF_DEFAULT = {"QB": 0.97, "RB": 0.88, "WR": 0.80, "TE": 0.78}  # half-PPR / DK points when a player has no stat line
PASS_CATCHERS = ("WR", "TE")
TE_FLEX_PENALTY = 10.0   # picks a second tight end drops on a field drafter's board once his TE slot is full
MIN_COND = 40            # sims needed before a conditional rate is shown


class Format:
    def __init__(self, teams, slots, scoring):
        self.teams, self.slots, self.scoring = int(teams), [s.strip().upper() for s in slots], scoring
        flex = sorted({s for s in self.slots if s in FLEX_SLOTS})
        if len(flex) > 1:
            raise SystemExit("one kind of flex slot per format (FLEX, SFLEX or UTIL)")
        self.n_flex = sum(1 for s in self.slots if s in FLEX_SLOTS)       # flex slots that SCORE
        self.n_bench = sum(1 for s in self.slots if s == BENCH)
        self.req = {}
        for s in self.slots:
            if s not in FLEX_SLOTS and s != BENCH:
                self.req[s] = self.req.get(s, 0) + 1
        any_pos = tuple(sorted(self.req))
        self.flex_pos = (FLEX_SLOTS[flex[0]] or any_pos) if flex else ()
        if self.n_bench > 1:
            raise SystemExit("one bench slot at most")
        self.draft_flex = self.n_flex + self.n_bench                      # picks not tied to one position
        self.positions = sorted(set(self.req) | set(self.flex_pos))      # the bench takes any of these
        self.rounds = len(self.slots)
        if self.teams < 2 or self.rounds < 1:
            raise SystemExit("need at least 2 teams and 1 roster slot")

    def describe(self):
        return f"{self.teams}-team rooms, {self.rounds} rounds, {' '.join(self.slots)}, {self.scoring} scoring"


# ------------------------------------------------------------------ projections and pool
def apply_setup(slate, rows, ext, matrix, setup="auto", out_dir="/tmp", log=lambda *a: None, corr="off"):
    """Apply the Sunday projection setup to the board and the sim draws. Same steps, same order and same
    numbers as build_lineups.build(): props blend -> no-market discount -> outside file -> missing-from-file
    discount. The flags come from ext_projections.choose(), so this follows the Sunday build automatically."""
    flags, info = ext_projections.choose(ext_projections.Rest(), slate["slate_key"], setup, out_dir, final_week=False)
    args = bl.parse_args(["--contest", "gpp"] + flags.split())
    # Injury-tagged players: one deliberate difference from the Sunday build. Their stored draws already hold
    # simulate.py's sit-outs, but sportsbook props are "if he plays" numbers (books void a prop when the player
    # sits), so blending the two would pull a questionable player up toward his healthy line. Their draws become
    # "if he plays" draws first (if_plays), and make_pool puts the sit-outs back at Battle Royale's own rates.
    # A missing market is not held against them either: books often hold a questionable player's props until his
    # status is known, and his sit-out chance already carries that risk.
    tagged = if_plays(rows, matrix)
    n_p = bl.apply_props(rows, matrix, args.props)
    if n_p:
        have = {r["site_player_id"] for r in rows
                if r.get("props") is not None and (r.get("props_src") is None or "odds" in (r.get("props_src") or []))}
        if len(have) >= 100:
            bl.apply_missing(rows, matrix, have, args.props_missing, overrides=tagged)
    if args.ext_file:
        ext = dict(ext)
        ext.update(bl.read_ext_file(args.ext_file, rows))
    n_e = bl.apply_ext(rows, matrix, ext, args.ext_sim)
    if n_e and args.ext_missing:
        bl.apply_missing(rows, matrix, set(ext), args.ext_missing, overrides=tagged)
    info["tagged"] = len(tagged)
    if corr != "off":
        n_c = bl.apply_corr(rows, matrix, None if corr == "on" else json.load(open(corr)))
        info["corr_games"] = n_c
    log(f"projection setup: {info['setup']} ({n_p} props-blended, {n_e} pulled toward the outside file"
        f"{', correlations calibrated in ' + str(info['corr_games']) + ' games' if corr != 'off' else ''})")
    return info


def half_factor(row, raw_mean):
    """Half-PPR points as a share of the player's simulated DraftKings points, from his mean stat line."""
    st = ((row.get("components") or {}).get("stats")) or {}
    if not st or not raw_mean or raw_mean < 1.0 or row.get("method") != "sim":
        return HALF_DEFAULT.get(row["position"], 1.0)
    g = lambda k: float(st.get(k) or 0.0)
    half = (0.04 * g("passing_yards") + 4 * g("passing_tds") - g("interceptions") + 0.1 * g("rushing_yards")
            + 6 * g("rushing_tds") + 0.5 * g("receptions") + 0.1 * g("receiving_yards") + 6 * g("receiving_tds"))
    return float(min(1.0, max(0.4, half / raw_mean)))


def make_pool(rows, matrix, fmt, raw_means=None, exclude=(), dk_status=None, play_players=None, play=None):
    """Players the format can roster, with their sim draws. Returns a dict of parallel arrays. Injury-tagged
    players get their sit-out chance applied (apply_injuries); pass DraftKings' current tags as `dk_status`
    ({(name, pos): tag}, see snake_status) or apply them later with apply_injuries(pool, dk_status)."""
    ex = {norm_name(n) for n in exclude}
    keep = [r for r in rows if r["position"] in fmt.positions and r["site_player_id"] in matrix
            and (r["mean"] or 0) > 0 and status_of(r) not in bl.OUT_STATUSES and norm_name(r["player_name"]) not in ex]
    if not keep:
        raise SystemExit("no players with sims for this format")
    fac = np.ones(len(keep), dtype=np.float32)
    if fmt.scoring == "half":
        raw = raw_means or {}
        fac = np.array([half_factor(r, raw.get(r["site_player_id"], r["mean"])) for r in keep], dtype=np.float32)
    X = np.stack([np.asarray(matrix[r["site_player_id"]], dtype=np.float32) for r in keep]) * fac[:, None]
    teams = sorted({r["team"] for r in keep} | {r.get("opponent") for r in keep if r.get("opponent")})
    tcode = {t: i for i, t in enumerate(teams)}
    pool = {
        "id": [r["site_player_id"] for r in keep], "name": [r["player_name"] for r in keep],
        "pos": np.array([r["position"] for r in keep]), "team": np.array([r["team"] for r in keep]),
        "opp": np.array([r.get("opponent") or "" for r in keep]),
        "team_code": np.array([tcode[r["team"]] for r in keep]), "n_teams": len(teams),
        "proj": np.array([r["mean"] for r in keep], dtype=np.float64) * fac,
        "p90": np.percentile(X, 90, axis=1), "X": X, "status": [status_of(r) for r in keep],
        "salary": np.array([float(r.get("salary") or 0.0) for r in keep]),
        # injuries: the tag in our data, Friday practice, the sims simulate.py sat him in, and his if-he-plays draws
        "status_base": [status_of(r) for r in keep], "report": [report_of(r) for r in keep],
        "practice": [r.get("practice_status") or "" for r in keep],
        "sat_up": [r.get("_sat_up") for r in keep], "X_if": X.copy(),
        "proj_if": np.array([r["mean"] for r in keep], dtype=np.float64) * fac,
    }
    apply_injuries(pool, dk_status, play_players, play)
    return pool


# ------------------------------------------------------------------ injuries: questionable players
# Chance a QB/RB/WR/TE plays, by his injury tag and his last practice of the week. Fitted on the 2023-25 regular
# seasons (nflverse injury reports x snap counts, fantasy regulars only: 50%+ of snaps over their last three games):
#   Questionable 70% (585 player-weeks): full practice 91% (100), limited 68% (364), did not practice 53% (103)
#   Doubtful 1% (80)
# simulate.py uses the same numbers since 12/11 (it played them more often before: Q 90%, D 50%; 100/85/55% by practice).
# A questionable player who does play averages 90% of his usual snaps (median 96%): ROLE_IF_PLAYS.
PLAY = {"Q": 0.70, "D": 0.02}
PLAY_PRACTICE = {"full": 0.91, "limited": 0.68, "did not": 0.53}
ROLE_IF_PLAYS = 0.93
SEVERITY = {"OUT": 3, "O": 3, "IR": 3, "PUP": 3, "SUSP": 3, "NA": 3, "NFI": 3, "DND": 3, "D": 2, "Q": 1}
TAGGED = ("Q", "D")


def tag(s):
    s = (s or "").strip().upper()
    return {"OUT": "OUT", "O": "O", "QUESTIONABLE": "Q", "DOUBTFUL": "D", "GTD": "Q"}.get(s, s)


def worst(*tags):
    """The most severe of several injury tags ("" = none)."""
    tags = [tag(t) for t in tags if t]
    return max(tags, key=lambda t: SEVERITY.get(t, 0), default="") if tags else ""


def resolve(site, report):
    """The most severe of DraftKings' tag and the official report, except that a DraftKings IR yields to this week's
    official Questionable, as in simulate.eff_status and build_lineups.eff_status (PR 18): DraftKings' IR tag comes
    from its early-week import, and a Q on the report means he was designated to return. 2026 wk 4-13: 21 of 31 such
    players played (167 DK points) and the IR tag zeroed every one of them."""
    if tag(site) == "IR" and tag(report) == "Q":
        return "Q"
    return worst(site, report)


def report_of(r):
    """A board row's official-report tag ("Q", "D", "OUT" or "")."""
    return sim.INJURY_MAP.get(r.get("injury_report") or "", "")


def status_of(r):
    """A board row's tag: the most severe of DraftKings' tag and the official report, like simulate.py (DraftKings
    often still shows Q for a player the team ruled out on Friday), with a stale DraftKings IR yielding to an
    official Q (resolve)."""
    return resolve(r.get("status"), report_of(r))


def play_chance(status, practice="", override=None):
    """Chance he plays, from his tag and his last practice of the week (Full / Limited / Did Not Participate).
    `override` ({tag: chance}, from --play) replaces the numbers for a tag, practice included."""
    st = tag(status)
    if override and st in override:
        return float(override[st])
    if SEVERITY.get(st, 0) >= 3:
        return 0.0
    if st == "Q":
        pr = (practice or "").strip().lower()
        return next((v for k, v in PLAY_PRACTICE.items() if pr.startswith(k)), PLAY["Q"])
    return float(PLAY.get(st, 1.0))


def _upstream_play(r):
    """The play chance simulate.py used for this row (its sit-outs are baked into the stored draws)."""
    c = r.get("components") or {}
    if c.get("play") is not None:                    # written by simulate.py since 12/11 (includes its "cleared" rule)
        return float(c["play"])
    return sim.play_prob(status_of(r), r.get("practice_status"))


def if_plays(rows, matrix, seed=0):
    """Replace the sit-outs simulate.py drew for each injury-tagged player with his own played draws, so his draws
    and board mean read "if he plays". Marks the sims he sat in (row["_sat_up"]): his teammates' draws there carry
    his missing targets, so apply_injuries sits him in those sims first. Runs once per row. Returns the ids changed."""
    rng = np.random.default_rng(seed)
    done = set()
    for r in rows:
        pid = r["site_player_id"]
        if "_sat_up" in r or matrix is None or pid not in matrix:
            continue
        r["_sat_up"] = None
        p_up = _upstream_play(r)
        if status_of(r) not in TAGGED or not (r.get("mean") or 0) > 0:
            continue
        done.add(pid)
        if p_up >= 1.0:
            continue
        x = np.asarray(matrix[pid], dtype=np.float32).copy()
        zeros = np.flatnonzero(x == 0)
        k = min(len(zeros), int(round((1 - p_up) * len(x))))       # a zero can also be a quiet game: count only the sit-outs
        if k == 0 or k >= len(x):
            continue
        sat = rng.choice(zeros, k, replace=False)
        played = np.setdiff1d(np.arange(len(x)), sat)
        old = float(x.mean())
        x[sat] = x[rng.choice(played, k)]
        f = float(x.mean()) / old if old > 0 else 1.0
        for key in ("mean", "median", "p15", "p85", "p95", "floor", "ceiling"):
            if r.get(key) is not None:
                r[key] = r[key] * f
        matrix[pid] = x
        mask = np.zeros(len(x), dtype=bool)
        mask[sat] = True
        r["_sat_up"] = mask
    return done


def snake_status(path):
    """{(normalized name, position): tag} from a DraftKings Snake pool CSV: DraftKings' tags at the time it was
    fetched, usually fresher than our data (inactives, Saturday downgrades)."""
    out = {}
    if not path:
        return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            out[(norm_name(r.get("Name") or ""), (r.get("Position") or "").strip().upper())] = tag(r.get("Status"))
    return out


def parse_play(spec):
    """'Q=0.6,D=0' -> {"Q": 0.6, "D": 0.0}: play chances that replace the fitted ones for those tags."""
    out = {}
    for part in (spec or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            out[tag(k)] = float(v)
    return out


def parse_play_players(spec):
    """'Mike Evans=0.9; Brock Bowers=0' -> {normalized name: play chance} (news you trust over the tag)."""
    out = {}
    for part in (spec or "").replace(";", ",").split(","):
        if "=" in part:
            k, v = part.rsplit("=", 1)
            out[norm_name(k)] = float(v)
    return out


def apply_injuries(pool, dk_status=None, play_players=None, play=None, seed=0):
    """Sit-outs for injury-tagged players, re-drawn from their if-he-plays draws (idempotent: call again when
    DraftKings' tags arrive). Each player's tag is the most severe of ours and DraftKings'; his play chance comes
    from the tag and his practice (play_chance) unless `play_players` names him. When he plays he keeps
    ROLE_IF_PLAYS of his usual output. The sims he sits in are the ones simulate.py sat him in first (his
    teammates' draws there already absorb his share), then others at random. Writes pool["play"] too."""
    play_players = pool.get("play_players") if play_players is None else play_players
    play = pool.get("play_override") if play is None else play
    pool["play_players"], pool["play_override"] = play_players or {}, play or {}
    dk_status, play_players = dk_status or {}, play_players or {}
    P, S = pool["X_if"].shape
    X = pool["X_if"].copy()
    proj = pool["proj_if"].copy()
    playv = np.ones(P)
    status = list(pool["status_base"])
    for i in range(P):
        key = (norm_name(pool["name"][i]), str(pool["pos"][i]))
        rep = pool["report"][i] if "report" in pool else ""
        st = worst(pool["status_base"][i], resolve(dk_status.get(key, ""), rep))     # DraftKings' IR yields to an official Q
        status[i] = st
        named = norm_name(pool["name"][i]) in play_players
        if named:
            p = float(play_players[norm_name(pool["name"][i])])
        elif st in TAGGED or SEVERITY.get(st, 0) >= 3:
            p = play_chance(st, pool["practice"][i], play)
        else:
            continue
        role = ROLE_IF_PLAYS if (st in TAGGED and not named) else 1.0
        q = 1.0 - min(max(p, 0.0), 1.0)
        u = np.random.default_rng([seed, i]).random(S)
        up = pool["sat_up"][i]
        s_up = float(up.mean()) if up is not None and len(up) == S else 0.0
        if s_up <= 0:
            sit = u < q
        elif q >= s_up:
            sit = up | (~up & (u < (q - s_up) / (1 - s_up)))
        else:
            sit = up & (u < q / s_up)
        X[i] = np.where(sit, 0.0, X[i] * role)
        proj[i] = proj[i] * role * (1.0 - q)
        playv[i] = 1.0 - q
    pool["X"], pool["proj"], pool["play"], pool["status"] = X.astype(np.float32), proj, playv, status
    pool["proj_play"] = np.where(playv > 0, proj / np.maximum(playv, 1e-9), pool["proj_if"])      # his projection when he plays
    pool["p90"] = np.percentile(pool["X"], 90, axis=1)
    return pool


def injury_rows(pool):
    """The injury-tagged players still in the pool, best if-he-plays projection first."""
    out = [{"player": pool["name"][i], "pos": str(pool["pos"][i]), "team": str(pool["team"][i]), "status": pool["status"][i],
            "practice": pool["practice"][i], "play": float(pool["play"][i]), "proj_if_plays": float(pool["proj_play"][i]),
            "proj": float(pool["proj"][i])}
           for i in range(len(pool["name"])) if pool["play"][i] < 1.0 or pool["status"][i] in TAGGED]
    return sorted(out, key=lambda r: -r["proj_if_plays"])


# ------------------------------------------------------------------ 1. optimal rosters
def optimal_rosters(pool, fmt):
    """(P, S) bool: is player p on the best roster the format allows in sim s. Also the best total per sim.
    Greedy is exact here: fill each position's required slots with its top scorers, then the flex slots with
    the best of what is left across the flex positions."""
    X = pool["X"]
    P, S = X.shape
    opt = np.zeros((P, S), dtype=bool)
    cols = np.arange(S)
    c_idx, c_val = [], []
    for pos in fmt.positions:
        idx = np.flatnonzero(pool["pos"] == pos)
        req = fmt.req.get(pos, 0)
        k = min(len(idx), req + (fmt.n_flex if pos in fmt.flex_pos else 0))
        if k == 0:
            continue
        sub = X[idx]
        order = np.argsort(-sub, axis=0, kind="stable")[:k]
        top_idx, top_val = idx[order], np.take_along_axis(sub, order, 0)
        r = min(req, k)
        if r:
            opt[top_idx[:r].ravel(), np.tile(cols, r)] = True
        if k > r:
            c_idx.append(top_idx[r:]); c_val.append(top_val[r:])
    if fmt.n_flex and c_idx:
        ci, cv = np.concatenate(c_idx), np.concatenate(c_val)
        n = min(fmt.n_flex, len(ci))
        order = np.argsort(-cv, axis=0, kind="stable")[:n]
        chosen = np.take_along_axis(ci, order, 0)
        opt[chosen.ravel(), np.tile(cols, n)] = True
    return opt, (X * opt).sum(0)


def _cond(a, mask):
    n = int(mask.sum())
    return float((a & mask).sum() / n) if n >= MIN_COND else None


def optimal_table(pool, opt):
    """Per player: optimal rate, optimal | own QB optimal, optimal | opposing QB optimal, top-5 at position."""
    X, P = pool["X"], len(pool["name"])
    qb_opt = {}
    for t in set(pool["team"]):
        m = (pool["pos"] == "QB") & (pool["team"] == t)
        if m.any():
            qb_opt[t] = opt[m].any(0)
    top5 = np.zeros(P)
    for pos in set(pool["pos"]):
        idx = np.flatnonzero(pool["pos"] == pos)
        rank = np.argsort(np.argsort(-X[idx], axis=0, kind="stable"), axis=0)
        top5[idx] = (rank < 5).mean(1)
    out = []
    for i in range(P):
        is_qb = pool["pos"][i] == "QB"
        own, opp = qb_opt.get(pool["team"][i]), qb_opt.get(pool["opp"][i])
        out.append({"opt": float(opt[i].mean()),
                    "opt_own_qb": None if is_qb or own is None else _cond(opt[i], own),
                    "opt_opp_qb": None if is_qb or opp is None else _cond(opt[i], opp),
                    "top5": float(top5[i])})
    return out


# ------------------------------------------------------------------ ADP
def vorp_board(pool, fmt, key="proj"):
    """Draft order from points over a replacement player (1 = first pick). The stand-in for ADP."""
    v = np.asarray(pool[key], dtype=np.float64)
    val = np.zeros(len(v))
    for pos in set(pool["pos"]):
        idx = np.flatnonzero(pool["pos"] == pos)
        if fmt.flex_pos:                 # extra picks (flex and bench) go to the flex positions; a second QB is rare
            share = FLEX_SHARE.get(pos, 1.0 / len(fmt.flex_pos)) if pos in fmt.flex_pos else 0.0
        else:
            share = 1.0 / max(1, len(fmt.positions))
        n = int(round(fmt.teams * (fmt.req.get(pos, 0) + share * fmt.draft_flex)))
        srt = np.sort(v[idx])[::-1]
        val[idx] = v[idx] - srt[min(n, len(srt) - 1)]
    board = np.empty(len(v))
    board[np.argsort(-val, kind="stable")] = np.arange(1, len(v) + 1)
    return board


def salary_points(pool):
    """Points implied by each player's DraftKings salary: a straight-line fit of our projection on salary within
    each position. It is the market's ranking, free of our own player-by-player opinions, and the better
    stand-in for how a public draft room ranks players."""
    out = np.array(pool["proj"], dtype=np.float64)
    for pos in set(pool["pos"]):
        idx = np.flatnonzero((pool["pos"] == pos) & (pool["salary"] > 0))
        fit = idx[pool["proj"][idx] >= 3.0]
        if len(fit) < 6 or np.ptp(pool["salary"][fit]) == 0:
            continue
        b = np.polyfit(pool["salary"][fit], pool["proj"][fit], 1)
        out[idx] = np.maximum(0.0, np.polyval(b, pool["salary"][idx]))
    return out


def salary_order(pool):
    """DraftKings' default draft rank is its Classic salary order (checked on week 13 of 2026: rank correlation
    1.000 over the top 80). The stand-in for past weeks, where no Snake pool was saved."""
    board = np.empty(len(pool["name"]))
    board[np.lexsort((-np.asarray(pool["proj"]), -np.asarray(pool["salary"])))] = np.arange(1, len(board) + 1)
    return board


def read_adp_file(path, pool, fallback):
    """ADP per pool player from a CSV (player-name column, or firstName + lastName, and an ADP column).
    Players not in the file go after everyone who is, in `fallback` order. Returns (adp, matched)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        data = list(csv.DictReader(f))
    if not data:
        raise SystemExit(f"--adp-file: {path} is empty")
    hdr = {h.lower().strip(): h for h in data[0].keys()}
    ncol = next((hdr[a] for a in ("name", "player", "player name", "player_name", "full name") if a in hdr), None)
    first, last = hdr.get("firstname") or hdr.get("first name"), hdr.get("lastname") or hdr.get("last name")
    acol = next((hdr[a] for a in ("adp", "avg pick", "average pick", "average draft position", "avg") if a in hdr), None)
    if acol is None or (ncol is None and not (first and last)):
        raise SystemExit(f"--adp-file: need a player-name column and an ADP column, got {list(data[0].keys())}")
    idx = {}
    for i, n in enumerate(pool["name"]):
        idx.setdefault(norm_name(n), []).append(i)
    adp = np.full(len(pool["name"]), np.nan)
    for d in data:
        name = d[ncol] if ncol else f"{d[first]} {d[last]}"
        try:
            v = float(str(d[acol]).strip())
        except (TypeError, ValueError):
            continue                                  # "-" = undrafted
        for i in idx.get(norm_name(name or ""), [])[:1]:
            adp[i] = v
    matched = int(np.isfinite(adp).sum())
    if matched == 0:
        raise SystemExit("--adp-file: no player matched the slate")
    rest = np.flatnonzero(~np.isfinite(adp))
    start = np.nanmax(adp)
    adp[rest[np.argsort(fallback[rest], kind="stable")]] = start + np.arange(1, len(rest) + 1)
    return adp, matched


def fetch_snake_csv(sport, names, out_path, log=lambda *a: None):
    """Download the DraftKings Snake pool that best matches `names` (the slate's players). Returns the path or
    None. Its "Salary" column is DraftKings' default draft rank (1 = first)."""
    from fetch_dk_salaries import CSV, fetch, lobby
    data = lobby(sport)
    tid = next((t.get("GameTypeId") for t in data.get("GameTypes", []) if (t.get("Name") or "").strip().lower() == "snake"), None)
    want = {norm_name(n) for n in names}
    best = None
    for g in data.get("DraftGroups", []):
        if tid is None or g.get("GameTypeId") != tid:
            continue
        text = fetch(CSV.format(ct=tid, dg=g["DraftGroupId"])).decode("utf-8-sig")
        got = {norm_name(r.get("Name") or "") for r in csv.DictReader(text.splitlines())}
        key = (len(want & got) / max(1, len(want)), -len(got))               # most of our players, fewest strangers
        if best is None or key > best[0]:
            best = (key, g["DraftGroupId"], text)
    if best is None or best[0][0] < 0.5:
        return None
    Path(out_path).write_text(best[2], encoding="utf-8")
    log(f"DraftKings Snake pool: group {best[1]}, {100 * best[0][0]:.0f}% of the slate's players")
    return out_path


CONTEST_API = "https://api.draftkings.com/contests/v1/contests/{cid}?format=json"


def fetch_contest_csv(contest_id, out_path, log=lambda *a: None):
    """The player pool of a contest's own draft group (Battle Royale is game type 381, not the Snake pool). Returns
    the path, or None when the pool carries no ranks (after lock DraftKings blanks them)."""
    import json as _json
    from fetch_dk_salaries import CSV, fetch
    det = _json.loads(fetch(CONTEST_API.format(cid=int(contest_id)))).get("contestDetail") or {}
    dg, gt = det.get("draftGroupId"), det.get("gameTypeId")
    if not dg or not gt:
        return None
    text = fetch(CSV.format(ct=gt, dg=dg)).decode("utf-8-sig")
    ranked = sum(1 for r in csv.DictReader(text.splitlines()) if (r.get("Salary") or "").strip())
    log(f"contest {contest_id} ({det.get('name')}): draft group {dg}, game type {gt}, {ranked} ranked players")
    if ranked < 20:
        return None
    Path(out_path).write_text(text, encoding="utf-8")
    return out_path


def read_dk_rank(path, pool, fallback):
    """ADP (1 = first, re-ranked among the pool) from a DraftKings Snake pool CSV. Players it lacks go last, in
    `fallback` order. Returns (adp, matched)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rank = {}
        for r in csv.DictReader(f):
            try:
                rank.setdefault(norm_name(r.get("Name") or ""), float(r.get("Salary") or ""))
            except ValueError:
                continue
    raw = np.array([rank.get(norm_name(n), np.nan) for n in pool["name"]])
    matched = int(np.isfinite(raw).sum())
    if not matched:
        raise SystemExit("the DraftKings Snake pool matched no player on the slate")
    key = np.where(np.isfinite(raw), raw, np.nanmax(raw) + 1 + np.asarray(fallback, dtype=np.float64))
    adp = np.empty(len(raw))
    adp[np.argsort(key, kind="stable")] = np.arange(1, len(raw) + 1)
    return adp, matched


def bench_value(pool, fmt, rosters, sample=3000, seed=0):
    """What the bench rule is worth to a field roster: points gained over always sitting the lowest-projected
    player who may sit, and how often someone else ends up on the bench."""
    flat = rosters.reshape(-1, rosters.shape[-1])
    if len(flat) > sample:
        flat = flat[np.random.default_rng(seed).choice(len(flat), sample, replace=False)]
    best = roster_scores(flat, pool, fmt)
    fixed = np.where(can_sit(flat, pool, fmt), pool["proj"][flat], np.inf).argmin(1)
    plain = roster_totals(flat, pool["X"]) - pool["X"][flat[np.arange(len(flat)), fixed]]
    gain = best - plain
    two_qb = float(np.mean((pool["pos"][flat] == "QB").sum(1) >= 2))
    return {"gain": float(gain.mean()), "swapped": float((gain > 1e-6).mean()), "avg": float(best.mean()), "two_qb": two_qb}


# ------------------------------------------------------------------ 2. the field
def draft_rooms(pool, adp, fmt, n_rooms, rng, noise=1.0, stack_pull=3.0, hero=None, te_flex=TE_FLEX_PENALTY):
    """Draft n_rooms rooms. Returns rosters (n_rooms, teams, rounds) of pool indices, in pick order.

    Every drafter has his own board: ADP plus noise that grows down the board (sd = noise * (1 + 0.12 * ADP):
    about 2 picks at ADP 10, 5 at ADP 30). On the clock he takes the best player on his board who fits an open
    slot. stack_pull moves a pass catcher up that many picks once the drafter holds his QB, and a QB up once
    he holds one of his pass catchers. te_flex pushes a second tight end (one who would have to sit in the
    flex) that many picks down a field drafter's board: people rarely flex a tight end. Where the format has a
    bench, a second quarterback gets the same push.
    hero = {"seat": 0-based seat, "board": order over the pool (lower = earlier), "stack_pull": picks,
    "te_flex": picks (default 0), "last_board": optional order used for that seat's final pick only,
    "hold_bench": keep the bench slot open until the final pick}: that seat drafts from the given board with
    no noise; the other seats are the field. More hero keys, all optional: "bring_pull" (picks a player from his
    quarterback's opponent moves up), "not_before" / "force_by" ({position: 0-based round}), "reach" (never take
    a player more than that many picks ahead of his ADP), "cap" ({position: most he will draft}), and "fn" (a pick engine: fn(ctx, available, eligible,
    my_picks) returns the index, within ctx["D"], of the player to take; ctx["room"] holds every seat's picks so
    far as indices within ctx["D"], valid for the first ctx["k"] picks of the snake)."""
    T, rounds, R = fmt.teams, fmt.rounds, int(n_rooms)
    P = len(pool["name"])
    hboard = None if hero is None else np.asarray(hero["board"], dtype=np.float64)
    hlast = None if hero is None or hero.get("last_board") is None else np.asarray(hero["last_board"], dtype=np.float64)
    hold_bench = bool(hero and hero.get("hold_bench") and fmt.n_bench)
    BIG = 1.0e6                              # a soft "no": still taken when nothing else fits
    # draftable set: deep enough that no room runs dry at any position
    keep = np.zeros(P, dtype=bool)
    depth = T * rounds * 3
    for b in [x for x in (adp, hboard, hlast) if x is not None]:
        keep[np.argsort(b, kind="stable")[:depth]] = True
        for pos in fmt.positions:
            idx = np.flatnonzero(pool["pos"] == pos)
            need = T * (fmt.req.get(pos, 0) + (fmt.n_flex if pos in fmt.flex_pos else 0) + fmt.n_bench) + 4
            keep[idx[np.argsort(b[idx], kind="stable")[:need]]] = True
    D = np.flatnonzero(keep)
    nD = len(D)
    pos_names = fmt.positions
    pcode = np.array([pos_names.index(p) for p in pool["pos"][D]])
    team = pool["team_code"][D]
    is_qb = pool["pos"][D] == "QB"
    is_pc = np.isin(pool["pos"][D], PASS_CATCHERS)
    flexok = np.isin(pool["pos"][D], fmt.flex_pos)
    is_te = pool["pos"][D] == "TE"
    te_code = pos_names.index("TE") if "TE" in pos_names else -1
    a = adp[D]
    sd = noise * (1.0 + 0.12 * a)
    board = (a[None, None, :] + rng.standard_normal((R, T, nD)) * sd[None, None, :]).astype(np.float32)
    pull = np.full(T, float(stack_pull), dtype=np.float32)
    te_pen = np.full(T, float(te_flex or 0.0), dtype=np.float32)
    if hero is not None:
        board[:, hero["seat"], :] = hboard[D][None, :]
        pull[hero["seat"]] = float(hero.get("stack_pull", stack_pull))
        te_pen[hero["seat"]] = float(hero.get("te_flex", 0.0))

    avail = np.ones((R, nD), dtype=bool)
    open_pos = np.tile(np.array([fmt.req.get(p, 0) for p in pos_names]), (R, T, 1))
    open_flex = np.full((R, T), fmt.n_flex)
    open_bench = np.full((R, T), fmt.n_bench)
    qb_code = pos_names.index("QB") if "QB" in pos_names else -1
    qb_team = np.full((R, T), -1)
    qb_opp = np.full((R, T), -2)
    code_of = dict(zip(pool["team"].tolist(), pool["team_code"].tolist()))
    opp = np.array([code_of.get(o, -1) for o in pool["opp"][D]])
    has_pc = np.zeros((R, T, pool["n_teams"]), dtype=bool)
    rosters = np.zeros((R, T, rounds), dtype=np.int64)
    rows = np.arange(R)
    for k in range(T * rounds):
        rnd, j = divmod(k, T)
        seat = j if rnd % 2 == 0 else T - 1 - j
        sc = board[:, seat, :].copy()
        if hlast is not None and seat == hero["seat"] and rnd == rounds - 1:
            sc = np.tile(hlast[D].astype(np.float32), (R, 1))             # the hero's final pick uses its own board
        p_now = pull[seat]
        if hero is not None and seat == hero["seat"] and rnd == rounds - 1 and hero.get("last_pull"):
            p_now = float(hero["last_pull"])
        if p_now > 0:
            mates = is_pc[None, :] & (team[None, :] == qb_team[:, seat][:, None])
            my_qb = is_qb[None, :] & has_pc[:, seat, :][:, team] & (qb_team[:, seat] < 0)[:, None]
            sc -= p_now * (mates | my_qb)
        if te_pen[seat] and te_code >= 0 and fmt.req.get("TE", 0):
            sc += te_pen[seat] * (is_te[None, :] & (open_pos[:, seat, te_code] == 0)[:, None])
        if te_pen[seat] and qb_code >= 0 and fmt.n_bench and fmt.req.get("QB", 0):      # nor a second quarterback
            sc += te_pen[seat] * (is_qb[None, :] & (open_pos[:, seat, qb_code] == 0)[:, None])
        is_hero = hero is not None and seat == hero["seat"]
        if is_hero:
            if hero.get("bring_pull"):                                                  # someone from his quarterback's opponent
                sc -= float(hero["bring_pull"]) * ((team[None, :] == qb_opp[:, seat][:, None]) & ~is_qb[None, :])
            for p, r0 in (hero.get("not_before") or {}).items():                        # no such position before round r0 (0-based)
                if p in pos_names and rnd < r0:
                    sc += BIG * (pcode == pos_names.index(p))[None, :]
            for p, r1 in (hero.get("force_by") or {}).items():                          # that position by round r1 at the latest
                if p in pos_names and rnd >= r1:
                    c0 = pos_names.index(p)
                    sc += BIG * ((open_pos[:, seat, c0] > 0)[:, None] & (pcode != c0)[None, :])
            for p, most in (hero.get("cap") or {}).items():                             # never more than `most` at that position
                if p in pos_names and rnd:
                    c0 = pos_names.index(p)
                    full = (pcode[rosters[:, seat, :rnd]] == c0).sum(1) >= most
                    sc += BIG * (full[:, None] & (pcode == c0)[None, :])
            if hero.get("reach") is not None:                                           # never more than `reach` picks ahead of ADP
                sc += BIG * (a > (k + 1 + float(hero["reach"])))[None, :]
        elig = (open_pos[:, seat, :][:, pcode] > 0) | ((open_flex[:, seat] > 0)[:, None] & flexok[None, :])
        if not (hold_bench and seat == hero["seat"] and rnd < rounds - 1):
            elig = elig | (open_bench[:, seat] > 0)[:, None]
        ok = avail & elig
        if not ok.any(1).all():
            raise SystemExit("draft ran out of players for an open slot; the slate is too thin for this format")
        sc[~ok] = np.inf
        pick = sc.argmin(1)
        if is_hero and hero.get("fn"):                                                  # a pick engine decides, room by room
            ctx = {"D": D, "rnd": rnd, "k": k, "seat": seat, "teams": T, "rounds": rounds, "adp": a}
            pick = np.array([hero["fn"]({**ctx, "room": rosters[r]}, avail[r], ok[r], rosters[r, seat, :rnd]) for r in rows], dtype=np.int64)
        rosters[:, seat, rnd] = pick
        avail[rows, pick] = False
        pc = pcode[pick]
        specific = open_pos[rows, seat, pc] > 0
        open_pos[rows, seat, pc] -= specific
        to_flex = ~specific & (open_flex[:, seat] > 0) & flexok[pick]     # the narrowest open slot first
        open_flex[:, seat] -= to_flex
        open_bench[:, seat] -= ~specific & ~to_flex
        q = is_qb[pick]
        qb_team[rows[q], seat] = team[pick[q]]
        qb_opp[rows[q], seat] = opp[pick[q]]
        c = is_pc[pick]
        has_pc[rows[c], seat, team[pick[c]]] = True
    return D[rosters]


def roster_totals(rosters, X):
    """(n_rosters, S) simulated totals for an (n_rosters, n_slots) array of pool indices."""
    flat = np.asarray(rosters).reshape(-1, np.asarray(rosters).shape[-1])
    tot = np.zeros((flat.shape[0], X.shape[1]), dtype=np.float32)
    for j in range(flat.shape[1]):
        tot += X[flat[:, j]]
    return tot


def roster_scores(rosters, pool, fmt, chunk=1500):
    """(n_rosters, S) simulated scores under the format's rules. Without a bench this is the plain total. With
    a bench, the lowest scorer who MAY sit is dropped in each sim: a player may sit only if his position still
    has its required starters without him. That is exactly "the best legal starting lineup"."""
    flat = np.asarray(rosters).reshape(-1, np.asarray(rosters).shape[-1])
    X = pool["X"]
    if not fmt.n_bench:
        return roster_totals(flat, X)
    ok = can_sit(flat, pool, fmt)
    out = np.empty((flat.shape[0], X.shape[1]), dtype=np.float32)
    for a in range(0, flat.shape[0], chunk):
        d = X[flat[a:a + chunk]]                                          # (rosters, slots, sims)
        out[a:a + chunk] = d.sum(1) - np.where(ok[a:a + chunk, :, None], d, np.inf).min(1)
    return out


def can_sit(flat, pool, fmt):
    """(n_rosters, slots) bool: may this player be the one on the bench, i.e. do the other players still make a
    legal starting lineup. A flex position needs at least its required starters left; a position the flex cannot
    take (a quarterback) needs exactly its required starters left, so with two quarterbacks one of them sits."""
    pos = pool["pos"][np.asarray(flat)]
    ok = np.ones(pos.shape, dtype=bool)
    for p in fmt.positions:
        is_p = pos == p
        left = is_p.sum(1)[:, None] - is_p
        r = fmt.req.get(p, 0)
        ok &= (left >= r) if p in fmt.flex_pos else (left == r)
    return ok


def field_lines(F, presorted=False):
    """Per-sim score needed to be in the top 1% and the top 0.1% of the simulated field."""
    N = F.shape[0]
    k1, k01 = min(N - 1, int(np.ceil(0.99 * N))), min(N - 1, int(np.ceil(0.999 * N)))
    part = F if presorted else np.partition(F, sorted({k1, k01}), axis=0)
    return part[k1], part[k01]


def payout_vector(entries, table):
    """Prize by finishing place (index 0 = first) for a contest of `entries`, from "1:50000,2:20000,6-7:2000,..."."""
    pay = np.zeros(int(entries))
    for part in str(table).replace(" ", "").split(","):
        if not part:
            continue
        places, prize = part.split(":")
        lo, _, hi = places.partition("-")
        lo, hi = int(lo), int(hi or lo)
        if lo < 1 or hi < lo:
            raise SystemExit(f"payouts: bad places {places!r}")
        pay[lo - 1:min(hi, len(pay))] = float(prize.replace("$", ""))
    return pay


def make_contest(name=None, fee=None, entries=None, payouts=None):
    """Contest settings from a known name and/or explicit numbers. None when no prize table is given."""
    c = dict(CONTESTS[name]) if name else {}
    if name is None and not payouts:
        return None
    c.update({k: v for k, v in (("fee", fee), ("entries", entries), ("payouts", payouts)) if v})
    if not c.get("payouts") or not c.get("entries") or not c.get("fee"):
        raise SystemExit("a contest needs --fee, --entries and --payouts (or --contest NAME)")
    c.setdefault("name", "custom contest")
    c["pay"] = payout_vector(c["entries"], c["payouts"])
    c["pod"] = payout_vector(c["entries"], f"1-{PODIUM}:1")          # 1 for a top-three finish: the success measure
    c["prizes"] = float(c["pay"].sum())
    c["paid"] = int((c["pay"] > 0).sum())
    return c


def resample_pay(pay, m):
    """The prize table at the simulated field's size: the roster at simulated place r stands for contest places
    r*N/m up to (r+1)*N/m and gets their average prize. The field's average prize stays exactly prizes / entries."""
    n = len(pay)
    cum = np.concatenate([[0.0], np.cumsum(pay)])
    edge = np.arange(m + 1) * (n / m)
    return np.diff(np.interp(edge, np.arange(n + 1), cum)) * (m / n)


def payouts_multi(tot, sorted_field, pays):
    """For each row of simulated totals, the average of each table in `pays` (a prize table, or 1s for the top
    three places) over the sims: in every sim the roster's place in the simulated field is looked up in the
    table resampled to the field's size; rosters level on points split the places they cover, as DraftKings
    does. `sorted_field` is the field's totals sorted ascending within each sim. Returns one array per table."""
    M, S = sorted_field.shape
    cums = [np.concatenate([[0.0], np.cumsum(resample_pay(p, M))]) for p in pays]
    out = [np.zeros(tot.shape[0]) for _ in pays]
    for s in range(S):
        col = sorted_field[:, s]
        lo = np.minimum(M - np.searchsorted(col, tot[:, s], side="right"), M - 1)      # rosters strictly ahead
        hi = np.minimum(np.maximum(M - np.searchsorted(col, tot[:, s], side="left"), lo + 1), M)
        for o, cum in zip(out, cums):
            o += (cum[hi] - cum[lo]) / (hi - lo)                                        # tied rosters split their places
    return [o / S for o in out]


def payouts_for(tot, sorted_field, pay):
    """Average prize for each row of simulated totals (see payouts_multi)."""
    return payouts_multi(tot, sorted_field, [pay])[0]


def roster_keys(flat):
    """One hashable key per roster: its players, whatever the pick order."""
    return [r.tobytes() for r in np.sort(np.asarray(flat, dtype=np.int64), axis=1)]


def duplicate_stats(flat, entries, field_keys=None):
    """How often a roster's exact seven players show up again. With no field_keys the rosters ARE the field:
    each one's twins among the others, scaled to a contest of `entries`. With field_keys (a Counter of the
    field's roster_keys and the field's size) the rosters are outside drafters. Returns the average number of
    identical entries expected in the contest and the share of rosters expected to have at least one."""
    keys = roster_keys(flat)
    if field_keys is None:
        cnt = Counter(keys)
        lam = np.array([cnt[k] - 1 for k in keys]) * (entries - 1) / max(1, len(keys) - 1)
    else:
        cnt, m = field_keys
        lam = np.array([cnt.get(k, 0) for k in keys]) * entries / max(1, m)
    return {"twins": float(lam.mean()), "share": float((1.0 - np.exp(-lam)).mean())}


def rates(tot, line1, line01):
    """Top-1% and top-0.1% rate for each row of simulated totals."""
    return (tot >= line1[None, :]).mean(1), (tot >= line01[None, :]).mean(1)


def structure(roster, pool):
    """(stack size, bring-back) for one roster: pass catchers on the QB's team, anyone on the QB's opponent."""
    pos, team, opp = pool["pos"], pool["team"], pool["opp"]
    qb = next((i for i in roster if pos[i] == "QB"), None)
    if qb is None:
        return None, False
    stack = sum(1 for i in roster if i != qb and team[i] == team[qb] and pos[i] in PASS_CATCHERS)
    back = any(team[i] == opp[qb] for i in roster if i != qb)
    return stack, back


def field_report(pool, rosters, fmt, contest=None):
    """Score the drafted field. Returns the per-sim lines plus tables by player, seat and structure. With a
    contest (make_contest) every table also carries the average prize per entry."""
    R, T, n = rosters.shape
    flat = rosters.reshape(-1, n)
    F = roster_scores(flat, pool, fmt)
    Fs = np.sort(F, axis=0) if contest else None
    line1, line01 = field_lines(Fs, presorted=True) if contest else field_lines(F)
    t1, t01 = rates(F, line1, line01)
    nan = np.full(flat.shape[0], np.nan)
    ev, pod = payouts_multi(F, Fs, [contest["pay"], contest["pod"]]) if contest else (nan, nan)
    N, P = flat.shape[0], len(pool["name"])
    cnt, s1, s01, sp, s3 = np.zeros(P), np.zeros(P), np.zeros(P), np.zeros(P), np.zeros(P)
    for j in range(n):
        np.add.at(cnt, flat[:, j], 1.0)
        np.add.at(s1, flat[:, j], t1)
        np.add.at(s01, flat[:, j], t01)
        np.add.at(sp, flat[:, j], ev)
        np.add.at(s3, flat[:, j], pod)
    with np.errstate(invalid="ignore", divide="ignore"):
        players = {"drafted": cnt / N, "top1": np.where(cnt >= 30, s1 / cnt, np.nan), "top01": np.where(cnt >= 30, s01 / cnt, np.nan),
                   "payout": np.where(cnt >= 30, sp / cnt, np.nan), "podium": np.where(cnt >= 30, s3 / cnt, np.nan)}
    Fr = F.reshape(R, T, -1)
    room_win = (Fr >= Fr.max(1, keepdims=True)).mean((0, 2))
    money = lambda v: None if contest is None else float(v)
    seats = [{"seat": s + 1, "top1": float(t1.reshape(R, T)[:, s].mean()), "top01": float(t01.reshape(R, T)[:, s].mean()),
              "room_win": float(room_win[s]), "payout": money(ev.reshape(R, T)[:, s].mean()),
              "podium": money(pod.reshape(R, T)[:, s].mean())} for s in range(T)]
    groups = {}
    for i, ro in enumerate(flat):
        st, back = structure(ro, pool)
        if st is None:
            continue
        key = (min(st, 2), back)
        g = groups.setdefault(key, [0, 0.0, 0.0, 0.0, 0.0, 0.0])
        g[0] += 1; g[1] += t1[i]; g[2] += t01[i]; g[3] += float(pool["proj"][ro].sum()); g[4] += ev[i]; g[5] += pod[i]
    structs = [{"stack": k[0], "bringback": k[1], "share": g[0] / N, "top1": g[1] / g[0], "top01": g[2] / g[0], "proj": g[3] / g[0],
                "payout": money(g[4] / g[0]), "podium": money(g[5] / g[0])} for k, g in sorted(groups.items())]
    keys = Counter(roster_keys(flat))
    return {"lines": (line1, line01), "sorted": Fs, "keys": (keys, N), "players": players, "seats": seats, "structures": structs,
            "n_rosters": N, "avg_total": float(F.mean()), "avg_line1": float(line1.mean()), "avg_line01": float(line01.mean()),
            "avg_payout": money(np.mean(ev)), "avg_podium": money(np.mean(pod)),
            "dup": duplicate_stats(flat, contest["entries"]) if contest else None}


# ------------------------------------------------------------------ 3. board tests
def hero_tests(pool, adp, fmt, field, opt_rate, rng, n_rooms, noise, stack_pull, te_flex=TE_FLEX_PENALTY, contest=None):
    """One seat drafts differently; everyone else is the field. Rates are against the field's own lines."""
    line1, line01 = field["lines"]
    opt_board = np.empty(len(opt_rate))
    opt_board[np.lexsort((adp, -opt_rate))] = np.arange(1, len(opt_rate) + 1)
    tests = [
        ("ADP exactly, field's stacking", adp, stack_pull, te_flex),
        ("ADP exactly, never stacks", adp, 0.0, te_flex),
        ("ADP exactly, stacks hard", adp, 3 * stack_pull + 4, te_flex),
        ("Our projection (points over replacement)", vorp_board(pool, fmt, "proj"), stack_pull, te_flex),
        ("Best-case points (p90 over replacement)", vorp_board(pool, fmt, "p90"), stack_pull, te_flex),
        ("Optimal rate, ignoring ADP", opt_board, stack_pull, 0.0),
    ]
    tests = [t + (None,) for t in tests]
    if fmt.n_bench:                      # same first six picks, only the seventh (bench) pick differs
        order = lambda v: np.argsort(np.argsort(-np.asarray(v, dtype=np.float64), kind="stable")) + 1.0
        is_qb = pool["pos"] == "QB"
        tests += [
            ("ADP exactly, seventh pick = best projection left", adp, stack_pull, te_flex, order(pool["proj"])),
            ("ADP exactly, seventh pick = highest ceiling left", adp, stack_pull, te_flex, order(pool["p90"])),
            ("ADP exactly, seventh pick = a second quarterback", adp, stack_pull, te_flex, order(pool["proj"] + 1000.0 * is_qb)),
            ("ADP exactly, seventh pick = a teammate of his quarterback", adp, 1000.0, te_flex, order(pool["proj"] * ~is_qb)),
        ]
    out = []
    for label, board, pull, tef, last in tests:
        by_seat = []
        for seat in range(fmt.teams):
            h = {"seat": seat, "board": board, "stack_pull": pull, "te_flex": tef}
            if last is not None:
                h.update(last_board=last, hold_bench=True)
                if pull >= 1000.0:       # stack only with the last pick: the field's lean before it
                    h.update(stack_pull=stack_pull, last_pull=pull)
            ro = draft_rooms(pool, adp, fmt, n_rooms, rng, noise, stack_pull, te_flex=te_flex, hero=h)
            sc = roster_scores(ro[:, seat, :], pool, fmt)
            t1, t01 = rates(sc, line1, line01)
            ev = pod = dup = None
            if contest:
                e, p3 = payouts_multi(sc, field["sorted"], [contest["pay"], contest["pod"]])
                ev, pod = float(e.mean()), float(p3.mean())
                dup = duplicate_stats(ro[:, seat, :], contest["entries"], field["keys"])["share"]
            by_seat.append((float(t1.mean()), float(t01.mean()), ev, pod, dup))
        avg = lambda j: float(np.mean([b[j] for b in by_seat])) if contest else None
        out.append({"test": label, "top1": float(np.mean([b[0] for b in by_seat])), "top01": float(np.mean([b[1] for b in by_seat])),
                    "by_seat_top1": [round(b[0], 4) for b in by_seat], "payout": avg(2), "podium": avg(3), "dup": avg(4)})
    return out


def find_roster(names, pool, fmt):
    idx = {}
    for i, n in enumerate(pool["name"]):
        idx.setdefault(norm_name(n), []).append(i)
    out = []
    for n in names:
        c = idx.get(norm_name(n))
        if not c:
            raise SystemExit(f"--roster: not in the player pool: {n}")
        out.append(c[0])
    if len(out) != fmt.rounds or len(set(out)) != len(out):
        raise SystemExit(f"--roster: need {fmt.rounds} different players, got {len(out)}")
    need, flex, bench = dict(fmt.req), fmt.n_flex, fmt.n_bench
    for i in out:
        p = pool["pos"][i]
        if need.get(p, 0) > 0:
            need[p] -= 1
        elif flex > 0 and p in fmt.flex_pos:
            flex -= 1
        elif bench > 0:
            bench -= 1
        else:
            raise SystemExit(f"--roster: {pool['name'][i]} ({p}) does not fit the roster {' '.join(fmt.slots)}")
    return out


# ------------------------------------------------------------------ output
def pct(v, d=1):
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{100 * v:.{d}f}%"


def player_rows(pool, adp, opt_tab, field):
    fp = field["players"]
    rows = []
    for i in range(len(pool["name"])):
        o = opt_tab[i]
        rows.append({"player": pool["name"][i], "pos": pool["pos"][i], "team": pool["team"][i], "opp": pool["opp"][i],
                     "status": pool["status"][i], "play": round(float(pool["play"][i]), 2) if "play" in pool else 1.0,
                     "proj_if_plays": round(float(pool["proj_play"][i] if "proj_play" in pool else pool["proj"][i]), 2),
                     "proj": round(float(pool["proj"][i]), 2), "p90": round(float(pool["p90"][i]), 1),
                     "adp": round(float(adp[i]), 1), "drafted": float(fp["drafted"][i]), "optimal": o["opt"],
                     "optimal_if_own_qb": o["opt_own_qb"], "optimal_if_opp_qb": o["opt_opp_qb"], "top5_at_pos": o["top5"],
                     "top1_when_rostered": None if np.isnan(fp["top1"][i]) else float(fp["top1"][i]),
                     "top01_when_rostered": None if np.isnan(fp["top01"][i]) else float(fp["top01"][i]),
                     "payout_when_rostered": None if np.isnan(fp["payout"][i]) else round(float(fp["payout"][i]), 2),
                     "podium_when_rostered": None if np.isnan(fp["podium"][i]) else float(fp["podium"][i])})
    return rows


def write_csv(path, rows):
    cols = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in sorted(rows, key=lambda r: r["adp"]):
            w.writerow(["" if r[c] is None else (round(r[c], 4) if isinstance(r[c], float) else r[c]) for c in cols])


def md_table(head, body):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in body])


def write_md(path, slate, fmt, rows, field, hero, roster_res, meta):
    base = 1.0 / fmt.teams
    c = meta.get("contest")
    usd = lambda v: "" if v is None else f"${v:,.2f}"
    roi = lambda v: "" if v is None or not c else f"{100 * (v / c['fee'] - 1):+.0f}%"
    base3 = PODIUM / c["entries"] if c else None
    one_in = lambda p: "" if p is None else ("never" if p <= 0 else f"1 in {1 / p:,.0f}")
    xf = lambda p: "" if p is None or not c else f"{p / base3:.1f}x"
    top3 = lambda d: [one_in(d.get("podium")), xf(d.get("podium")), usd(d.get("payout"))] if c else []
    top3_head = ["Top-3 finish", "vs field", "Avg prize"] if c else []
    L = [f"# Battle Royale read: {slate['slate_key']}", "",
         f"Format: {fmt.describe()}. {meta['setup_line']}",
         f"ADP: {meta['adp_line']}",
         f"Field: {field['n_rosters']:,} rosters drafted in {field['n_rosters'] // fmt.teams:,} rooms, scored in {meta['sims']:,} sims. "
         f"Average roster {field['avg_total']:.1f} pts; top 1% needs {field['avg_line1']:.1f}, top 0.1% needs {field['avg_line01']:.1f} on average.", ""]
    if c:
        L += [f"Contest: {c['name']}. ${c['fee']:,.0f} entry, {c['entries']:,} entries, ${c['prizes']:,.0f} in prizes, ${c['first']:,.0f} to first, "
              f"{c['paid']:,} places paid ({pct(c['paid'] / c['entries'])}), smallest prize ${c['min_cash']:,.0f}"
              + (f", {c['max_entries']} entries per person at most" if c.get("max_entries") else "") + ". "
              f"The average entry gets back {usd(c['prizes'] / c['entries'])} of its ${c['fee']:,.0f} ({roi(c['prizes'] / c['entries'])}): that gap is DraftKings' cut, and every payout below is measured against it. "
              f"Simulated field average: {usd(field['avg_payout'])}.", "",
              f"**Success measure: a first, second or third place.** For an average entry that is {one_in(base3)} "
              f"(simulated field: {one_in(field['avg_podium'])}). \"vs field\" is how many times more often than that.",
              f"Duplicates: {pct(field['dup']['share'])} of simulated field entries have at least one identical seven somewhere in the contest "
              f"({field['dup']['twins']:.2f} twins on average). An identical lineup splits its prize.", ""]
    if roster_res:
        L += ["## Your roster", "", ", ".join(roster_res["names"]), "",
              f"Projected {roster_res['proj']:.1f}, best case (p90) {roster_res['p90']:.1f}. "
              f"Top 1%: {pct(roster_res['top1'], 2)} (field 1.00%). Top 0.1%: {pct(roster_res['top01'], 2)} (field 0.10%)."
              + (f" Top-3 finish: {one_in(roster_res['podium'])} ({xf(roster_res['podium'])} the field; coarse, it rests on {meta['sims']:,} sims). "
                 f"Average prize {usd(roster_res['payout'])}. Identical lineups expected in the contest: {roster_res['twins']:.2f}." if c else ""), ""]
    L += ["## Optimal-roster table (top 40)", "",
          "Optimal = share of sims the player is on the best possible roster. Drafted = share of field rosters with him "
          f"(the most it can be is {pct(base)}). Top 1% when rostered = how often a field roster with him finished in the top 1% (field average 1.0%).", ""]
    top = sorted(rows, key=lambda r: -r["optimal"])[:40]
    L.append(md_table(["Player", "Pos", "Team", "Proj", "ADP", "Drafted", "Optimal", "If own QB hits", "If opp QB hits", "Top 5 at pos", "Top 1% when rostered"]
                      + (["Top-3 finish when rostered"] if c else []),
                      [[r["player"], r["pos"], r["team"], f"{r['proj']:.1f}", f"{r['adp']:.0f}", pct(r["drafted"]), pct(r["optimal"]),
                        pct(r["optimal_if_own_qb"]), pct(r["optimal_if_opp_qb"]), pct(r["top5_at_pos"], 0), pct(r["top1_when_rostered"], 2)]
                       + ([xf(r["podium_when_rostered"])] if c else []) for r in top]))
    late = sorted([r for r in rows if r["drafted"] < 0.5 * base and r["optimal"] >= 0.01], key=lambda r: -r["optimal"])[:15]
    if late:
        L += ["", "## Mostly undrafted, still on the optimal roster", "",
              f"Players on fewer than {pct(0.5 * base)} of rosters who make the best roster in at least 1% of sims.", "",
              md_table(["Player", "Pos", "Team", "Proj", "Best case", "ADP", "Drafted", "Optimal"],
                       [[r["player"], r["pos"], r["team"], f"{r['proj']:.1f}", f"{r['p90']:.1f}", f"{r['adp']:.0f}", pct(r["drafted"]), pct(r["optimal"])] for r in late])]
    inj = sorted([r for r in rows if r.get("play", 1.0) < 1.0 and r["proj_if_plays"] >= 3], key=lambda r: -r["proj_if_plays"])[:25]
    if inj:
        L += ["", "## Questionable and doubtful players", "",
              "There is no late swap in a Battle Royale, so a questionable player is drafted as a gamble on his status: in the sims "
              "he scores zero whenever he sits, and his teammates absorb his share in those sims. Plays = his chance to play, from his "
              "tag and his last practice (2023-25: questionable 91% after a full practice, 68% limited, 53% did not practice; doubtful 1%). "
              f"If he plays he keeps {ROLE_IF_PLAYS:.0%} of his usual output. The bench is the hedge: only the best six score, so a questionable "
              "pick with a healthy backup at his position loses little when he sits. Check the news before drafting one; once inactives "
              "are out (about 90 minutes before kickoff) rebuild, and the tags settle.", "",
              md_table(["Player", "Pos", "Team", "Tag", "Plays", "Proj if he plays", "Proj", "ADP", "Drafted", "Optimal"],
                       [[r["player"], r["pos"], r["team"], r["status"], pct(r["play"], 0), f"{r['proj_if_plays']:.1f}", f"{r['proj']:.1f}",
                         f"{r['adp']:.0f}", pct(r["drafted"]), pct(r["optimal"])] for r in inj])]
    L += ["", "## Roster structure in the simulated field", "",
          "Pass catchers on the QB's own team, and whether anyone from the QB's opponent is on the roster. "
          "Field rosters only, so the groups also differ in who they hold: a first read, not a controlled test.", "",
          md_table(["QB stack", "Bring-back", "Share of field", "Projected", "Top 1%", "Top 0.1%"] + top3_head,
                   [[("QB alone", "QB + 1", "QB + 2 or more")[s["stack"]], "yes" if s["bringback"] else "no", pct(s["share"]),
                     f"{s['proj']:.1f}", pct(s["top1"], 2), pct(s["top01"], 3)] + top3(s) for s in field["structures"]]),
          "", "## Draft seat", "",
          md_table(["Seat", "Wins the room", "Top 1%", "Top 0.1%"] + top3_head,
                   [[s["seat"], pct(s["room_win"]), pct(s["top1"], 2), pct(s["top01"], 3)] + top3(s) for s in field["seats"]])]
    if field.get("bench"):
        b = field["bench"]
        L += ["", "## The bench", "",
              f"The best legal six score. For a field roster that rule is worth {b['gain']:.1f} points on average over always sitting its lowest-projected player; "
              f"someone other than that player ends up on the bench in {pct(b['swapped'], 0)} of sims. {pct(b['two_qb'], 1)} of field rosters hold two quarterbacks."]
    if hero:
        L += ["", "## Board tests", "",
              "One seat drafts as described, the other seats draft like the field. Averaged over every seat. Field average is 1.00% / 0.100%. "
              "The rows that use our numbers assume our projections are right wherever they disagree with the field's ADP, so they overstate the real gap; "
              "the ADP rows (same board, different stacking or a different seventh pick) are the fair comparisons.", "",
              md_table(["Drafter", "Top 1%", "Top 0.1%"] + top3_head + (["Duplicated"] if c else []),
                       [[h["test"] + ("" if h["test"].startswith("ADP exactly") else " *"), pct(h["top1"], 2), pct(h["top01"], 3)]
                        + top3(h) + ([pct(h["dup"])] if c else []) for h in hero]),
              "", "\\* Uses our own numbers against a field that does not have them: not an expected return. "
              "Rows that pick the seventh player a set way also use our projection for that one pick, so compare them only with each other."]
    L += ["", "## Limits", "",
          "- Every rate here is measured inside our own sims. It says what is best if the sims are right, not how right they are.",
          "- " + meta["adp_limit"],
          "- " + meta["scoring_limit"],
          "- Injury tags are the most severe of our data and DraftKings' at build time; a news report that a player will or will not play "
          "is not read automatically (pass it with --play-player).", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Battle Royale: optimal-roster table and field simulator from the slate's sims.")
    ap.add_argument("--slate-key")
    ap.add_argument("--latest", action="store_true")
    ap.add_argument("--format", choices=sorted(FORMATS), default="dk")
    ap.add_argument("--teams", "--pod", dest="teams", type=int, help="drafters per room (overrides --format)")
    ap.add_argument("--slots", help='roster, e.g. "QB,RB,WR,WR,TE,FLEX" (overrides --format; SFLEX = QB allowed)')
    ap.add_argument("--scoring", choices=["dk", "half"], help="dk = the stored sims as they are; half = half-PPR, converted (overrides --format)")
    ap.add_argument("--setup", choices=["auto", "sabersim", "props", "none"], default="auto", help="projection setup, as in the Sunday build")
    ap.add_argument("--corr", default="off", help='"on" = calibrate who-booms-with-whom to 2024-25 outcomes (build_lineups --corr); "off" = the sims as stored, like the Sunday build')
    ap.add_argument("--adp-file", help="CSV with a player-name column and an ADP column")
    ap.add_argument("--adp-source", choices=["dk", "salary", "proj"], default="salary",
                    help="ADP when no --adp-file is given: dk = DraftKings' default draft rank (fetched), salary = salary stand-in (default), proj = our own projection")
    ap.add_argument("--snake", help="DraftKings Snake pool CSV to read the default draft rank from, instead of fetching")
    ap.add_argument("--te-flex-penalty", type=float, default=TE_FLEX_PENALTY, help="picks a second tight end drops on a field drafter's board")
    ap.add_argument("--rooms", type=int, default=2000, help="draft rooms in the simulated field")
    ap.add_argument("--adp-noise", type=float, default=1.0, help="how far drafters stray from ADP (1 = about 2 picks at ADP 10)")
    ap.add_argument("--stack-pull", type=float, default=3.0, help="picks a field drafter moves a teammate of his QB up his board")
    ap.add_argument("--exclude", action="append", default=[], help="player name to remove (repeatable)")
    ap.add_argument("--play", default="", help='play chance by injury tag, replacing the fitted ones, e.g. "Q=0.6,D=0" '
                                               '(default: Q 91/68/53%% by full/limited/no practice, 70%% unknown; D 2%%)')
    ap.add_argument("--play-player", default="", help='play chance for named players from the news, e.g. "Mike Evans=0.95; Brock Bowers=0"')
    ap.add_argument("--roster", help="comma-separated player names: report that roster's top-finish odds")
    ap.add_argument("--contest", choices=sorted(CONTESTS), help="a known tournament: adds the average prize and ROI per entry to every table")
    ap.add_argument("--fee", type=float, help="entry fee, for a contest not in the list (with --entries and --payouts)")
    ap.add_argument("--entries", type=int, help="contest size in entries")
    ap.add_argument("--payouts", help='prize table, e.g. "1:50000,2:20000,3:10000,6-7:2000,..."')
    ap.add_argument("--hero", action="store_true", help="run the board tests (one seat drafts differently)")
    ap.add_argument("--hero-rooms", type=int, default=500)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--json", help="also write everything as JSON")
    return ap.parse_args(argv)


def run(args, slate, rows, ext, matrix, log=lambda *a: None):
    """Everything after loading. Returns (fmt, player rows, field, hero tests, roster result, meta)."""
    base = FORMATS[args.format]
    fmt = Format(args.teams or base["teams"], args.slots.split(",") if args.slots else base["slots"], args.scoring or base["scoring"])
    raw_means = {r["site_player_id"]: r["mean"] for r in rows}
    info = apply_setup(slate, rows, ext, matrix, args.setup, args.out_dir, log, getattr(args, "corr", "off"))
    pool = make_pool(rows, matrix, fmt, raw_means, args.exclude, play_players=parse_play_players(getattr(args, "play_player", "")),
                     play=parse_play(getattr(args, "play", "")))
    rng = np.random.default_rng(args.seed)
    log(f"{slate['slate_key']}: {fmt.describe()}; {len(pool['name'])} players, {pool['X'].shape[1]} sims")

    src = getattr(args, "adp_source", "salary")
    snake = getattr(args, "snake", None)
    if src == "dk" and not snake and not args.adp_file:
        snake = fetch_snake_csv("NFL", pool["name"], Path(args.out_dir) / f"DKSnake_{slate['slate_key']}.csv", log)
        if not snake:
            log("no DraftKings Snake pool matches this slate; using salary order, which the default rank follows")
    if snake:                                                        # DraftKings' tags as of now (fresher than ours)
        apply_injuries(pool, snake_status(snake))
    inj = injury_rows(pool)
    if inj:
        log(f"injury-tagged: {len(inj)} players, e.g. " + ", ".join(f"{r['player']} {r['status']} {pct(r['play'], 0)}" for r in inj[:6]))
    opt, best = optimal_rosters(pool, fmt)
    opt_tab = optimal_table(pool, opt)
    if (src in ("salary", "dk")) and not (pool["salary"] > 0).any():
        src = "proj"
    pool["salary_pts"] = salary_points(pool) if src in ("salary", "dk") else pool["proj"]
    proxy = vorp_board(pool, fmt, "salary_pts")
    te_flex = getattr(args, "te_flex_penalty", TE_FLEX_PENALTY)
    if args.adp_file:
        adp, matched = read_adp_file(args.adp_file, pool, proxy)
        adp_line = f"from {Path(args.adp_file).name} ({matched} players matched)."
        adp_limit = "Draft rates follow the ADP file; drafters are modelled as ADP plus noise, with a lean toward stacking."
    elif snake:
        adp, matched = read_dk_rank(snake, pool, proxy)
        adp_line = f"DraftKings' default draft rank from its Snake pool ({matched} of {len(pool['name'])} players matched), plus noise."
        adp_limit = ("The field is modelled as DraftKings' default draft rank plus noise, with a lean toward stacking. "
                     "No real draft data exists yet, so draft rates and the board tests are rough.")
    elif src == "dk" and (pool["salary"] > 0).any():
        adp = salary_order(pool)
        adp_line = "DraftKings salary order (its default draft rank follows it; no Snake pool was available), plus noise."
        adp_limit = ("The field is modelled as DraftKings' default draft rank plus noise, with a lean toward stacking. "
                     "No real draft data exists yet, so draft rates and the board tests are rough.")
    else:
        adp = proxy
        if src in ("salary", "dk"):
            adp_line = "stand-in built from DraftKings salaries (salary-implied points over a replacement player). No ADP file was given."
            adp_limit = ("ADP is a stand-in from DraftKings salaries: the simulated field drafts the players the market prices highest. "
                         "Real rooms will differ, so draft rates and the board tests are rough until a real ADP file is passed with --adp-file.")
        else:
            adp_line = "stand-in built from our own projection (points over a replacement player). No ADP file was given."
            adp_limit = ("ADP is a stand-in from our own projection, so the simulated field drafts off our numbers. "
                         "Draft rates and the board tests are rough until a real ADP file is passed with --adp-file.")
    contest = make_contest(getattr(args, "contest", None), getattr(args, "fee", None), getattr(args, "entries", None), getattr(args, "payouts", None))
    rosters = draft_rooms(pool, adp, fmt, args.rooms, rng, args.adp_noise, args.stack_pull, te_flex=te_flex)
    field = field_report(pool, rosters, fmt, contest)
    field["bench"] = bench_value(pool, fmt, rosters, seed=args.seed or 0) if fmt.n_bench else None
    hero = hero_tests(pool, adp, fmt, field, np.array([o["opt"] for o in opt_tab]), rng, args.hero_rooms, args.adp_noise, args.stack_pull, te_flex, contest) if args.hero else None
    roster_res = None
    if args.roster:
        ids = find_roster([n.strip() for n in args.roster.split(",") if n.strip()], pool, fmt)
        tot = roster_scores(np.array([ids]), pool, fmt)
        t1, t01 = rates(tot, *field["lines"])
        roster_res = {"names": [pool["name"][i] for i in ids], "proj": float(pool["proj"][ids].sum()), "p90": float(np.percentile(tot, 90)),
                      "top1": float(t1[0]), "top01": float(t01[0]), "payout": None, "podium": None, "twins": None}
        if contest:
            e, p3 = payouts_multi(tot, field["sorted"], [contest["pay"], contest["pod"]])
            roster_res.update(payout=float(e[0]), podium=float(p3[0]),
                              twins=duplicate_stats(np.array([ids]), contest["entries"], field["keys"])["twins"])
    setup_name = {"sabersim": "SaberSim projections", "props": "props-only setup (the Sunday build's)", "none": "props + sim defaults (no sportsbook props)"}[info["setup"]]
    meta = {"sims": int(pool["X"].shape[1]), "setup": info["setup"], "setup_line": f"Projections: {setup_name}." + (" Correlations calibrated to 2024-25 outcomes." if getattr(args, "corr", "off") != "off" else ""), "adp_line": adp_line,
            "adp_limit": adp_limit, "best_roster_avg": float(best.mean()),
            "contest": None if contest is None else {k: contest[k] for k in ("name", "fee", "entries", "prizes", "paid") if k in contest} | {"max_entries": contest.get("max_entries"), "first": float(contest["pay"][0]), "min_cash": float(contest["pay"][contest["paid"] - 1])},
            "scoring_limit": ("Half-PPR points are converted from DraftKings points with one factor per player (his simulated catches and no yardage bonuses), not re-scored sim by sim."
                              if fmt.scoring == "half" else "Scoring is DraftKings points, exactly as simulated.")}
    return fmt, player_rows(pool, adp, opt_tab, field), field, hero, roster_res, meta


def main(argv=None):
    args = parse_args(argv)
    if not args.slate_key and not args.latest:
        raise SystemExit("give --slate-key or --latest")
    log = lambda *a: print(*a, file=sys.stderr)
    slate, rows, ext, _own_model, matrix = bl.load_board(bl.get_client(), args.slate_key)
    if not matrix:
        raise SystemExit(f"{slate['slate_key']} has no sim matrix yet; run simulate.py first")
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fmt, prow, field, hero, roster_res, meta = run(args, slate, rows, ext, matrix, log)
    stem = f"battle_royale_{slate['slate_key']}_{'custom' if (args.slots or args.scoring) else args.format}" + (f"_pod{fmt.teams}" if args.teams else "")
    write_csv(out / f"{stem}_players.csv", prow)
    write_md(out / f"{stem}.md", slate, fmt, prow, field, hero, roster_res, meta)
    if args.json:
        fld = {k: v for k, v in field.items() if k not in ("lines", "players", "sorted", "keys")}
        json.dump({"slate": slate["slate_key"], "format": {"teams": fmt.teams, "slots": fmt.slots, "scoring": fmt.scoring},
                   "meta": meta, "players": prow, "field": fld, "hero": hero, "roster": roster_res}, open(args.json, "w"), indent=1)
    top = sorted(prow, key=lambda r: -r["optimal"])[:12]
    print(f"{slate['slate_key']} · {fmt.describe()} · best possible roster averages {meta['best_roster_avg']:.1f} pts")
    for r in top:
        print(f"  {r['pos']:3} {r['team']:4} {r['player']:<24} proj {r['proj']:5.1f}  ADP {r['adp']:5.1f}  drafted {pct(r['drafted']):>6}  optimal {pct(r['optimal']):>6}")
    print(f"wrote {out / (stem + '.md')} and {out / (stem + '_players.csv')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

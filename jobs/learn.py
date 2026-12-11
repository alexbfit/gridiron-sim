"""
Weekly learning loop: grade every finished main slate, refit the tunable knobs on held-out weeks, and propose a
change only when it beats the live setting out of sample.

  python jobs/learn.py                              # Supabase (as-of lock) -> data/learn/{dataset.psv, scoreboard.json, report.md, proposals.json, proj_error_by_pos.csv}
  python jobs/learn.py --from-file data/learn/dataset.psv      # same, from a saved dataset (no network)
  python jobs/learn.py --apply                      # also edit the source constants for every proposal that passed both gates

What it does, in order:
  1. Dataset. One row per player-week of every 2026+ DK main slate with results: the props and sim projections AS OF
     LOCK (latest version with updated_at <= first kickoff, from slate_projections + slate_projections_history, so
     nothing written after lock leaks in), salary, status, team implied total, the sim's p10/p90, actual DK points.
  2. Grade. For each week: the live projection (rebuilt from the stored inputs with today's constants) vs raw sim vs
     props-only, within-game Spearman (the projections track's metric), Pearson, MAE and bias, by position; the sim's
     p10/p90 coverage; the scored GPP lineups (slate_lineups). Appended to the scoreboard.
  3. Refit, walk-forward. For each knob below and each held-out week t (from the 5th week on), the knob is fit on
     weeks < t only and scored on week t against the live value on the same rows. Gate 1 (accuracy): >= 5 held-out
     weeks, mean gain > 0, paired t >= 2, better in >= 60% of held-out weeks.
  4. Contest gate (gate 2). A knob that passes gate 1 is re-ranked on the saved live candidate pools
     (backtests/packed/weekly/pool_<wk>_<seed>.pkl.gz, 3 seeds, the builder's k3 + 35% cap selection) against the
     real Play-Action field bars. It must not lose top-1% hits or best-lineup gap to 1st at n 150 or at the t3x4+8 20.
     Rule from 58 rounds of backtests: a per-player accuracy gain has lost at contest level four times.
  5. Propose. Proposals that pass both gates are written to proposals.json; with --apply the constant is edited in
     place (the workflow then opens a PR with the report as evidence; Alex merges).

Knobs (live values are read from the source, so a merged proposal becomes the next champion automatically):
  ext_sim          props weight in the props/sim blend           jobs/ext_projections.py PROPS_FLAGS --ext-sim
  missing_<POS>    no-market discount on a posted team            jobs/ext_projections.py PROPS_FLAGS --ext-missing
  calib_<POS>      props raw -> DK points line (a + b * raw)      jobs/props.py CALIB
Sim-structure settings (game SDs, correlations, tails) need re-sims and are NOT refit here; the report flags drift
(coverage, bias by position) and the research tracks test them with the lab rules (3+ seeds, 3+ draw sets).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import os
import pickle
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "data" / "learn"
PACKED = REPO / "backtests" / "packed" / "weekly"
POS4 = ("QB", "RB", "WR", "TE")
RB_K, RB_BASE, RB_LO, RB_HI = 0.0115, 22.5, 0.85, 1.15
ALIAS = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
FIELDS = ["season", "week", "site_player_id", "player_name", "position", "team", "salary", "status", "game_id",
          "props_mean", "props_raw", "props_odds", "sim_mean", "p10", "p90", "actual", "played", "implied", "own"]

# gate settings
MIN_TRAIN, MIN_HOLD, T_MIN, WIN_MIN = 4, 5, 2.0, 0.60
RELEVANT = 4.0           # a player counts in the accuracy metrics if any arm or input projects him >= 4 DK points


# ------------------------------------------------------------------ live constants (read from the source)
def live_params(repo=REPO):
    src = (repo / "jobs" / "ext_projections.py").read_text()
    flags = re.search(r'^PROPS_FLAGS = "(.*)"', src, re.M).group(1)
    w = float(re.search(r"--ext-sim ([0-9.]+)", flags).group(1))
    miss = dict((k, float(v)) for k, v in re.findall(r"([A-Z]+)=([0-9.]+)", re.search(r"--ext-missing (\S+)", flags).group(1)))
    psrc = (repo / "jobs" / "props.py").read_text()
    cal = {k: (float(a), float(b)) for k, a, b in
           re.findall(r'"([A-Z]+)": \((-?[0-9.]+), (-?[0-9.]+)\)', re.search(r"^CALIB = \{(.*)\}", psrc, re.M).group(1))}
    return {"ext_sim": w, "missing": miss, "calib": cal}


# ------------------------------------------------------------------ dataset
def _f(v):
    return None if v in (None, "") else float(v)


def read_dataset(path):
    rows = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh, delimiter="|"):
            rows.append(r)
    return rows


def write_dataset(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, delimiter="|", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in FIELDS})


def fetch_dataset(min_season=2026):
    """As-of-lock player-week rows from Supabase (needs SUPABASE_URL + a key), and {YYYYWW: sim matrix meta}."""
    sys.path.insert(0, str(REPO / "jobs"))
    from common import fetch_all, get_client
    c = get_client()
    slates = [s for s in fetch_all(c.table("slates").select("slate_id,season,week,slate_key,game_ids,results_meta,sim_meta")
                                   .gte("season", min_season), order="slate_id")
              if re.fullmatch(r"DK-\d{4}-\d{2}-main", s["slate_key"] or "") and s.get("results_meta")]
    out, sims = [], {}
    for s in sorted(slates, key=lambda s: (s["season"], s["week"])):
        sid, season, week = s["slate_id"], s["season"], s["week"]
        games = fetch_all(c.table("games").select("game_id,gameday,gametime,home_team,away_team,spread_line,total_line")
                          .eq("season", season).eq("week", week), order="game_id")
        ids = set(s.get("game_ids") or [])
        lock = None
        for g in games:
            if ids and g["game_id"] not in ids or not g.get("gameday") or not g.get("gametime"):
                continue
            from zoneinfo import ZoneInfo
            t = dt.datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=ZoneInfo("America/New_York"))
            lock = t if lock is None or t < lock else lock
        if lock is None:
            print(f"  {s['slate_key']}: no kickoff time, skipped")
            continue
        lo, hi = (lock - dt.timedelta(hours=36)).isoformat(), lock.isoformat()
        cur = fetch_all(c.table("slate_projections").select("site_player_id,method,mean,components,updated_at")
                        .eq("slate_id", sid).in_("method", ["props", "sim"]).lte("updated_at", hi), order=["site_player_id", "method"])
        hist = fetch_all(c.table("slate_projections_history").select("hist_id,site_player_id,method,mean,components,updated_at")
                         .eq("slate_id", sid).in_("method", ["props", "sim"]).lte("updated_at", hi).gt("updated_at", lo), order="hist_id")
        asof = {}
        for r in cur + hist:
            k = (r["site_player_id"], r["method"])
            if k not in asof or r["updated_at"] > asof[k]["updated_at"]:
                asof[k] = r
        imp = {}
        for g in games:
            if g.get("spread_line") is None or g.get("total_line") is None:
                continue
            t, sp = float(g["total_line"]), float(g["spread_line"])
            imp[g["home_team"]], imp[g["away_team"]] = t / 2 + sp / 2, t / 2 - sp / 2
        sal = fetch_all(c.table("slate_salaries").select("site_player_id,player_name,position,team,salary,status,game_id")
                        .eq("slate_id", sid), order="site_player_id")
        res = {r["site_player_id"]: r for r in fetch_all(c.table("slate_results").select(
            "site_player_id,proj_p10,proj_p90,actual,played,own_actual").eq("slate_id", sid), order="site_player_id")}
        n0 = len(out)
        for p in sal:
            i = p["site_player_id"]
            pr, sm, rr = asof.get((i, "props")), asof.get((i, "sim")), res.get(i, {})
            if pr is None and sm is None:
                continue
            comp = (pr or {}).get("components") or {}
            out.append(dict(season=season, week=week, site_player_id=i, player_name=p["player_name"], position=p["position"],
                            team=p["team"], salary=p["salary"], status=p.get("status") or "", game_id=p.get("game_id") or "",
                            props_mean=pr and pr["mean"], props_raw=comp.get("raw"), props_odds=int("odds" in (comp.get("src") or [])) if pr else None,
                            sim_mean=sm and sm["mean"], p10=rr.get("proj_p10"), p90=rr.get("proj_p90"), actual=rr.get("actual"),
                            played=None if rr.get("played") is None else int(rr["played"]), implied=imp.get(ALIAS.get(p["team"], p["team"])),
                            own=rr.get("own_actual")))
        sm = s.get("sim_meta") or {}
        run_at = sm.get("run_at")
        sims[str(season * 100 + week)] = dict(url=sm.get("url"), run_at=run_at, lock=lock.isoformat(),
                                              pre_lock=bool(run_at and dt.datetime.fromisoformat(run_at) <= lock))
        print(f"  {s['slate_key']}: lock {lock:%Y-%m-%d %H:%M} ET, {len(out) - n0} player rows")
    return [{k: ("" if v is None else str(v)) for k, v in r.items()} for r in out], sims


def fetch_lineups(min_season=2026):
    """Per-week summary of our scored GPP lineups (slate_lineups source claude / contest gpp)."""
    sys.path.insert(0, str(REPO / "jobs"))
    from common import fetch_all, get_client
    c = get_client()
    out = {}
    for s in fetch_all(c.table("slates").select("slate_id,season,week,slate_key").gte("season", min_season), order="slate_id"):
        if not re.fullmatch(r"DK-\d{4}-\d{2}-main", s["slate_key"] or ""):
            continue
        L = fetch_all(c.table("slate_lineups").select("idx,actual,contest_pct,real_rank,real_prize")
                      .eq("slate_id", s["slate_id"]).eq("source", "claude").eq("contest", "gpp"), order="idx")
        L = [l for l in L if l.get("actual") is not None]
        if not L:
            continue
        pts = [float(l["actual"]) for l in L]
        cp = [float(l["contest_pct"]) for l in L if l.get("contest_pct") is not None]
        out[f"{s['season']}-{s['week']:02d}"] = dict(n=len(L), avg=round(float(np.mean(pts)), 2), best=round(max(pts), 2),
                                                    best_pct=round(max(cp), 4) if cp else None,
                                                    top1=sum(1 for v in cp if v >= 0.99) if cp else None,
                                                    real_prize=round(sum(float(l["real_prize"] or 0) for l in L), 2))
    return out


# ------------------------------------------------------------------ arrays
class Data:
    """Column arrays of the dataset (numpy), one entry per player-week."""

    def __init__(self, rows):
        rows = [r for r in rows if r.get("actual") not in (None, "")]
        self.n = len(rows)
        g = lambda k: [r.get(k) for r in rows]
        self.season = np.array([int(v) for v in g("season")])
        self.week = np.array([int(v) for v in g("week")])
        self.wk = self.season * 100 + self.week
        self.pos = np.array(g("position"))
        self.team = np.array(g("team"))
        self.game = np.array([v or t for v, t in zip(g("game_id"), g("team"))])
        self.pid = np.array(g("site_player_id"))
        self.salary = np.array([_f(v) or 0.0 for v in g("salary")])
        nan = lambda k: np.array([np.nan if _f(v) is None else _f(v) for v in g(k)])
        self.props, self.raw, self.sim = nan("props_mean"), nan("props_raw"), nan("sim_mean")
        self.p10, self.p90, self.actual, self.implied = nan("p10"), nan("p90"), nan("actual"), nan("implied")
        self.played = np.array([v == "1" for v in g("played")])
        self.has_props = ~np.isnan(self.props)
        self.sim0 = np.nan_to_num(self.sim)
        # posted team: its QB plus >= 3 others have a props projection (build_lineups.apply_missing, min_team 4)
        self.posted = np.zeros(self.n, bool)
        for w in np.unique(self.wk):
            m = self.wk == w
            for t in np.unique(self.team[m]):
                mt = m & (self.team == t) & np.isin(self.pos, POS4)
                if (mt & self.has_props).sum() >= 4 and (mt & self.has_props & (self.pos == "QB")).any():
                    self.posted |= mt
        it = np.where(np.isnan(self.implied), RB_BASE, self.implied)
        self.rbf = np.where(self.pos == "RB", np.clip(1 + RB_K * (it - RB_BASE), RB_LO, RB_HI), 1.0)

    def weeks(self):
        return sorted(np.unique(self.wk).tolist())


def props_cal(d, calib, live_calib):
    """Props mean under another CALIB: shift by the change in a + b * raw (keeps qb_gap and other post-CALIB terms)."""
    out = d.props.copy()
    for pos, (a, b) in calib.items():
        a0, b0 = live_calib.get(pos, (0.0, 1.0))
        m = d.has_props & (d.pos == pos) & ~np.isnan(d.raw)
        out[m] = np.maximum(0.0, d.props[m] + (a + b * d.raw[m]) - np.maximum(0.0, a0 + b0 * d.raw[m]))
    return out


def final_proj(d, P, live):
    """The Sunday 'props' setup, rebuilt from stored inputs: build_lineups.apply_ext then apply_missing."""
    props = props_cal(d, P["calib"], live["calib"]) if P["calib"] != live["calib"] else d.props
    ext = np.nan_to_num(props) * d.rbf
    w = P["ext_sim"]
    f = d.sim0.copy()
    m = d.has_props & (d.sim0 > 0.3)
    f[m] = np.where(ext[m] > 0, (1 - w) * d.sim0[m] + w * ext[m], 0.0)
    for pos, fac in P["missing"].items():
        mm = d.posted & ~d.has_props & (d.pos == pos) & (d.sim0 >= 1.0)
        f[mm] = d.sim0[mm] * fac
    return f


# ------------------------------------------------------------------ metrics
def _rank(x):
    o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x))
    r[o] = np.arange(len(x))
    # average ties
    xs = x[o]
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j + 1] == xs[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j) / 2
        i = j + 1
    return r


def corr(a, b):
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def wg_spearman(proj, act, game):
    """Within-game Spearman, averaged over games weighted by players."""
    num = den = 0.0
    for g in np.unique(game):
        m = game == g
        if m.sum() < 4:
            continue
        r = corr(_rank(proj[m]), _rank(act[m]))
        if not np.isnan(r):
            num += r * m.sum()
            den += m.sum()
    return num / den if den else np.nan


def week_metrics(d, proj, mask):
    p, a = proj[mask], d.actual[mask]
    return dict(n=int(mask.sum()), wg=wg_spearman(p, a, d.game[mask]), r=corr(p, a),
                mae=float(np.mean(np.abs(p - a))), bias=float(np.mean(p - a)))


def relevant_mask(d, projs):
    m = np.zeros(d.n, bool)
    for p in projs:
        m |= np.nan_to_num(p) >= RELEVANT
    return m & np.isin(d.pos, POS4 + ("DST",))


# ------------------------------------------------------------------ knobs
GRID_W = [float(round(x, 2)) for x in np.arange(0.50, 1.001, 0.05)]
GRID_MISS = [float(round(x, 2)) for x in np.arange(0.0, 1.001, 0.05)]


def knob_specs(live):
    """name -> (objective, candidate generator(train weeks) -> params). Objective: 'wg' (higher) or 'mae' (lower)."""
    specs = {}
    specs["ext_sim"] = ("wg", lambda d, tr, ev: _grid(d, tr, ev, live, [dict(live, ext_sim=w) for w in GRID_W]))
    for pos in live["missing"]:
        specs[f"missing_{pos}"] = ("wg", lambda d, tr, ev, pos=pos: _grid(
            d, tr, ev, live, [dict(live, missing=dict(live["missing"], **{pos: v})) for v in GRID_MISS]))
    for pos in live["calib"]:
        specs[f"calib_{pos}"] = ("mae", lambda d, tr, ev, pos=pos: _fit_calib(d, tr, live, pos))
    return specs


def _grid(d, train, ev, live, cands):
    best, best_s = None, None
    for P in cands:
        s = ev(P, train)
        if best_s is None or s > best_s + 1e-12:
            best, best_s = P, s
    return best


def _fit_calib(d, train, live, pos):
    m = np.isin(d.wk, train) & d.has_props & (d.pos == pos) & ~np.isnan(d.raw) & d.played
    if m.sum() < 30:
        return live
    b, a = np.polyfit(d.raw[m], d.actual[m], 1)
    return dict(live, calib=dict(live["calib"], **{pos: (round(float(a), 3), round(float(b), 3))}))


def knob_value(name, P):
    if name == "ext_sim":
        return P["ext_sim"]
    if name.startswith("missing_"):
        return P["missing"][name.split("_")[1]]
    return list(P["calib"][name.split("_")[1]])


def walk_forward(d, live, names=None):
    weeks = d.weeks()
    proj_live = final_proj(d, live, live)
    props_only = np.where(d.has_props, np.nan_to_num(d.props) * d.rbf, d.sim0)
    rel = relevant_mask(d, [proj_live, d.sim0, props_only])
    cache = {}

    def score(P, wks, obj):
        vals = []
        for w in wks:
            key = (json.dumps(P, sort_keys=True), w, obj)
            if key not in cache:
                m = rel & (d.wk == w)
                mt = week_metrics(d, final_proj(d, P, live), m)
                cache[key] = mt["wg"] if obj == "wg" else -mt["mae"]
            vals.append(cache[key])
        return float(np.mean(vals))

    out = {}
    for name, (obj, gen) in knob_specs(live).items():
        if names and name not in names:
            continue
        ev = lambda P, wks, obj=obj: score(P, wks, obj)
        held = []
        for i, t in enumerate(weeks):
            if i < MIN_TRAIN:
                continue
            P = gen(d, weeks[:i], ev)
            held.append(dict(week=t, value=knob_value(name, P), gain=score(P, [t], obj) - score(live, [t], obj)))
        P_all = gen(d, weeks, ev)
        g = np.array([h["gain"] for h in held])
        n = len(g)
        t_stat = float(g.mean() / (g.std(ddof=1) / math.sqrt(n))) if n >= 2 and g.std(ddof=1) > 0 else 0.0
        win = float((g > 0).mean()) if n else 0.0
        changed = knob_value(name, P_all) != knob_value(name, live)
        passed = bool(changed and n >= MIN_HOLD and g.mean() > 0 and t_stat >= T_MIN and win >= WIN_MIN)
        out[name] = dict(objective=obj, live=knob_value(name, live), fit_all=knob_value(name, P_all), params=P_all,
                         held_weeks=n, mean_gain=round(float(g.mean()), 5) if n else None, t=round(t_stat, 2),
                         win_rate=round(win, 2), gate1=passed, held=held)
    return out


# ------------------------------------------------------------------ contest gate (saved live pools x real field bars)
def _select(cands, score, N, cap=0.35):
    capn, used, kept = math.ceil(cap * N), {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N:
            break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]:
                used[i] = used.get(i, 0) + 1
    return kept


def bars_from_standings(path):
    """1st place and the top-1% line of a DraftKings contest-standings export (.csv or .csv.gz)."""
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8-sig", newline="") as fh:
        pts = sorted((float(r["Points"]) for r in csv.DictReader(fh) if r.get("Points") not in (None, "")), reverse=True)
    if len(pts) < 100:
        return None
    return dict(entries=len(pts), first=pts[0], top1=pts[int(len(pts) * .01)], source=Path(path).name)


def standings_for(key, repo=REPO):
    """The main-slate Play-Action standings for a slate key, wherever a thread committed it."""
    pats = [repo / "data" / "ownership", repo / "backtests" / "fields"]
    hits = []
    for d in pats:
        hits += sorted(d.glob(f"{key}_playaction_standings*.csv*")) + sorted(d.glob(f"{key}_*standings*.csv*"))
    return hits[0] if hits else None


def load_matrix_url(url):
    import urllib.request
    raw = urllib.request.urlopen(url, timeout=120).read()
    data = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    return {str(pid): np.asarray(sc, float) for pid, sc in zip(data["players"], data["scores"])}


def gate_weeks(d, packed=PACKED, seeds=(7, 11, 13), sims=None, repo=REPO):
    """Every week the contest gate can use, as dicts {week, wk, bars, M0, act, pools: [candidate lists]}.
    Source 1: the saved live candidate pools (backtests/packed/weekly, 3 seeds) + bars.json.
    Source 2 (weeks after those, grows on its own): the Sunday watch pool (data/pools/<key>.json, 1,000 lineups)
    + the pre-lock sim matrix (slates.sim_meta, run_at <= lock) + the real standings once a thread commits them."""
    out = {}
    bars_p = packed / "bars.json"
    bars = {int(k): v for k, v in json.load(open(bars_p)).items()} if bars_p.exists() else {}
    for W in sorted(bars):
        p0 = packed / f"pool_{W}_{seeds[0]}.pkl.gz"
        if not p0.exists():
            continue
        b0 = pickle.load(gzip.open(p0))                   # the board (players + blended sim matrix) is saved with the first seed
        if "matrix" not in b0:
            continue
        pools = []
        for s in seeds:
            p = packed / f"pool_{W}_{s}.pkl.gz"
            if p.exists():
                pools.append((b0 if s == seeds[0] else pickle.load(gzip.open(p)))["cands"])
        wk = 2026 * 100 + W
        out[wk] = dict(week=W, wk=wk, source="packed", bars=bars[W], M0={str(k): v for k, v in b0["matrix"].items()},
                       act={str(i): (pl.get("act") or 0.0) for i, pl in b0["players"].items()}, pools=pools)
    for wk in d.weeks():
        if wk in out or not sims or str(wk) not in sims:
            continue
        season, W = divmod(wk, 100)
        key = f"DK-{season}-{W:02d}-main"
        pool_p, st = repo / "data" / "pools" / f"{key}.json", standings_for(key, repo)
        meta = sims[str(wk)]
        if not pool_p.exists() or st is None or not meta.get("url") or not meta.get("pre_lock"):
            continue
        try:
            br, M0 = bars_from_standings(st), load_matrix_url(meta["url"])
        except Exception as e:
            print(f"  (gate week {key} skipped: {e})")
            continue
        if not br:
            continue
        m = d.wk == wk
        act = dict(zip(d.pid[m].tolist(), d.actual[m].tolist()))
        pool = json.load(open(pool_p))
        out[wk] = dict(week=W, wk=wk, source="watch_pool", bars=br, M0=M0, act=act, pools=[[l["ids"] for l in pool["lineups"]]])
    return [out[k] for k in sorted(out)]


def contest_gate(d, P, live, weeks_in=None, **kw):
    """Re-rank the saved candidate pools with P's projections vs the live ones (each player's draws rescaled to the
    arm's mean, so correlations are kept), select like the builder (k3, 35% cap) and score against the real field.
    Returns per-week paired results and a non-inferiority verdict on the big-hit measures."""
    gw = weeks_in if weeks_in is not None else gate_weeks(d, **kw)
    f_live, f_new = final_proj(d, live, live), final_proj(d, P, live)
    weeks = []
    for g in gw:
        m = d.wk == g["wk"]
        if not m.any():
            continue
        tgt = {"live": dict(zip(d.pid[m].tolist(), f_live[m])), "new": dict(zip(d.pid[m].tolist(), f_new[m]))}
        M0, act, bars = g["M0"], g["act"], g["bars"]
        Ms = {}
        for arm in ("live", "new"):
            M = {}
            for i, v in M0.items():
                mu = float(np.mean(v))
                M[i] = v * (tgt[arm].get(i, mu) / mu) if mu > 0.1 else v
            Ms[arm] = M
        res = {"live": [], "new": []}
        for cands in g["pools"]:
            L = [tuple(str(i) for i in c) for c in cands if len(c) == 9 and all(str(i) in M0 for i in c)]
            if not L:
                continue
            A = np.array([sum(act.get(i, 0.0) or 0.0 for i in c) for c in L])
            for arm in ("live", "new"):
                T = np.stack([sum(Ms[arm][i] for i in c) for c in L], 1)
                k3 = T.mean(0) + 3 * T.std(0)
                r = {}
                for N in (150, 50):
                    ka = A[_select(L, k3, N)]
                    r[N] = ka
                    if N == 50:
                        r[20] = np.r_[np.repeat(ka[:3], 4), ka[3:11]]
                res[arm].append({N: dict(top1=int((v >= bars["top1"]).sum()), gap=float(bars["first"] - v.max()),
                                         mean=float(v.mean())) for N, v in r.items() if len(v)})
        if not res["live"]:
            continue
        agg = lambda arm, N, k: float(np.mean([x[N][k] for x in res[arm]]))
        weeks.append({"week": g["wk"], "source": g["source"], "pools": len(res["live"]),
                      **{f"{k}_n{N}_{arm}": round(agg(arm, N, k), 3) for arm in ("live", "new") for N in (150, 20) for k in ("top1", "gap", "mean")}})
    if len(weeks) < 4:
        return dict(ok=None, note=f"only {len(weeks)} pool weeks", weeks=weeks)
    summ, ok = {}, True
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else 0.0
    for N in (150, 20):
        dtop = np.array([w[f"top1_n{N}_new"] - w[f"top1_n{N}_live"] for w in weeks])
        dgap = np.array([w[f"gap_n{N}_live"] - w[f"gap_n{N}_new"] for w in weeks])     # + = closer to 1st
        summ[N] = dict(top1_diff=round(float(dtop.mean()), 3), top1_se=round(se(dtop), 3),
                       gap_gain=round(float(dgap.mean()), 2), gap_se=round(se(dgap), 2))
        # non-inferiority: neither big-hit measure may fall by more than one standard error
        if dtop.mean() < -se(dtop) or dgap.mean() < -se(dgap):
            ok = False
    return dict(ok=ok, summary=summ, weeks=weeks)


# ------------------------------------------------------------------ grading + report
def grade(d, live, lineups=None):
    proj_live = final_proj(d, live, live)
    props_only = np.where(d.has_props, np.nan_to_num(d.props) * d.rbf, d.sim0)
    rel = relevant_mask(d, [proj_live, d.sim0, props_only])
    weeks = {}
    for w in d.weeks():
        m = rel & (d.wk == w)
        row = {"live": week_metrics(d, proj_live, m), "sim": week_metrics(d, d.sim0, m), "props_only": week_metrics(d, props_only, m)}
        bypos = {}
        for pos in POS4 + ("DST",):
            mp = m & (d.pos == pos)
            if mp.sum() >= 5:
                bypos[pos] = {k: round(v, 3) for k, v in week_metrics(d, proj_live, mp).items() if k in ("n", "bias", "mae")}
        row["by_pos"] = bypos
        mc = m & d.played & ~np.isnan(d.p10) & ~np.isnan(d.p90)
        row["coverage"] = dict(n=int(mc.sum()), below_p10=round(float((d.actual[mc] < d.p10[mc]).mean()), 3) if mc.any() else None,
                               above_p90=round(float((d.actual[mc] > d.p90[mc]).mean()), 3) if mc.any() else None)
        key = f"{w // 100}-{w % 100:02d}"
        if lineups and key in lineups:
            row["lineups"] = lineups[key]
        weeks[key] = _round(row)
    return weeks


def pos_board(d, live):
    """Q589 (info only): projection error by position for the live blend, the raw sim and props-only, each week and over the
    trailing 4 weeks: Spearman, within-game Spearman (blank where too few players per game), MAE, bias (proj - actual), and top-5 hit (share of the 5 highest-projected at the
    position who finish top 5 at it). All three arms are scored on the same rows (the accuracy metrics' relevant set)."""
    arms = {"live": final_proj(d, live, live), "sim": d.sim0, "props_only": np.where(d.has_props, np.nan_to_num(d.props) * d.rbf, d.sim0)}
    rel = relevant_mask(d, list(arms.values())); ws = sorted(d.weeks()); out = []
    def one(p, m):
        a = d.actual[m]; q = p[m]; t5 = set(np.argsort(-q)[:5]); a5 = set(np.argsort(-a)[:5])
        rk = lambda v: np.argsort(np.argsort(v)).astype(float)
        return dict(n=int(m.sum()), spearman=corr(rk(q), rk(a)), wg=wg_spearman(q, a, d.game[m]), mae=float(np.mean(np.abs(q - a))), bias=float(np.mean(q - a)), top5_hit=len(t5 & a5) / 5)
    for i, w in enumerate(ws):
        for pos in POS4 + ("DST",):
            for arm, p in arms.items():
                m = rel & (d.wk == w) & (d.pos == pos)
                if m.sum() >= 5:
                    out.append(dict(view="week", week=f"{w // 100}-{w % 100:02d}", pos=pos, arm=arm, **one(p, m)))
                r4 = [one(p, rel & (d.wk == x) & (d.pos == pos)) for x in ws[max(0, i - 3):i + 1] if (rel & (d.wk == x) & (d.pos == pos)).sum() >= 5]
                if r4:
                    out.append(dict(view="r4", week=f"{w // 100}-{w % 100:02d}", pos=pos, arm=arm, n=sum(r["n"] for r in r4),
                                    **{k: float(np.nanmean([r[k] for r in r4])) for k in ("spearman", "wg", "mae", "bias", "top5_hit")}))
    return out


def drift_flags(weeks, last=4):
    """Plain-language flags on the last `last` weeks: sim coverage outside its binomial 95% band, position bias."""
    ks = sorted(weeks)[-last:]
    flags = []
    n = sum(weeks[k]["coverage"]["n"] for k in ks)
    if n:
        for side, nominal in (("below_p10", .10), ("above_p90", .10)):
            obs = sum(weeks[k]["coverage"][side] * weeks[k]["coverage"]["n"] for k in ks) / n
            band = 1.96 * math.sqrt(nominal * (1 - nominal) / n)
            if abs(obs - nominal) > band:
                flags.append(f"sim {side.replace('_', ' ')}: {obs:.3f} over the last {len(ks)} weeks (nominal .10, band +/-{band:.3f}, n {n})")
    for pos in POS4:
        bs = [weeks[k]["by_pos"][pos]["bias"] for k in ks if pos in weeks[k]["by_pos"]]
        if len(bs) >= 3:
            mu, se = float(np.mean(bs)), float(np.std(bs, ddof=1) / math.sqrt(len(bs)))
            if se > 0 and abs(mu) > 2 * se and abs(mu) > 0.5:
                flags.append(f"live {pos} bias {mu:+.2f} pts/player over the last {len(bs)} weeks (se {se:.2f})")
    return flags


def _round(x):
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_round(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if np.isnan(x) else round(float(x), 4)
    if isinstance(x, np.integer):
        return int(x)
    return x


def report_md(live, weeks, fits, gates, flags, proposals, chs=(), gw=()):
    ks = sorted(weeks)
    L = [f"# Learning loop report ({dt.date.today().isoformat()})", "",
         f"Weeks graded: {ks[0]} to {ks[-1]} ({len(ks)}). Champion = today's live constants "
         f"(props weight {live['ext_sim']}, no-market discounts {live['missing']}).", "",
         "## Projection scoreboard (within-game Spearman, relevant players)", "",
         "| Week | Live | Raw sim | Props only | Live MAE | Live bias | Sim below p10 | Sim above p90 | GPP best pts | GPP top-1% |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k in ks:
        w = weeks[k]
        lu = w.get("lineups") or {}
        L.append(f"| {k} | {w['live']['wg']:.3f} | {w['sim']['wg']:.3f} | {w['props_only']['wg']:.3f} | {w['live']['mae']:.2f} | "
                 f"{w['live']['bias']:+.2f} | {w['coverage']['below_p10'] if w['coverage']['below_p10'] is not None else '-'} | "
                 f"{w['coverage']['above_p90'] if w['coverage']['above_p90'] is not None else '-'} | {lu.get('best', '-')} | {lu.get('top1', '-')} |")
    mean = lambda arm: np.mean([weeks[k][arm]["wg"] for k in ks if weeks[k][arm]["wg"] is not None])
    L += ["", f"Season mean: live {mean('live'):.3f}, raw sim {mean('sim'):.3f}, props only {mean('props_only'):.3f}.", "",
          "## Knob refits (walk-forward: fit on earlier weeks only, scored on the next week)", "",
          "| Knob | Live | Fit on all weeks | Held-out weeks | Mean gain | t | Better in | Accuracy gate | Contest gate |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, f in fits.items():
        g = gates.get(name)
        gtxt = "-" if g is None else ("pass" if g.get("ok") else ("n/a: " + g.get("note", "")) if g.get("ok") is None else "fail")
        L.append(f"| {name} | {f['live']} | {f['fit_all']} | {f['held_weeks']} | {f['mean_gain']} | {f['t']} | "
                 f"{f['win_rate']:.0%} | {'pass' if f['gate1'] else 'no'} | {gtxt} |")
    L += ["", "Gain is within-game Spearman for weights and discounts, minus MAE for the CALIB lines. "
          f"Accuracy gate: >= {MIN_HOLD} held-out weeks, mean gain > 0, t >= {T_MIN}, better in >= {WIN_MIN:.0%}. "
          "Contest gate: re-rank the saved live pools (3 seeds) and do not lose top-1% hits or best-lineup gap to 1st "
          "by more than one standard error at n 150 or at the t3x4+8 20."]
    for name, g in gates.items():
        if g.get("summary"):
            L += ["", f"Contest gate detail, {name}: " + "; ".join(
                f"n{N}: top-1% hits {s['top1_diff']:+.2f} (se {s['top1_se']}), gap to 1st {s['gap_gain']:+.2f} pts (se {s['gap_se']})"
                for N, s in g["summary"].items())]
    L += ["", f"Contest gate weeks available: {', '.join(str(g['wk']) for g in gw) or 'none'}."]
    L += ["", "## Challengers (forward tests registered in data/learn/challengers.json)", ""]
    if chs:
        L += ["| Challenger | From week | Forward weeks | Mean gain | t | Status |", "|---|---|---|---|---|---|"]
        L += [f"| {c['name']} | {c['from_week']} | {c['forward_weeks']} | {c['mean_gain']} | {c['t']} | {c['status']} |" for c in chs]
    else:
        L += ["- none registered"]
    L += ["", "## Drift flags (last 4 weeks)", ""] + ([f"- {f}" for f in flags] or ["- none"])
    L += ["", "## Proposals", ""] + ([f"- {p['knob']}: {p['live']} -> {p['new']} ({p['source']})" for p in proposals] or
                                     ["- none this week: no knob beat the live setting out of sample on both gates."])
    L += ["", "Sim-structure settings (game SDs, correlations, tails, ranking key) are tested by the research tracks "
          "with re-sims (3+ seeds, 3+ draw sets, as-of data), not refit here."]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ apply
def apply_proposal(p, repo=REPO):
    knob, new = p["knob"], p["new"]
    if knob == "ext_sim" or knob.startswith("missing_"):
        f = repo / "jobs" / "ext_projections.py"
        s = f.read_text()
        line = re.search(r'^PROPS_FLAGS = ".*"$', s, re.M).group(0)
        if knob == "ext_sim":
            nl = re.sub(r"--ext-sim [0-9.]+", f"--ext-sim {new:g}", line)
        else:
            pos = knob.split("_")[1]
            nl = re.sub(rf"(?<=[ ,]){pos}=[0-9.]+", f"{pos}={new:g}", line)
        f.write_text(s.replace(line, nl))
    elif knob.startswith("calib_"):
        pos = knob.split("_")[1]
        f = repo / "jobs" / "props.py"
        s = f.read_text()
        line = re.search(r"^CALIB = \{.*\}$", s, re.M).group(0)
        nl = re.sub(rf'"{pos}": \(-?[0-9.]+, -?[0-9.]+\)', f'"{pos}": ({new[0]:g}, {new[1]:g})', line)
        f.write_text(s.replace(line, nl))


# ------------------------------------------------------------------ challengers (forward tests the research tracks register)
def merge_params(live, over):
    P = json.loads(json.dumps(live))
    for k, v in (over or {}).items():
        if isinstance(v, dict):
            P[k] = dict(P[k], **{kk: (tuple(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()})
        else:
            P[k] = v
    P["calib"] = {k: tuple(v) for k, v in P["calib"].items()}
    return P


def score_challengers(d, live, challengers, gw):
    """Each challenger is scored only on weeks on or after its from_week (YYYYWW), so nothing it was tuned on counts.
    Same two gates as a refit: accuracy (paired over forward weeks) and the contest gate on forward weeks."""
    out = []
    proj_live = final_proj(d, live, live)
    for ch in challengers:
        P = merge_params(live, ch.get("params"))
        f = final_proj(d, P, live)
        rel = relevant_mask(d, [proj_live, f, d.sim0])
        fwd = [w for w in d.weeks() if w >= int(ch.get("from_week", 0))]
        gains = []
        for w in fwd:
            m = rel & (d.wk == w)
            a, b = week_metrics(d, f, m), week_metrics(d, proj_live, m)
            gains.append(a["wg"] - b["wg"])
        g = np.array(gains)
        n = len(g)
        t_stat = float(g.mean() / (g.std(ddof=1) / math.sqrt(n))) if n >= 2 and g.std(ddof=1) > 0 else 0.0
        gate1 = bool(n >= MIN_HOLD and g.mean() > 0 and t_stat >= T_MIN and (g > 0).mean() >= WIN_MIN)
        cg = contest_gate(d, P, live, weeks_in=[x for x in gw if x["wk"] >= int(ch.get("from_week", 0))]) if gate1 else None
        status = (f"collecting ({n}/{MIN_HOLD} forward weeks)" if n < MIN_HOLD else
                  "ready" if gate1 and cg and cg.get("ok") else "behind live" if g.mean() <= 0 else "not significant yet")
        out.append(dict(name=ch["name"], why=ch.get("why", ""), from_week=ch.get("from_week"), params=ch.get("params"),
                        forward_weeks=n, mean_gain=round(float(g.mean()), 5) if n else None, t=round(t_stat, 2),
                        gate1=gate1, contest=cg and cg.get("summary"), status=status))
    return out


def challenger_changes(live, ch):
    """Proposal rows (knob, live, new) for a challenger's overrides."""
    P = merge_params(live, ch["params"])
    rows = []
    if P["ext_sim"] != live["ext_sim"]:
        rows.append(("ext_sim", live["ext_sim"], P["ext_sim"]))
    for pos, v in P["missing"].items():
        if v != live["missing"].get(pos):
            rows.append((f"missing_{pos}", live["missing"].get(pos), v))
    for pos, v in P["calib"].items():
        if tuple(v) != tuple(live["calib"].get(pos, ())):
            rows.append((f"calib_{pos}", list(live["calib"].get(pos, ())), list(v)))
    return rows


# ------------------------------------------------------------------ main
def run(rows, lineups=None, sims=None, challengers=None, out=OUT, apply=False, contest=True, repo=REPO):
    live = live_params(repo)
    d = Data(rows)
    weeks = grade(d, live, lineups)
    fits = walk_forward(d, live)
    gw = gate_weeks(d, sims=sims, repo=repo) if contest else []
    gates = {name: contest_gate(d, f["params"], live, weeks_in=gw) for name, f in fits.items() if f["gate1"] and contest}
    proposals = [dict(knob=n, live=f["live"], new=f["fit_all"], source="refit",
                      evidence=dict(held=f["held"], t=f["t"], gain=f["mean_gain"]), contest=gates[n].get("summary"))
                 for n, f in fits.items() if f["gate1"] and gates.get(n, {}).get("ok")]
    chs = score_challengers(d, live, challengers or [], gw) if contest else []
    for c, ch in zip(chs, challengers or []):
        if c["status"] == "ready":
            proposals += [dict(knob=k, live=lv, new=nv, source=f"challenger {c['name']}",
                               evidence=dict(forward_weeks=c["forward_weeks"], t=c["t"], gain=c["mean_gain"]), contest=c["contest"])
                          for k, lv, nv in challenger_changes(live, ch) if k not in {p["knob"] for p in proposals}]
    flags = drift_flags(weeks)
    out.mkdir(parents=True, exist_ok=True)
    board = dict(built_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), live=live, weeks=weeks,
                 fits={k: {kk: vv for kk, vv in v.items() if kk != "params"} for k, v in fits.items()},
                 contest_gate_weeks=[dict(week=g["wk"], source=g["source"], pools=len(g["pools"])) for g in gw],
                 contest_gates=gates, challengers=chs, flags=flags)
    (out / "scoreboard.json").write_text(json.dumps(_round(board), indent=1))
    (out / "proposals.json").write_text(json.dumps(_round(proposals), indent=1))
    md = report_md(live, weeks, fits, gates, flags, proposals, chs, gw)
    (out / "report.md").write_text(md)
    pb = pos_board(d, live)
    if pb:
        cols = list(pb[0].keys())
        with open(out / "proj_error_by_pos.csv", "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=cols); wr.writeheader()
            wr.writerows({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in pb)
    if apply:
        for p in proposals:
            apply_proposal(p, repo)
    return board, proposals, md


def main(argv=None):
    ap = argparse.ArgumentParser(description="Weekly learning loop: grade, refit on held-out weeks, propose.")
    ap.add_argument("--from-file", help="read a saved dataset (.psv) instead of Supabase (sims.json beside it is used if present)")
    ap.add_argument("--out-dir", default=str(OUT))
    ap.add_argument("--challengers", default=str(OUT / "challengers.json"))
    ap.add_argument("--apply", action="store_true", help="edit the source constants for proposals that passed both gates")
    ap.add_argument("--no-contest", action="store_true", help="skip the contest gate (faster; nothing can be proposed)")
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    lineups, sims = None, None
    if a.from_file:
        rows = read_dataset(a.from_file)
        sp = Path(a.from_file).with_name("sims.json")
        sims = json.load(open(sp)) if sp.exists() else None
    else:
        rows, sims = fetch_dataset()
        write_dataset(rows, out / "dataset.psv")
        (out / "sims.json").write_text(json.dumps(sims, indent=1))
        try:
            lineups = fetch_lineups()
        except Exception as e:                          # the scoreboard is still useful without lineup rows
            print(f"  (lineups skipped: {e})")
    chp = Path(a.challengers)
    challengers = json.load(open(chp)).get("challengers", []) if chp.exists() else []
    board, proposals, md = run(rows, lineups, sims, challengers, out=out, apply=a.apply, contest=not a.no_contest)
    print(md)
    print(f"proposals: {len(proposals)}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"proposals={len(proposals)}\n")


if __name__ == "__main__":
    main()

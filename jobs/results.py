"""
Score a completed slate: projection vs actual for every player, calibration of the sim
distribution, and (if a contest standings file was imported) actual ownership.

Runs from the nightly ingest for any slate whose games are all final and not yet scored:
  python jobs/results.py --all
Or one slate (re-score with --force):
  python jobs/results.py --slate-key DK-2026-02-main [--force]

Writes slate_results (one row per player) and slates.results_meta (summary).
Actual points: contest FPTS when imported (exact, incl. DST), else recomputed from
player_game_stats (DST approximated from opponent sacks / INTs / points allowed).
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import math
import urllib.request

import numpy as np

from common import chunked, fetch_all, get_client

RELEVANT = {"QB": 12.0, "RB": 8.0, "WR": 8.0, "TE": 5.0, "DST": 4.0}
PA_TIERS = [(0, 10), (6, 7), (13, 4), (20, 1), (27, 0), (34, -1), (10 ** 9, -4)]
SLOTS_PER_POS = {"QB": 1.0, "RB": 2.4, "WR": 3.4, "TE": 1.2, "DST": 1.0}


def heuristic_ownership(rows, b=1.4, c=0.8, cap=60.0):
    """Same softmax the lineup builder uses (value + projection z-scores within position)."""
    out = {}
    for pos, slots in SLOTS_PER_POS.items():
        pool = [r for r in rows if r["position"] == pos and (r["proj_mean"] or 0) > 0]
        if not pool:
            continue
        val = np.array([r["proj_mean"] / (r["salary"] / 1000) for r in pool])
        pr = np.array([r["proj_mean"] for r in pool])
        z = lambda a: (a - a.mean()) / (a.std() or 1)
        w = np.exp(b * z(val) + c * z(pr))
        for r, wi in zip(pool, w):
            out[r["site_player_id"]] = float(min(cap, 100 * slots * wi / w.sum()))
    return out


def compute_results(slate, sal, best, own, actual, matrix, dst_fn=lambda team: None):
    """Pure scoring step: salaries + chosen projections + ownership + actual box scores -> rows, summary."""
    sid, site = slate["slate_id"], slate["site"]
    pts_col = "dk_points" if site == "DK" else "fd_points"
    rows = []
    for s in sal:
        p = best.get(s["site_player_id"])
        o = own.get(s["site_player_id"])
        if s["position"] == "DST":
            a, src, played = (o["fpts"], "contest", True) if o and o.get("fpts") is not None else (dst_fn(s["team"]), "stats_approx", True)
        else:
            r = actual.get(s["player_id"])
            if o and o.get("fpts") is not None:
                a, src = float(o["fpts"]), "contest"
            elif r:
                a, src = float(r[pts_col] or 0), "stats"
            else:
                a, src = 0.0, "stats"
            played = bool(r and (float(r["attempts"] or 0) + float(r["carries"] or 0) + float(r["targets"] or 0)) > 0)
        if a is None:
            continue
        pit = None
        if matrix is not None and s["site_player_id"] in matrix and played:
            pit = round(float((matrix[s["site_player_id"]] <= a).mean()), 3)
        rows.append({
            "slate_id": sid, "site_player_id": s["site_player_id"], "player_id": s["player_id"],
            "player_name": s["player_name"], "position": s["position"], "team": s["team"], "salary": s["salary"],
            "method": p["method"] if p else None,
            "proj_mean": float(p["mean"]) if p else None, "proj_p10": float(p["floor"]) if p else None,
            "proj_p50": float(p["median"]) if p else None, "proj_p90": float(p["ceiling"]) if p else None,
            "actual": round(a, 2), "actual_source": src, "played": played, "pit": pit,
            "own_actual": float(o["ownership_pct"]) if o else None, "own_heuristic": None,
            "computed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        })
    heur = heuristic_ownership([r for r in rows if r["proj_mean"] is not None])
    for r in rows:
        r["own_heuristic"] = round(heur.get(r["site_player_id"], 0.0), 1)

    scored = [r for r in rows if r["played"] and r["proj_mean"] is not None and r["proj_mean"] >= RELEVANT.get(r["position"], 8)]
    a = np.array([r["actual"] for r in scored]); pm = np.array([r["proj_mean"] for r in scored])
    meta = {"n": int(len(scored)), "scored_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "mae": round(float(np.abs(pm - a).mean()), 2) if len(a) else None,
            "r": round(float(np.corrcoef(pm, a)[0, 1]), 3) if len(a) > 2 else None,
            "bias": round(float((pm - a).mean()), 2) if len(a) else None,
            "coverage": {"p10": round(float(np.mean([r["actual"] <= r["proj_p10"] for r in scored])), 3),
                         "p90": round(float(np.mean([r["actual"] <= r["proj_p90"] for r in scored])), 3)} if len(a) else None,
            "has_ownership": bool(own), "actual_source": "contest" if own else "stats"}
    by_pos = {}
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        rs = [r for r in scored if r["position"] == pos]
        if len(rs) >= 3:
            pa_ = np.array([r["proj_mean"] for r in rs]); aa = np.array([r["actual"] for r in rs])
            by_pos[pos] = {"n": len(rs), "mae": round(float(np.abs(pa_ - aa).mean()), 2), "bias": round(float((pa_ - aa).mean()), 2)}
    meta["by_pos"] = by_pos
    return rows, meta


def method_comparison(rows, by_method):
    """Score every projection source on the same players: sim, baseline, external, and a 50/50
    sim+external blend. Only DFS-relevant players who played, same set for every source."""
    scored = [r for r in rows if r["played"] and r["proj_mean"] is not None and r["proj_mean"] >= RELEVANT.get(r["position"], 8)]
    sources = dict(by_method)
    if "sim" in sources and "external" in sources:
        sources["blend50"] = {k: 0.5 * sources["sim"][k] + 0.5 * sources["external"][k]
                              for k in sources["sim"] if k in sources["external"]
                              and sources["sim"][k] is not None and sources["external"][k] is not None}
    out = {}
    for name, m in sources.items():
        pairs = [(m[r["site_player_id"]], r["actual"]) for r in scored if m.get(r["site_player_id"]) is not None]
        if len(pairs) < 10:
            continue
        p = np.array([x for x, _ in pairs]); a = np.array([y for _, y in pairs])
        out[name] = {"n": len(pairs), "mae": round(float(np.abs(p - a).mean()), 2),
                     "r": round(float(np.corrcoef(p, a)[0, 1]), 3), "bias": round(float((p - a).mean()), 2)}
    return out


def contest_percentile(total, contest_meta):
    """Share of real contest entries this total would have beaten (from the imported standings distribution)."""
    q = (contest_meta or {}).get("quantiles")
    if not q or len(q) < 2:
        return None
    q = np.array(q, dtype=float)
    # quantiles[k] = score at the k-th percentile; invert by interpolation
    if total <= q[0]:
        return 0.0
    if total >= q[-1]:
        return 1.0
    k = int(np.searchsorted(q, total, side="right")) - 1
    lo, hi = q[k], q[min(k + 1, len(q) - 1)]
    frac = 0.0 if hi <= lo else (total - lo) / (hi - lo)
    return round(float(min(1.0, (k + frac) / (len(q) - 1))), 3)


def score_lineups(client, slate, rows, matrix, write=True):
    """Grade every saved lineup for the slate (Claude's Sunday lineups + web exports):
    actual total, percentile within its own sim distribution, and contest finish if a standings file exists."""
    sid = slate["slate_id"]
    lus = fetch_all(client.table("slate_lineups").select("*").eq("slate_id", sid), order=["source", "contest", "idx"])
    if not lus:
        return {}
    actual = {r["site_player_id"]: r["actual"] for r in rows}
    proj = {r["site_player_id"]: r["proj_mean"] or 0 for r in rows}
    cm = slate.get("contest_meta")
    for L in lus:
        ids = L["player_ids"] or []
        tot = round(float(sum(actual.get(i, 0) or 0 for i in ids)), 2)
        L["actual"] = tot
        L["sim_pct"] = None
        if matrix is not None:
            n = len(next(iter(matrix.values())))
            sim = np.zeros(n)
            for i in ids:
                a = matrix.get(i)
                sim += a if a is not None else proj.get(i, 0)
            L["sim_pct"] = round(float((sim <= tot).mean()), 3)
        L["contest_pct"] = contest_percentile(tot, cm)
        L["scored_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    if write:
        for L in lus:
            client.table("slate_lineups").update({k: L[k] for k in ("actual", "sim_pct", "contest_pct", "scored_at")}) \
                .eq("slate_id", sid).eq("source", L["source"]).eq("contest", L["contest"]).eq("idx", L["idx"]).execute()
    summary = {}
    for src in sorted({L["source"] for L in lus}):
        for con in ("cash", "gpp"):
            g = [L for L in lus if L["source"] == src and L["contest"] == con]
            if not g:
                continue
            acts = np.array([L["actual"] for L in g]); projs = np.array([float(L["proj"] or 0) for L in g])
            sp = [L["sim_pct"] for L in g if L["sim_pct"] is not None]
            cp = [L["contest_pct"] for L in g if L["contest_pct"] is not None]
            summary.setdefault(src, {})[con] = {
                "n": len(g), "proj": round(float(projs.mean()), 1), "actual": round(float(acts.mean()), 1),
                "best": round(float(acts.max()), 1), "sim_pct": round(float(np.mean(sp)), 3) if sp else None,
                "contest_pct": round(float(np.mean(cp)), 3) if cp else None,
                "best_contest_pct": round(float(max(cp)), 3) if cp else None,
                "cash_line_hit": (round(float(np.mean([c >= 0.5 for c in cp])), 3) if cp else None),   # share above the field median
            }
    for src, d in summary.items():
        for con, m in d.items():
            print(f"  lineups {src}/{con}: n={m['n']} proj {m['proj']} actual {m['actual']} best {m['best']} sim_pct {m['sim_pct']} contest_pct {m['contest_pct']}")
    return summary


def slate_complete(client, slate):
    """Every game final AND every team's player stats loaded. Final scores can land hours before the box scores;
    scoring in between recorded the late teams' players as 0 (week 14, 2026)."""
    ids = slate.get("game_ids") or []
    if not ids:
        return False
    games = fetch_all(client.table("games").select("game_id,home_team,away_team,home_score,away_score").in_("game_id", ids), order="game_id")
    if len(games) != len(ids) or any(g["home_score"] is None for g in games):
        return False
    teams = {t for g in games for t in (g["home_team"], g["away_team"])}
    missing = sorted(teams - teams_with_stats(client, slate, teams))
    if missing:
        print(f"  {slate['slate_key']}: scores are final but no player stats yet for {', '.join(missing)}; waiting")
    return not missing


def teams_with_stats(client, slate, teams):
    rows = fetch_all(client.table("player_game_stats").select("player_id,team").eq("season", slate["season"])
                     .eq("week", slate["week"]).eq("season_type", "REG").in_("team", sorted(teams)), order="player_id")
    return {r["team"] for r in rows}


def unscored_teams(client, slate):
    """Teams of an already-scored slate with not one played player in slate_results: it was scored too early."""
    rows = fetch_all(client.table("slate_results").select("site_player_id,team,position,played")
                     .eq("slate_id", slate["slate_id"]), order="site_player_id")
    rows = [r for r in rows if r["position"] != "DST"]
    return sorted({r["team"] for r in rows} - {r["team"] for r in rows if r["played"]})


def dst_actual(client, slate, team):
    """Approximate DST points from the opponent's box score (no fumbles / return TDs)."""
    opp_rows = fetch_all(client.table("team_game_stats").select("team,opponent_team,sacks,interceptions")
                         .eq("season", slate["season"]).eq("week", slate["week"]).eq("opponent_team", team), order="team")
    if not opp_rows:
        return None
    opp = opp_rows[0]
    g = fetch_all(client.table("games").select("home_team,away_team,home_score,away_score")
                  .eq("season", slate["season"]).eq("week", slate["week"]).or_(f"home_team.eq.{team},away_team.eq.{team}"), order="game_id")
    if not g or g[0]["home_score"] is None:
        return None
    pa = g[0]["away_score"] if g[0]["home_team"] == team else g[0]["home_score"]
    tier = next(v for upper, v in PA_TIERS if pa <= upper)
    return float(opp["sacks"] or 0) + 2 * float(opp["interceptions"] or 0) + tier


def score_slate(client, slate, write=True):
    sid, site = slate["slate_id"], slate["site"]
    pts_col = "dk_points" if site == "DK" else "fd_points"
    sal = fetch_all(client.table("slate_salaries").select("*").eq("slate_id", sid), order="site_player_id")
    proj = fetch_all(client.table("slate_projections").select("*").eq("slate_id", sid), order=["site_player_id", "method"])
    best, by_method = {}, {}
    proj = [p for p in proj if p["method"] != "props_partial"]   # shadow-only rows (props.py partial markets)
    for p in proj:                                   # prefer sim over baseline for the headline
        by_method.setdefault(p["method"], {})[p["site_player_id"]] = float(p["mean"]) if p["mean"] is not None else None
        cur = best.get(p["site_player_id"])
        if cur is None or (p["method"] == "sim" and cur["method"] != "sim"):
            best[p["site_player_id"]] = p
    own = {r["site_player_id"]: r for r in fetch_all(client.table("slate_ownership").select("*").eq("slate_id", sid), order="site_player_id")}
    pids = [s["player_id"] for s in sal if s["player_id"] and not s["player_id"].startswith("DST_")]
    actual = {}
    for batch in chunked(pids, 200):
        for r in fetch_all(client.table("player_game_stats").select(f"player_id,{pts_col},attempts,carries,targets")
                           .in_("player_id", batch).eq("season", slate["season"]).eq("week", slate["week"]).eq("season_type", "REG"),
                           order="player_id"):
            actual[r["player_id"]] = r

    # sim matrix for PIT
    matrix = load_matrix(slate)

    rows, meta = compute_results(slate, sal, best, own, actual, matrix, dst_fn=lambda team: dst_actual(client, slate, team))
    meta["by_method"] = method_comparison(rows, by_method)
    try:
        meta["lineups"] = score_lineups(client, slate, rows, matrix, write=write)
    except Exception as e:
        print(f"  (lineup scoring failed: {e})")
    print(f"  {slate['slate_key']}: {len(rows)} players, {meta['n']} scored · MAE {meta['mae']} r {meta['r']} bias {meta['bias']} · cov {meta['coverage']}")
    if write:
        for batch in chunked(rows):
            client.table("slate_results").upsert(batch, on_conflict="slate_id,site_player_id").execute()
        client.table("slates").update({"results_meta": meta}).eq("slate_id", sid).execute()
    return rows, meta


def load_matrix(slate):
    url = (slate.get("sim_meta") or {}).get("url")
    if not url:
        return None
    try:
        raw = urllib.request.urlopen(url, timeout=60).read()
        data = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
        return {pid: np.array(sc) for pid, sc in zip(data["players"], data["scores"])}
    except Exception as e:
        print(f"  (sim matrix unavailable: {e})")
        return None


def rescore_lineups(client, slate, write=True):
    """For an already-scored slate: grade any lineups that were recorded after scoring (scored_at null)
    and refresh results_meta.lineups. Lets a late lineup insert or a contest-file import catch up."""
    sid = slate["slate_id"]
    pending = client.table("slate_lineups").select("idx").eq("slate_id", sid).is_("scored_at", "null").limit(1).execute().data
    if not pending:
        return False
    rows = fetch_all(client.table("slate_results").select("site_player_id,actual,proj_mean").eq("slate_id", sid), order="site_player_id")
    if not rows:
        return False
    summary = score_lineups(client, slate, rows, load_matrix(slate), write=write)
    if write:
        meta = dict(slate.get("results_meta") or {})
        meta["lineups"] = summary
        client.table("slates").update({"results_meta": meta}).eq("slate_id", sid).execute()
    print(f"  {slate['slate_key']}: re-graded lineups")
    return True


# ------------------------------------------------------------------ news agents + upset picks (010_news.sql)
def grade_news(client, slate, write=True, regrade=False):
    """Grade the news agents' notes once the slate is scored: was the adjusted projection closer than the sim's?
    regrade=True also redoes notes graded before (the slate was scored again with better actuals)."""
    try:
        q = client.table("news_notes").select("*").eq("slate_id", slate["slate_id"])
        notes = fetch_all(q if regrade else q.is_("graded_at", "null"))
    except Exception as e:
        print(f"  (news_notes unavailable: {e})"); return
    if not notes:
        return
    res = {r["site_player_id"]: r for r in fetch_all(client.table("slate_results").select("site_player_id,actual,proj_mean")
                                                      .eq("slate_id", slate["slate_id"]), order="site_player_id")}
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    helped = graded = 0
    for n in notes:
        upd = {"graded_at": now}
        r = res.get(n["site_player_id"]) if n.get("site_player_id") else None
        if r and r.get("actual") is not None and n["adjustment"] != "note":
            actual = float(r["actual"])
            proj = float(n["proj_at_note"]) if n.get("proj_at_note") is not None else float(r.get("proj_mean") or 0)
            adj = proj
            if n["adjustment"] == "exclude":
                adj = 0.0
            elif n["adjustment"] == "scale" and n.get("value") is not None:
                adj = proj * float(n["value"])
            elif n["adjustment"] == "set" and n.get("value") is not None:
                adj = float(n["value"])
            upd.update({"actual": actual, "proj_err": round(abs(proj - actual), 2), "adj_err": round(abs(adj - actual), 2),
                        "helped": abs(adj - actual) < abs(proj - actual)})
            graded += 1; helped += int(upd["helped"])
        if write:
            client.table("news_notes").update(upd).eq("id", n["id"]).execute()
    print(f"  news notes: {len(notes)} graded, {helped}/{graded} adjustments beat the sim")


def grade_upsets(client, write=True):
    """Grade the agents' win probabilities against the final scores (Brier vs the market's spread-implied probability)."""
    try:
        picks = fetch_all(client.table("upset_picks").select("*").is_("graded_at", "null"))
    except Exception as e:
        print(f"  (upset_picks unavailable: {e})"); return
    if not picks:
        return
    games = {g["game_id"]: g for g in fetch_all(client.table("games").select("game_id,home_team,away_team,home_score,away_score")
                                                .in_("game_id", sorted({p["game_id"] for p in picks})), order="game_id")}
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    n = right = 0
    for p in picks:
        g = games.get(p["game_id"])
        if not g or g.get("home_score") is None:
            continue
        hw = 1.0 if g["home_score"] > g["away_score"] else 0.0 if g["home_score"] < g["away_score"] else 0.5
        winner = g["home_team"] if hw == 1.0 else g["away_team"] if hw == 0.0 else "TIE"
        upd = {"winner": winner, "correct": (p["pick"] == winner) if hw != 0.5 else None,
               "brier_agent": round((float(p["agent_home_prob"]) - hw) ** 2, 4),
               "brier_market": round((float(p["market_home_prob"]) - hw) ** 2, 4) if p.get("market_home_prob") is not None else None,
               "graded_at": now}
        if write:
            client.table("upset_picks").update(upd).eq("id", p["id"]).execute()
        n += 1; right += int(bool(upd["correct"]))
    if n:
        print(f"  upset picks: {n} graded, {right} correct")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate-key")
    ap.add_argument("--all", action="store_true", help="score every completed slate not yet scored")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    client = get_client(need_write=not args.dry_run)
    q = client.table("slates").select("*")
    slates = (q.eq("slate_key", args.slate_key) if args.slate_key else q).execute().data
    done = 0
    for s in slates:
        if not args.force and not args.slate_key and s.get("results_meta"):
            if slate_complete(client, s):
                late = unscored_teams(client, s)
                if late:
                    print(f"{s['slate_key']}: scored before {', '.join(late)} had stats; scoring again")
                    score_slate(client, s, write=not args.dry_run)
                    grade_news(client, s, write=not args.dry_run, regrade=True)
                    done += 1
                    continue
                rescore_lineups(client, s, write=not args.dry_run)
                grade_news(client, s, write=not args.dry_run)
            continue
        if not slate_complete(client, s):
            if args.slate_key:
                print(f"{s['slate_key']}: games not final yet")
            continue
        score_slate(client, s, write=not args.dry_run)
        grade_news(client, s, write=not args.dry_run)
        done += 1
    grade_upsets(client, write=not args.dry_run)
    if not done:
        print("nothing to score")


if __name__ == "__main__":
    main()

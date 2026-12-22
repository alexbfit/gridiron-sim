"""Live Sunday tracker (research queue Q531). Information only: nothing here changes a lineup.

While a slate's games are on, every ~10 minutes:
  1. DK points so far per player from ESPN's public live box scores (showdown_grade.dk_points_from_summary), and how much
     of each player's game is left (quarter and clock).
  2. Our entered lineups (ranks and copies from entry_plan.py, latest saved ranking) scored so far.
  3. The rest of the game simulated: each player's remaining points ~ Normal(mean x share left, sd x sqrt(share left)),
     with a shared per-game factor (rho .35) so teammates and opponents move together.
  4. A field of opponent lineups sampled from projected ownership (contest_sim.sample_field + ownership.h2_own), scored the
     same way, gives each entry's expected field percentile, median rank at the room's size, P(top 1%) and P(top 10).
     The top-10 cut extends the sampled field's top 1% with an exponential tail (peaks over threshold), because a few
     thousand sampled lineups can't show the 10th-best of 150,000.
Writes live_player_points / live_entries / live_slate (supabase/pending/020_live_tracker.sql, private tables), live_games
(025: score, quarter and clock per game, for the sweat tracker page) and a run-log
row (task 'live-tracker'). Our players' names never go to this public repository's logs: the print-out gives indices.

  python jobs/live_tracker.py                       # every slate whose games are on now (the workflow's call)
  python jobs/live_tracker.py --slate DK-2026-14-main --entries 150000 --dry-run
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entry_plan  # noqa: E402
from common import DST_NAMES, fetch_all, get_client, norm_name, norm_team  # noqa: E402

ET = ZoneInfo("America/New_York")
TASK = "live-tracker"
ROOM_SIZE = {"main": 150000, "sunmon": 950}      # the $3 20-max rooms: main Play-Action, Sun-Mon Play-Action
OUT = {"OUT", "IR", "O"}
RHO = 0.35


# ------------------------------------------------------------------ game state
def frac_left(state: str, period: int | None, clock: float | None) -> float:
    """Share of a game still to play. pre = 1, post = 0; in-game from quarter and clock (OT counts as done)."""
    if state == "pre":
        return 1.0
    if state != "in":
        return 0.0
    p = int(period or 1)
    if p > 4:
        return 0.0
    return max(0.0, min(1.0, ((4 - p) * 900 + float(clock or 0)) / 3600))


def kickoff(g) -> dt.datetime | None:
    if not g or not g.get("gameday") or not g.get("gametime"):
        return None
    return dt.datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=ET)


def is_live_window(games: list[dict], now: dt.datetime, tail_h: float = 4.5) -> bool:
    kos = [k for k in (kickoff(g) for g in games) if k]
    return bool(kos) and min(kos) <= now <= max(kos) + dt.timedelta(hours=tail_h)


# ------------------------------------------------------------------ ESPN
def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def espn_games(dates: set[str]) -> dict:
    """{(away, home): {'state','period','clock','summary'}} for the slate's dates; summary only for started games."""
    from showdown_grade import ESPN_BOARD, ESPN_SUMMARY, get_json
    out = {}
    for d in sorted(dates):
        try:
            sb = get_json(ESPN_BOARD.format(d=d))
        except Exception as e:  # noqa: BLE001
            print(f"  espn scoreboard {d} failed: {e}")
            continue
        for ev in sb.get("events", []):
            comp = (ev.get("competitions") or [{}])[0]
            side = {c.get("homeAway"): norm_team(c["team"]["abbreviation"]) for c in comp.get("competitors", [])}
            score = {c.get("homeAway"): c.get("score") for c in comp.get("competitors", [])}
            st = ev.get("status", {})
            state = st.get("type", {}).get("state", "pre")
            g = {"state": state, "period": st.get("period"), "clock": st.get("clock"), "summary": None,
                 "display_clock": st.get("displayClock"), "detail": st.get("type", {}).get("shortDetail"),
                 "away_score": _int(score.get("away")), "home_score": _int(score.get("home"))}
            if state != "pre":
                try:
                    g["summary"] = get_json(ESPN_SUMMARY.format(eid=ev["id"]))
                except Exception as e:  # noqa: BLE001
                    print(f"  espn summary {ev.get('shortName')} failed: {e}")
            out[(side.get("away"), side.get("home"))] = g
    return out


def player_points(board: list[dict], games: dict[str, dict], espn: dict) -> dict:
    """{site_player_id: (pts, frac_left)}. Players whose game hasn't started: (0, 1)."""
    from showdown_grade import dk_points_from_summary
    by_game = {}
    for gid, g in games.items():
        e = espn.get((norm_team(g["away_team"]), norm_team(g["home_team"])))
        if e is None:
            by_game[gid] = ({}, 1.0)          # ESPN didn't list the game: fall back to the projection
            continue
        pts = dk_points_from_summary(e["summary"]) if e.get("summary") else {}
        by_game[gid] = (pts, frac_left(e["state"], e["period"], e["clock"]))
    out = {}
    for r in board:
        pts, fl = by_game.get(r.get("game_id"), ({}, 1.0))
        team = norm_team(r.get("team"))
        if r["position"] == "DST":
            key = (DST_NAMES.get(team) or team or "").lower()
        else:
            key = norm_name(r["player_name"])
        out[r["site_player_id"]] = (float(pts.get(key, 0.0)), fl)
    return out


# ------------------------------------------------------------------ simulation
def remaining_draws(board, live, n_sims, rng):
    """(n_sims, n_players) final points = so far + simulated rest. Column order = board order."""
    gids = sorted({r.get("game_id") or "" for r in board})
    gz = rng.standard_normal((n_sims, len(gids))).astype(np.float32)
    gi = {g: k for k, g in enumerate(gids)}
    out = np.empty((n_sims, len(board)), dtype=np.float32)
    for j, r in enumerate(board):
        so_far, fl = live.get(r["site_player_id"], (0.0, 1.0))
        m, sd = float(r.get("mean") or 0) * fl, float(r.get("stdev") or 0) * math.sqrt(fl)
        z = RHO * gz[:, gi[r.get("game_id") or ""]] + math.sqrt(1 - RHO ** 2) * rng.standard_normal(n_sims).astype(np.float32)
        out[:, j] = so_far + np.maximum(m + sd * z, -3.0 * fl)
    return out


def top_cuts(field_tot: np.ndarray, room: int):
    """Per sim: score for the top 1% and for the top 10 of a `room`-entry contest, from a sampled field (n_sims, F).
    Above the sampled top 1% the tail is exponential with the sampled mean excess (peaks over threshold)."""
    u = np.quantile(field_tot, 0.99, axis=1)
    if room * 0.01 <= 10:
        return u, np.quantile(field_tot, 1 - 10 / room, axis=1)
    exc = np.where(field_tot > u[:, None], field_tot - u[:, None], np.nan)
    cnt = np.sum(~np.isnan(exc), axis=1)
    beta = np.where(cnt > 0, np.nansum(exc, axis=1) / np.maximum(cnt, 1), 1.0)
    return u, u + beta * math.log(0.01 * room / 10)


def grade_entries(ours_tot: np.ndarray, field_tot: np.ndarray, room: int):
    """ours_tot (n_sims, E), field_tot (n_sims, F) -> per entry dict of est_pct, est_rank, p_top1pct, p_top10."""
    srt = np.sort(field_tot, axis=1)
    F = srt.shape[1]
    cut1, cut10 = top_cuts(field_tot, room)
    out = []
    for e in range(ours_tot.shape[1]):
        o = ours_tot[:, e]
        below = np.array([np.searchsorted(srt[s], o[s], side="left") for s in range(srt.shape[0])], dtype=np.float64)
        pct = below / F
        rank = 1 + (1 - pct) * (room - 1)
        out.append({"est_pct": float(pct.mean()), "est_rank": int(round(float(np.median(rank)))),
                    "p_top1pct": float((o >= cut1).mean()), "p_top10": float((o >= cut10).mean())})
    return out, float(np.median(cut1)), float(np.median(cut10))


# ------------------------------------------------------------------ main
def track(client, slate, room, n_field, n_sims, seed, dry_run=False):
    sid = slate["slate_id"]
    board = [r for r in fetch_all(client.table("slate_board").select(
        "site_player_id,player_name,position,team,opponent,game_id,salary,status,mean,stdev").eq("slate_id", sid), order="site_player_id")
        if r.get("mean") is not None]
    lus = client.table("slate_lineups").select("idx,player_ids,created_at").eq("slate_id", sid).eq("source", "claude").eq("contest", "gpp") \
        .order("created_at", desc=True).order("idx").limit(60).execute().data
    if not lus:
        return f"{slate['slate_key']}: no saved lineups"
    latest = lus[0]["created_at"]
    copies = entry_plan.weights(slate["slate_key"])
    entries = [l for l in lus if l["created_at"] == latest and l["idx"] in copies]
    gids = sorted({r["game_id"] for r in board if r.get("game_id")})
    games = {g["game_id"]: g for g in fetch_all(client.table("games").select(
        "game_id,gameday,gametime,away_team,home_team,home_score").in_("game_id", gids), order="game_id")}
    dates = {g["gameday"].replace("-", "") for g in games.values() if g.get("gameday")}
    espn = espn_games(dates)
    live = player_points(board, games, espn)

    rng = np.random.default_rng(seed)
    finals = remaining_draws(board, live, n_sims, rng)
    col = {r["site_player_id"]: j for j, r in enumerate(board)}
    import contest_sim
    import ownership
    pool = [dict(r, salary=int(r["salary"] or 0)) for r in board if (r.get("status") or "").upper() not in OUT and r["mean"] > 0]
    own = ownership.h2_own(pool, lambda r: float(r["mean"]), lambda r: (r.get("status") or "").upper(), OUT)
    field = [f for f in contest_sim.sample_field(pool, own, 50000, n_field, rng) if all(i in col for i in f)]
    fidx = np.array([[col[i] for i in f] for f in field], dtype=np.int64)
    field_tot = finals[:, fidx].sum(axis=2)
    eidx = [[col[str(i)] for i in l["player_ids"] if str(i) in col] for l in entries]
    ours_tot = np.stack([finals[:, ix].sum(axis=1) for ix in eidx], axis=1)
    grades, cut1, cut10 = grade_entries(ours_tot, field_tot, room)

    now = dt.datetime.now(dt.timezone.utc).isoformat()
    ent_rows = []
    for l, ix, gr in zip(entries, eidx, grades):
        ids = [board[j]["site_player_id"] for j in ix]
        so_far = sum(live[i][0] for i in ids)
        tot = ours_tot[:, len(ent_rows)]
        ent_rows.append({"slate_id": sid, "idx": l["idx"], "weight": copies[l["idx"]], "live_pts": round(so_far, 2),
                         "proj_final": round(float(tot.mean()), 2), "p10": round(float(np.quantile(tot, .1)), 2),
                         "p90": round(float(np.quantile(tot, .9)), 2), "players_left": sum(live[i][1] > 0 for i in ids),
                         "est_pct": round(gr["est_pct"], 4), "est_rank": gr["est_rank"], "p_top1pct": round(gr["p_top1pct"], 4),
                         "p_top10": round(gr["p_top10"], 5), "updated_at": now})
    st = {"final": 0, "live": 0, "left": 0}
    for g in games.values():
        e = espn.get((norm_team(g["away_team"]), norm_team(g["home_team"])))
        s = e["state"] if e else ("post" if g.get("home_score") is not None else "pre")
        st["final" if s == "post" else "live" if s == "in" else "left"] += 1
    wsum = sum(r["weight"] for r in ent_rows)
    mean_pct = sum(r["est_pct"] * r["weight"] for r in ent_rows) / wsum if wsum else None
    slate_row = {"slate_id": sid, "entries_n": room, "field_n": len(field), "sims": n_sims, "cut_top1pct": round(cut1, 2),
                 "cut_top10": round(cut10, 2), "games_final": st["final"], "games_live": st["live"], "games_left": st["left"],
                 "mean_est_pct": None if mean_pct is None else round(mean_pct, 4),
                 "note": "est. vs a simulated field from projected ownership; independent of DK's real standings", "updated_at": now}
    game_rows = []
    for gid, g in games.items():
        e = espn.get((norm_team(g["away_team"]), norm_team(g["home_team"]))) or {}
        game_rows.append({"slate_id": sid, "game_id": gid, "away_team": g["away_team"], "home_team": g["home_team"],
                          "state": e.get("state"), "period": e.get("period"), "clock": e.get("display_clock"),
                          "detail": e.get("detail"), "away_score": e.get("away_score"), "home_score": e.get("home_score"),
                          "frac_left": round(frac_left(e["state"], e.get("period"), e.get("clock")), 3) if e else None,
                          "updated_at": now})
    pts_rows = [{"slate_id": sid, "site_player_id": i, "pts": round(p, 2), "frac_left": round(f, 3), "updated_at": now} for i, (p, f) in live.items()]
    best = max(ent_rows, key=lambda r: r["p_top10"]) if ent_rows else None
    summary = (f"{slate['slate_key']}: games {st['final']} final / {st['live']} live / {st['left']} to go; "
               f"20-entry est. field pct {mean_pct:.3f}; top-1% cut ~{cut1:.0f}, top-10 cut ~{cut10:.0f}; "
               f"best top-10 odds #{best['idx']} {best['p_top10']:.1%}" if best else f"{slate['slate_key']}: no entries")
    if not dry_run:
        client.table("live_player_points").upsert(pts_rows).execute()
        client.table("live_entries").upsert(ent_rows).execute()
        client.table("live_slate").upsert(slate_row).execute()
        try:                                  # 025 may not be applied yet: the game strip is optional
            client.table("live_games").upsert(game_rows).execute()
        except Exception as e:  # noqa: BLE001
            print(f"  live_games not written ({e.__class__.__name__})")
    else:
        for r in ent_rows:
            print(f"  #{r['idx']:>2} x{r['weight']} so far {r['live_pts']:6.1f}  proj {r['proj_final']:6.1f}  pct {r['est_pct']:.3f}  "
                  f"rank ~{r['est_rank']:,}  top1% {r['p_top1pct']:.1%}  top10 {r['p_top10']:.2%}")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slate", action="append", default=[], help="slate_key; default: every slate whose games are on now")
    ap.add_argument("--entries", type=lambda v: int(v) if str(v).strip().isdigit() else 0, default=0, help="room size for ranks (default by slate type: main 150000, sunmon 950)")
    ap.add_argument("--field", type=int, default=4000)
    ap.add_argument("--sims", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    a.slate = [x.strip() for x in a.slate if x and x.strip()]     # the workflow passes empty inputs as ""
    client = get_client(need_write=not a.dry_run)
    now = dt.datetime.now(ET)
    q = client.table("slates").select("slate_id,slate_key,slate_type,game_ids").order("created_at", desc=True).limit(40)
    slates = [s for s in q.execute().data if not a.slate or s["slate_key"] in a.slate]
    out = []
    for s in slates:
        if not a.slate:
            gids = s.get("game_ids") or []
            games = fetch_all(client.table("games").select("game_id,gameday,gametime").in_("game_id", gids), order="game_id") if gids else []
            if not is_live_window(games, now):
                continue
        room = a.entries or ROOM_SIZE.get(s.get("slate_type") or "", 10000)
        try:
            out.append(track(client, s, room, a.field, a.sims, a.seed, a.dry_run))
        except Exception as e:  # noqa: BLE001
            out.append(f"{s['slate_key']}: failed ({e.__class__.__name__}: {e})")
    if not out:
        print("no slate is live now")
        return 0
    print("\n".join(out))
    if not a.dry_run:
        from runlog import log
        bad = any("failed" in x for x in out)
        log(TASK, "warn" if bad else "ok", summary=" | ".join(out)[:500], source="github")
    return 0


if __name__ == "__main__":
    sys.exit(main())

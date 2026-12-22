"""Shadow build: the Sunday build run again just before kickoff, for comparison only.

Why: the 50 lineups actually played (built at 9:30 AM on the 7 AM sim) have scored below replays of the same build on
what was known at noon (test round, 2026-12-04: top 20 lower by 7.4 +/- 2.0 points per lineup, 9 of 10 weeks), and it
is not known whether more sim draws for the ranking help beyond the 2,000 the site stores. Both can only be measured
going forward, so every Sunday this builds the same 50 three ways on the last board before kickoff:

    noon        the Sunday flags as they are, ranked on the stored 2,000 draws
    noon_full   the same, ranked on every draw the sim made (simulate.py stores them as <slate>_full.json.gz)
    noon_news   noon, plus the news reader's adjustments at the bar the 9:30 build applies (confidence >= 0.7)

and keeps a copy of the lineups saved by the 9:30 build next to them ("played"). Nothing here is entered anywhere, and
nothing reads the file on game day: no slate_lineups rows are written, no entry file is touched.

    python jobs/shadow_build.py build --latest --if-due     gameday-refresh, after the watch pool (builds once, in the last 75 minutes)
    python jobs/shadow_build.py grade --pending            nightly-ingest, once results are in
    python jobs/shadow_build.py report                     the running comparison across Sundays

File: data/shadow/<slate_key>.json
"""
import argparse
import copy
import datetime as dt
import json
import os
import shlex
import sys
import tempfile
from pathlib import Path

import numpy as np

import build_lineups as bl
import ext_projections as xp
import watch_pool as wp
import held
from common import fetch_all

REPO = Path(__file__).resolve().parent.parent
SHADOW_DIR = REPO / "data" / "shadow"
DUE_BEFORE_MIN = 75          # only the last refresh before kickoff (12:05 PM for a 1 PM slate), never the 11:36 one
REBUILD_AFTER_MIN = 20
NEWS_BAR = 0.7               # the confidence the Sunday build asks of a news note before applying it
SETS = (("all50", slice(0, 50)), ("top20", slice(0, 20)), ("every_other", slice(0, 40, 2)))


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def shadow_path(slate_key, out_dir=None):
    return Path(out_dir or SHADOW_DIR) / f"{slate_key}.json"


def is_due(now, kickoff, existing_built_at=None):
    if kickoff is None:
        return False, "no kickoff time for the slate"
    mins = (kickoff - now).total_seconds() / 60
    if mins <= 0:
        return False, "the slate has kicked off"
    if mins > DUE_BEFORE_MIN:
        return False, f"{mins:.0f} minutes to kickoff (builds inside the last {DUE_BEFORE_MIN})"
    if existing_built_at is not None and (now - existing_built_at).total_seconds() / 60 < REBUILD_AFTER_MIN:
        return False, "a shadow build was made in the last few minutes"
    return True, f"{mins:.0f} minutes to kickoff"


def news_flags(client, slate, rows, projmap):
    """--set / --exclude flags from this Sunday's news notes at the applied bar (latest note per player).
    projmap = {player id: the projection the build uses without news}; a scale multiplies it."""
    try:
        notes = fetch_all(client.table("news_notes").select("id,run,site_player_id,adjustment,value,confidence")
                          .eq("slate_id", slate["slate_id"]).eq("run", "sun"), order=["id"])
    except Exception as e:
        log(f"shadow: news notes not readable ({type(e).__name__}); noon_news skipped")
        return None, []
    byid = {str(r["site_player_id"]): r for r in rows}
    latest = {}
    for n in notes:
        if (n.get("confidence") or 0) >= NEWS_BAR and n.get("adjustment") in ("scale", "set", "exclude") and str(n.get("site_player_id")) in byid:
            latest[str(n["site_player_id"])] = n
    flags, applied = [], []
    for i, n in latest.items():
        r = byid[i]
        if n["adjustment"] == "exclude":
            flags += ["--exclude", r["player_name"]]; applied.append({"player": r["player_name"], "what": "exclude"}); continue
        base = projmap.get(i)
        if n.get("value") is None or not base or base <= 0:
            continue
        new = base * float(n["value"]) if n["adjustment"] == "scale" else float(n["value"])
        flags += ["--set", f"{r['player_name']}={new:.2f}"]
        applied.append({"player": r["player_name"], "what": n["adjustment"], "value": float(n["value"]), "from": round(float(base), 2), "to": round(new, 2)})
    return flags, applied


def one_build(flag_text, slate, rows, ext, own_model, matrix):
    """The builder on its own copies of the board (it blends projections into the rows and draws it is given)."""
    args = bl.parse_args(shlex.split(flag_text))
    m = {k: np.array(v, copy=True) for k, v in matrix.items()} if matrix else matrix
    mine = copy.deepcopy(rows)
    lineups, _lev, proj, _own = bl.build(args, slate, mine, copy.deepcopy(ext), own_model, m, quiet=True)
    projmap = {str(r["site_player_id"]): float(proj(r)) for r in mine if r.get("mean") is not None}     # as blended by the build
    return [{"ids": [str(i) for i in L["ids"]], "proj": L.get("proj"), "p90": L.get("p90"), "k3": L.get("k3"), "salary": L.get("salary")} for L in lineups], projmap


def cmd_build(args):
    client = bl.get_client()
    key_arg = None if args.latest and not args.slate_key else args.slate_key
    slate, rows, ext, own_model, matrix = bl.load_board(client, key_arg)
    key = slate["slate_key"]
    path = shadow_path(key, args.out_dir)
    now = dt.datetime.fromisoformat(args.now).astimezone(dt.timezone.utc) if getattr(args, "now", None) else dt.datetime.now(dt.timezone.utc)
    kickoff = wp.first_kickoff(client, slate)
    hold = bool(getattr(args, "hold", False)) and bool(kickoff and now < kickoff)     # after kickoff there is nothing left to hide
    if hold and not held.secret():
        log(f"shadow build {key}: not built - asked to hold the file until kickoff but there is no key to seal it with")
        return 1
    prev = held.load(path)                              # an earlier build of today (plain, or sealed and readable with the key)
    if args.if_due:
        due, why = is_due(now, kickoff, held.built_at(path))
        if not due:
            log(f"shadow build {key}: not building - {why}")
            return 0
        log(f"shadow build {key}: due - {why}")
    if not matrix:
        log(f"shadow build {key}: no sim matrix on the slate; nothing built")
        return 0
    sm = slate.get("sim_meta") or {}
    arms, notes = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        ss, info = xp.choose(xp.Rest(), key, out_dir=tmp)
        base = wp.SUNDAY_FLAGS + " --slate-key " + key + (" " + ss if ss else "")
        arms["noon"], proj = one_build(base, slate, rows, ext, own_model, matrix)
        log(f"shadow build {key}: noon {len(arms['noon'])} lineups · setup {info.get('setup')}")
        if sm.get("url_full"):
            try:
                _s, rows_f, ext_f, own_f, matrix_f = bl.load_board(client, key, full=True)
                n_full = len(next(iter(matrix_f.values()))) if matrix_f else 0
                if n_full > len(next(iter(matrix.values()))):
                    arms["noon_full"], _p = one_build(base, slate, rows_f, ext_f, own_f, matrix_f)
                    notes["full_draws"] = n_full
                    log(f"shadow build {key}: noon_full {len(arms['noon_full'])} lineups on {n_full} draws")
                else:
                    notes["noon_full"] = "the full file holds no more draws than the stored one"
            except Exception as e:
                notes["noon_full"] = f"failed ({type(e).__name__})"; log(f"shadow build {key}: noon_full failed ({type(e).__name__})")
        else:
            notes["noon_full"] = "the sim has not stored its full set of draws for this slate"
        nflags, applied = news_flags(client, slate, rows, proj)
        if nflags:
            try:
                arms["noon_news"], _p = one_build(base + " " + " ".join(shlex.quote(f) for f in nflags), slate, rows, ext, own_model, matrix)
                notes["news_applied"] = applied
                log(f"shadow build {key}: noon_news {len(arms['noon_news'])} lineups · {len(applied)} adjustments")
            except (Exception, SystemExit) as e:
                notes["noon_news"] = f"failed ({type(e).__name__})"; log(f"shadow build {key}: noon_news failed ({type(e).__name__})")
        elif nflags is not None:
            notes["noon_news"] = "no news notes at the applied bar"
    saved = fetch_all(client.table("slate_lineups").select("idx,player_ids,created_at").eq("slate_id", slate["slate_id"]).eq("source", "claude").eq("contest", "gpp"), order=["idx"])
    played = [{"idx": L["idx"], "ids": [str(i) for i in L["player_ids"]], "saved_at": L.get("created_at")} for L in saved if L.get("player_ids")]
    first = (prev or {}).get("played_first") or played          # the earliest copy seen: a later swap can re-save the rows
    used = {i for a in arms.values() for L in a for i in L["ids"]} | {i for L in played for i in L["ids"]} | {i for L in first for i in L["ids"]}
    players = {str(r["site_player_id"]): {"name": r["player_name"], "pos": r["position"], "team": r["team"], "salary": r["salary"]}
               for r in rows if str(r["site_player_id"]) in used}
    doc = {"slate_key": key, "season": slate.get("season"), "week": slate.get("week"), "built_at": now.isoformat(),
           "kickoff": kickoff.isoformat() if kickoff else None, "built_before_kickoff": bool(kickoff and now < kickoff),
           "sim_run_at": sm.get("run_at"), "sim_seed": sm.get("seed"), "sim_url_run": sm.get("url_run"), "stored_draws": sm.get("stored"), "setup": info.get("setup"), "flags": wp.SUNDAY_FLAGS + (" " + ss if ss else ""),
           "arms": arms, "played": played, "played_first": first, "notes": notes, "players": players, "graded": None}
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, separators=(",", ":"))
    if hold:                                            # the repository is public: sealed until the first kickoff
        path = held.write(path, text.encode(), key, doc["built_at"], doc["kickoff"])
    else:
        if held.hold_path(path).exists():
            held.hold_path(path).unlink()
        open(path, "w").write(text)
    log(f"shadow build {key}: saved {', '.join(f'{k} {len(v)}' for k, v in arms.items())} and {len(played)} played lineups to {path}" + (" (sealed until kickoff)" if hold else ""))
    return 0 if arms.get("noon") else 1


# ------------------------------------------------------------------ grading
def grade(doc, actual, scores=None, fpts=None, source=None):
    """Score every set on real points; with a standings file, place them in the real field."""
    name_of = {i: p["name"].strip() for i, p in doc["players"].items()}
    def pts_of(ids):
        t = 0.0
        for i in ids:
            v = (fpts or {}).get(name_of.get(i, ""))
            t += float(v if v is not None else (actual.get(i) or 0.0))
        return round(t, 2)
    lines = wp.field_lines(scores) if scores is not None and len(scores) else None
    sets = {**{k: [L["ids"] for L in v] for k, v in doc["arms"].items()},
            "played": [L["ids"] for L in doc.get("played") or []], "played_first": [L["ids"] for L in doc.get("played_first") or []]}
    out = {}
    for name, lineups in sets.items():
        if not lineups:
            continue
        p = np.array([pts_of(ids) for ids in lineups])
        g = {}
        for sub, idx in SETS:
            q = p[idx]
            if not len(q):
                continue
            r = {"n": int(len(q)), "avg": round(float(q.mean()), 2), "best": round(float(q.max()), 2)}
            if lines:
                r.update({"best_vs_3rd": round(float(q.max() - lines["third"]), 2), "top1": int((q >= lines["top1"]).sum()),
                          "top10": int((q >= lines["top10"]).sum()), "beat_field": round(float(np.mean(np.searchsorted(scores, q) / len(scores))), 4)})
            g[sub] = r
        out[name] = g
    doc["graded"] = {"sets": out, "field": lines, "source": source, "points_from": "DraftKings standings" if fpts else "slate_results",
                     "graded_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    return doc


def report(docs):
    """One line per Sunday and the running means: noon - played is the timing question, noon_full - noon the draws question."""
    out = []
    rows = [d for d in docs if d.get("graded")]
    if not rows:
        return "no graded shadow builds yet"
    for sub in ("top20", "every_other", "all50"):
        out.append(f"\n{sub}: average points per lineup")
        out.append(f"{'slate':18} {'played':>8} {'noon':>8} {'full':>8} {'news':>8} | {'noon-played':>11} {'full-noon':>10} {'news-noon':>10}")
        diffs = {"noon-played": [], "full-noon": [], "news-noon": []}
        for d in sorted(rows, key=lambda d: d["slate_key"]):
            s = d["graded"]["sets"]
            v = lambda k: (s.get(k) or {}).get(sub, {}).get("avg")
            pl = v("played_first") if v("played_first") is not None else v("played")
            a, f, n = v("noon"), v("noon_full"), v("noon_news")
            def dd(x, y, k):
                if x is None or y is None:
                    return f"{'':>10}"
                diffs[k].append(x - y); return f"{x - y:+10.1f}"
            fmt = lambda x: f"{x:8.1f}" if x is not None else f"{'-':>8}"
            out.append(f"{d['slate_key']:18} {fmt(pl)} {fmt(a)} {fmt(f)} {fmt(n)} | {dd(a, pl, 'noon-played'):>11} {dd(f, a, 'full-noon')} {dd(n, a, 'news-noon')}")
        for k, v in diffs.items():
            if v:
                se = float(np.std(v, ddof=1) / len(v) ** 0.5) if len(v) > 1 else float("nan")
                out.append(f"   {k}: {np.mean(v):+.2f} ± {se:.2f} over {len(v)} Sunday(s), better in {sum(x > 0 for x in v)}")
    return "\n".join(out)


def cmd_grade(args):
    client = bl.get_client()
    held.release([args.out_dir or SHADOW_DIR], log=log)        # open files that were sealed until kickoff
    paths = [shadow_path(args.slate_key, args.out_dir)] if args.slate_key else sorted(Path(args.out_dir or SHADOW_DIR).glob("*.json"))
    done = 0
    for path in paths:
        if not path.exists():
            log(f"no shadow file {path}"); continue
        doc = json.load(open(path))
        standings = args.standings or wp.find_standings(doc["slate_key"])
        old = doc.get("graded") or {}
        if args.pending and old.get("field"):
            continue                              # graded on DraftKings' own standings: final
        sl = client.table("slates").select("slate_id,slate_key").eq("slate_key", doc["slate_key"]).limit(1).execute().data
        if not sl:
            log(f"{doc['slate_key']}: slate not in the database"); continue
        res = fetch_all(client.table("slate_results").select("site_player_id,actual,computed_at").eq("slate_id", sl[0]["slate_id"]), order=["site_player_id"])
        if not res:
            log(f"{doc['slate_key']}: no results yet"); continue
        if args.pending and old and not standings and not wp.scored_since(old.get("graded_at"), res):
            continue                              # already graded, nothing new since
        actual = {str(r["site_player_id"]): r["actual"] for r in res}
        scores, fpts = wp.read_standings(standings) if standings else (None, None)
        grade(doc, actual, scores, fpts, source=os.path.basename(standings) if standings else None)
        json.dump(doc, open(path, "w"), separators=(",", ":"))
        done += 1
    log(f"graded {done} shadow build(s)")
    docs = [json.load(open(p)) for p in sorted(Path(args.out_dir or SHADOW_DIR).glob("*.json"))]
    print(report(docs))
    return 0


def cmd_report(args):
    docs = [json.load(open(p)) for p in sorted(Path(args.out_dir or SHADOW_DIR).glob("*.json"))]
    print(report(docs))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sunday shadow build: the same 50 on the last board before kickoff, for comparison only")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--slate-key"); b.add_argument("--latest", action="store_true")
    b.add_argument("--if-due", action="store_true", help="build only inside the last 75 minutes before the first kickoff")
    b.add_argument("--now", help="pretend it is this time (ISO, with offset): for tests and replays")
    b.add_argument("--hold", action="store_true", help="before kickoff, write the file sealed (<name>.json.hold); held.py opens it after kickoff")
    b.add_argument("--out-dir")
    g = sub.add_parser("grade"); g.add_argument("--slate-key"); g.add_argument("--pending", action="store_true"); g.add_argument("--standings"); g.add_argument("--out-dir")
    r = sub.add_parser("report"); r.add_argument("--out-dir")
    args = ap.parse_args(argv)
    return {"build": cmd_build, "grade": cmd_grade, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())

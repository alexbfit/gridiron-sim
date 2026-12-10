"""Sunday smoke tests: run the exact commands the scheduled tasks run, against the frozen week-3 slate.

A failure here means a Sunday task would have crashed or produced invalid lineups. Every test is offline
(tests/fakedb.py); the whole file runs in a couple of minutes on a GitHub runner.
"""
import csv
import os
import sys
import json
from collections import Counter

import pytest

from conftest import run_main

SITE_CAP = 50000
SLOTS = ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]
BASE_GPP = "--contest gpp --n 50 --candidates 8 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7".split()


def board(db):
    return {r["site_player_id"]: r for r in db.rows("slate_board")}


def ext_flags(db, monkeypatch, tmp_path, setup="props"):
    import ext_projections
    flags, info = ext_projections.choose(ext_projections.Rest(), "DK-2026-03-main", setup, str(tmp_path))
    assert info["setup"] == setup, info
    return flags.split(), info


def check_lineup(ids, b, *, stack=2, bringback=True, max_te=None):
    ps = [b[i] for i in ids]
    pos = Counter(p["position"] for p in ps)
    assert len(ids) == 9 and len(set(ids)) == 9
    assert sum(float(p["salary"]) for p in ps) <= SITE_CAP
    assert pos["QB"] == 1 and pos["DST"] == 1
    assert pos["RB"] >= 2 and pos["WR"] >= 3 and pos["TE"] >= 1 and pos["RB"] + pos["WR"] + pos["TE"] == 7
    if max_te is not None:
        assert pos["TE"] <= max_te
    qb = next(p for p in ps if p["position"] == "QB")
    mates = [p for p in ps if p["team"] == qb["team"] and p["position"] in ("WR", "TE")]
    assert len(mates) >= stack, f"QB {qb['player_name']} stacked with {len(mates)}"
    if bringback:
        assert any(p["team"] == qb.get("opponent") and p["position"] in ("RB", "WR", "TE") for p in ps)


# ------------------------------------------------------------------ projection setup
def test_ext_projections_sabersim_file_wins(db, tmp_path):
    import ext_projections
    flags, info = ext_projections.choose(ext_projections.Rest(), "DK-2026-03-main", "auto", str(tmp_path))
    assert info["setup"] == "sabersim" and info["rbs_adjusted"] > 60
    assert "--ext-sim 1.0" in flags


def test_ext_projections_props_file(db, tmp_path):
    import ext_projections
    flags, info = ext_projections.choose(ext_projections.Rest(), "DK-2026-03-main", "props", str(tmp_path))
    assert info["setup"] == "props" and info["players"] >= 150 and info["rbs_adjusted"] >= 30
    assert "--ext-sim 0.85" in flags and "--max-te 1" in flags and "--min-uniq 3" in flags
    rows = list(csv.DictReader(open(tmp_path / "props_rbadj.csv")))
    assert set(rows[0]) == {"Name", "Team", "Pos", "Proj"}
    # the RB rule is bounded to +/-15%
    props = {r["site_player_id"]: float(r["mean"]) for r in db.rows("slate_projections") if r["method"] == "props"}
    b = board(db)
    by_name = {(b[i]["player_name"], b[i]["team"]): v for i, v in props.items() if i in b}
    for r in rows:
        base = by_name[(r["Name"], r["Team"])]
        ratio = float(r["Proj"]) / base if base else 1
        assert (0.849 <= ratio <= 1.151) if r["Pos"] == "RB" else abs(ratio - 1) < 1e-3


def test_ext_projections_falls_back_without_books(db, tmp_path):
    import ext_projections
    db.tables["slate_projections"] = [r for r in db.rows("slate_projections") if r["method"] != "props"]
    flags, info = ext_projections.choose(ext_projections.Rest(), "DK-2026-03-main", "props" if False else "auto", str(tmp_path))
    # week 3 still has the SaberSim file; force past it:
    flags, info = ext_projections.choose(ext_projections.Rest(), "DK-2026-03-main", "props", str(tmp_path))
    assert info["players"] == 0 and info["setup"] == "none" and flags == ""


# ------------------------------------------------------------------ 9:30 build
def test_build_gpp_props_only_is_valid(db, monkeypatch, tmp_path):
    """The exact week-4 Sunday command (props-only setup)."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    out, js = tmp_path / "gpp.csv", tmp_path / "gpp.json"
    rc = run_main("build_lineups", BASE_GPP + ss + ["--json", str(js), "--out", str(out), "--save", "--note", "smoke"], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    lineups = d["lineups"] if isinstance(d, dict) else d
    assert len(lineups) == 50
    b = board(db)
    for L in lineups:
        check_lineup(L["ids"], b, stack=2, max_te=1)
    # min-uniq 3 from $SS overrides the 4 on the command line: no two lineups share more than 6 players
    sets = [set(L["ids"]) for L in lineups]
    assert max(len(a & c) for i, a in enumerate(sets) for c in sets[i + 1:]) <= 6
    # max-exp .35 of 50 -> no player in more than 18
    use = Counter(i for L in lineups for i in L["ids"])
    assert max(use.values()) <= 18
    # DK upload file: header + 50 rows of 9 ids
    rows = list(csv.reader(open(out)))
    assert rows[0][:9] == SLOTS and len(rows) == 51 and all(len(r) >= 9 for r in rows[1:])
    # --save went through the RPC with 50 lineups
    saves = [p for n, p in db.rpc_calls if n == "save_lineups"]
    assert saves and saves[-1]["p_contest"] == "gpp" and len(saves[-1]["p_lineups"]) == 50


def test_build_gpp_rank_k3_orders_by_the_smoothed_top_end(db, monkeypatch, tmp_path):
    """--rank k3 (mean + 3 sd of the simulated total) changes only the order candidates are taken in: the lineups are
    still valid Sunday lineups, every one carries k3, and they come out highest k3 first. The default stays p90."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "k3.json"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--json", str(js)], monkeypatch) == 0
    lineups = json.load(open(js))["lineups"]
    assert len(lineups) == 50
    b = board(db)
    for L in lineups:
        check_lineup(L["ids"], b, stack=2, max_te=1)
        assert L["k3"] > L["p90"]
    k3 = [L["k3"] for L in lineups]
    assert k3 == sorted(k3, reverse=True)
    use = Counter(i for L in lineups for i in L["ids"])
    assert max(use.values()) <= 18
    # a different order from the default p90 ranking, or the flag did nothing
    assert [L["p90"] for L in lineups] != sorted((L["p90"] for L in lineups), reverse=True)


def _ledger_counts(lineups, b):
    """(lineups with the QB's own RB, lineups whose DST faces one of their own players)"""
    qb_rb = dst_vs = 0
    for L in lineups:
        ps = [b[i] for i in L["ids"]]
        qb = next(p for p in ps if p["position"] == "QB"); d = next(p for p in ps if p["position"] == "DST")
        qb_rb += any(p["position"] == "RB" and p["team"] == qb["team"] for p in ps)
        dst_vs += any(p["position"] != "DST" and p["team"] == d["opponent"] for p in ps)
    return qb_rb, dst_vs


def test_build_gpp_ledger_cuts_on_by_default(db, monkeypatch, tmp_path):
    """Since 11/28 the Sunday GPP command builds no QB + own RB and no DST facing its own lineup; --allow-* turns each off.
    Cash builds are untouched."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    b = board(db)
    small = BASE_GPP[:3] + ["20"] + BASE_GPP[4:] + ss
    js = tmp_path / "cut.json"
    assert run_main("build_lineups", small + ["--json", str(js)], monkeypatch) == 0
    cut = json.load(open(js))["lineups"]
    assert len(cut) == 20 and _ledger_counts(cut, b) == (0, 0)
    for L in cut:
        check_lineup(L["ids"], b, stack=2, max_te=1)
    js2 = tmp_path / "allow.json"
    assert run_main("build_lineups", small + ["--allow-qb-rb", "--allow-dst-vs", "--json", str(js2)], monkeypatch) == 0
    allowed = json.load(open(js2))["lineups"]
    assert len(allowed) == 20 and sum(_ledger_counts(allowed, b)) > 0      # the old build does produce them on this slate
    import build_lineups
    a = build_lineups.parse_args(["--contest", "cash"])
    assert not a.no_qb_rb and not a.no_dst_vs
    g = build_lineups.parse_args(["--contest", "gpp", "--allow-dst-vs"])
    assert g.no_qb_rb and not g.no_dst_vs


def test_build_gpp_sabersim_setup_runs(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path, "sabersim")
    js = tmp_path / "g.json"
    rc = run_main("build_lineups", ["--contest", "gpp", "--n", "20", "--candidates", "4", "--stack", "2", "--bringback",
                                    "--max-exp", "0.35", "--min-uniq", "4", "--fade", "0", "--seed", "7"] + ss + ["--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert len(d["lineups"] if isinstance(d, dict) else d) == 20


def test_build_gpp_with_overrides(db, monkeypatch, tmp_path):
    """Exclusions, projection sets and exposure stands — the review step's flags."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    b = board(db)
    top = sorted((r for r in b.values() if r["position"] == "WR" and r.get("mean")), key=lambda r: -float(r["mean"]))
    excl, setp, stand = top[0]["player_name"], top[1]["player_name"], top[5]["player_name"]
    js = tmp_path / "o.json"
    rc = run_main("build_lineups", BASE_GPP[:3] + ["20"] + BASE_GPP[4:] + ss + ["--exclude", excl, "--set", f"{setp}=4.0",
                                                                          "--exposure", f"{stand}=20", "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    lineups = d["lineups"] if isinstance(d, dict) else d
    ids = lambda name: {i for i, r in b.items() if r["player_name"] == name}
    assert not any(ids(excl) & set(L["ids"]) for L in lineups)
    assert sum(bool(ids(stand) & set(L["ids"])) for L in lineups) >= 4          # 20% of 20


def test_build_cash_benchmark(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "c.json"
    rc = run_main("build_lineups", ["--contest", "cash", "--n", "1", "--seed", "7"] + ss + ["--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    L = (d["lineups"] if isinstance(d, dict) else d)[0]
    check_lineup(L["ids"], board(db), stack=0, bringback=False, max_te=1)


# ------------------------------------------------------------------ late swaps
def recorded(db, contest="gpp"):
    return sorted((L for L in db.rows("slate_lineups") if L["contest"] == contest and L["source"] == "claude"), key=lambda L: L["idx"])


def test_quick_swap_removes_scratched_player(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    b = board(db)
    use = Counter(i for L in recorded(db) for i in L["player_ids"] if b[i]["position"] in ("WR", "RB"))
    pid, n = use.most_common(1)[0]
    name = b[pid]["player_name"]
    js, out = tmp_path / "s.json", tmp_path / "s.csv"
    rc = run_main("late_swap", ["--contest", "all", "--stack", "2"] + ss + ["--exclude", name, "--now", "2026-09-27T11:50",
                                                                           "--out", str(out), "--json", str(js), "--save"], monkeypatch)
    assert rc == 0
    rep = json.load(open(js))
    assert not any(pid in L["ids"] for L in rep["lineups"])
    changed = [L for L in rep["lineups"] if set(L["ids"]) != set(L["original_ids"])]
    assert len(changed) == n                                        # exactly the lineups that had him
    bb = board(db)
    for L in rep["lineups"]:
        if L["contest"] == "gpp":
            check_lineup(L["ids"], bb, stack=1, bringback=False, max_te=None)
    assert any(name == "save_lineups" for name, _ in db.rpc_calls)


def test_quick_swap_scratched_qb_keeps_stack_when_backup_is_set(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    b = board(db)
    qbs = Counter(i for L in recorded(db) for i in L["player_ids"] if b[i]["position"] == "QB")
    qb = b[qbs.most_common(1)[0][0]]
    backups = [r for r in b.values() if r["position"] == "QB" and r["team"] == qb["team"] and r["site_player_id"] != qb["site_player_id"]]
    if not backups:
        pytest.skip("no backup QB on the slate for the most-used QB")
    backup = max(backups, key=lambda r: float(r["salary"]))
    js = tmp_path / "q.json"
    rc = run_main("late_swap", ["--contest", "gpp", "--stack", "2"] + ss + [
        "--exclude", qb["player_name"], "--set", f"{backup['player_name']}={0.8 * float(qb['mean']):.1f}",
        "--now", "2026-09-27T11:50", "--json", str(js)], monkeypatch)
    assert rc == 0
    rep = json.load(open(js))
    had = [L for L in rep["lineups"] if qb["site_player_id"] in L["original_ids"]]
    assert had and all(qb["site_player_id"] not in L["ids"] for L in had)
    kept = sum(backup["site_player_id"] in L["ids"] for L in had)
    assert kept >= len(had) // 2, f"backup QB used in {kept}/{len(had)} — stack-aware swap should keep most stacks"


def test_full_swap_leaves_started_games_alone(db, monkeypatch, tmp_path):
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "f.json"
    rc = run_main("late_swap", ["--contest", "all", "--full", "--stack", "2"] + ss + ["--now", "2026-09-27T15:50", "--json", str(js)], monkeypatch)
    assert rc == 0
    rep = json.load(open(js))
    games = {g["game_id"]: g for g in db.rows("games")}
    b = board(db)
    early = {i for i, r in b.items() if (games.get(r.get("game_id")) or {}).get("gametime", "13:00") < "15:50"}
    for L in rep["lineups"]:
        assert {i for i in L["original_ids"] if i in early} <= set(L["ids"]), "a started player was swapped"
    assert not any(n == "save_lineups" for n, _ in db.rpc_calls)   # the 3:50 swap never saves


def test_entries_edit_file_fills_each_contest_from_lineup_1(db, monkeypatch, tmp_path):
    """Alex's real week-4 file shape: First Down x20, Millionaire x1, Play-Action x20 (in that order). Every contest must get
    lineups in rank order — the Milly gets #1, the $1 20-max gets #1-20, the main Play-Action gets #1-20 (auto), t3x4+8 elsewhere — and the instructions rows are skipped."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    ent = tmp_path / "DKEntries.csv"
    with open(ent, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Entry ID", "Contest Name", "Contest ID", "Entry Fee"] + SLOTS + ["", "Instructions"])
        for k in range(20):
            w.writerow([f"51{k:08d}", "NFL $100K First Down [20 Entry Max]", "196151356", "$1"] + [""] * 9 + ["", "1. Column A lists ..." if k == 0 else ""])
        w.writerow(["5200000000", "NFL $2.75M Fantasy Football Millionaire [$1M to 1st]", "196151357", "$20"] + [""] * 9 + ["", ""])
        for k in range(20):
            w.writerow([f"53{k:08d}", "NFL $700K Play-Action [20 Entry Max]", "196151358", "$3"] + [""] * 9 + ["", ""])
        w.writerow(["", "", "", "", "", "", "", "", "", "", "", "", "", "", "7. Upload the file"])
    out = tmp_path / "edit.csv"
    rc = run_main("late_swap", ["--contest", "all", "--stack", "2"] + ss + ["--entries", str(ent), "--out", str(out),
                                                                           "--now", "2026-09-27T09:40"], monkeypatch)
    assert rc == 0
    rows = list(csv.reader(open(out)))
    assert len(rows) == 42 and [r[0] for r in rows[1:]] == [f"51{k:08d}" for k in range(20)] + ["5200000000"] + [f"53{k:08d}" for k in range(20)]
    assert all(all(c.strip() for c in r[4:13]) for r in rows[1:]), "an entry was left without a player"
    fd, milly, pa = [r[4:13] for r in rows[1:21]], rows[21][4:13], [r[4:13] for r in rows[22:42]]
    assert milly == fd[0], "the single Millionaire entry should be lineup #1"
    assert len({tuple(r) for r in fd}) == 20, "the $1 20-max contest should hold lineups #1-20 once each"
    # default auto: the main-slate Play-Action gets #1-#20 once each (roadmap Q499, big-hit odds)
    assert pa == fd, "auto: the main-slate Play-Action should hold lineups #1-20 once each"
    out2 = tmp_path / "edit_t38.csv"
    rc = run_main("late_swap", ["--contest", "all", "--stack", "2"] + ss + ["--entries", str(ent), "--out", str(out2),
                                                                           "--now", "2026-09-27T09:40", "--plan20", "t3x4+8"], monkeypatch)
    assert rc == 0
    rows2 = list(csv.reader(open(out2)))
    assert [r[4:13] for r in rows2[22:42]] == [rows2[1:21][k][4:13] for k in [0, 1, 2] * 4 + list(range(3, 11))], "--plan20 t3x4+8 forces #1-#3 x4 + #4-#11"
    # auto keeps t3x4+8 in any other $3 20-entry contest (e.g. a Sun-Mon Play-Action)
    ent3 = tmp_path / "DKEntries_sm.csv"
    with open(ent3, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Entry ID", "Contest Name", "Contest ID", "Entry Fee"] + SLOTS + ["", "Instructions"])
        for k in range(20):
            w.writerow([f"54{k:08d}", "NFL $2.5K Play-Action [20 Entry Max] (Sun-Mon)", "196151359", "$3"] + [""] * 9 + ["", ""])
    out3 = tmp_path / "edit_sm.csv"
    rc = run_main("late_swap", ["--contest", "all", "--stack", "2"] + ss + ["--entries", str(ent3), "--out", str(out3),
                                                                           "--now", "2026-09-27T09:40"], monkeypatch)
    assert rc == 0
    sm = [r[4:13] for r in list(csv.reader(open(out3)))[1:21]]
    assert sm == [fd[k] for k in [0, 1, 2] * 4 + list(range(3, 11))], "auto: a Sun-Mon $3 20-max keeps t3x4+8"
    b = board(db)
    cash = [L for L in db.rows("slate_lineups") if L["contest"] == "cash"]
    if cash:
        cash_names = {b[i]["player_name"] for i in cash[0]["player_ids"]}
        assert {c.split(" (")[0] for c in milly} != cash_names, "the cash benchmark must never be entered"


# ------------------------------------------------------------------ Monday: Flashback
def test_flashback_on_synthetic_standings(db, monkeypatch, tmp_path):
    """Monday's Flashback path: parse a DK standings export, match lineups, score in the sims."""
    import random
    b = board(db)
    rnd = random.Random(3)
    pts = {i: round(rnd.uniform(0, 25), 2) for i in b}
    lus = recorded(db)
    std = tmp_path / "DK-2026-03-main_playaction_standings.csv"
    with open(std, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Rank", "EntryId", "EntryName", "TimeRemaining", "Points", "Lineup", "", "Player", "Roster Position", "%Drafted", "FPTS"])
        entries = []
        for k in range(400):
            L = lus[k % len(lus)]["player_ids"]
            ps = sorted((b[i] for i in L), key=lambda p: SLOTS.index(p["position"]) if p["position"] in SLOTS else 8)
            text = " ".join(f"{p['position'] if p['position'] != 'DST' else 'DST'} {p['player_name']}" for p in ps)
            entries.append((sum(pts[i] for i in L), f"user{k} (1/1)", text))
        entries.sort(key=lambda e: -e[0])
        players = sorted({i for L in lus for i in L["player_ids"]})
        for k, (p_, name, text) in enumerate(entries):
            pl = b[players[k]] if k < len(players) else None
            w.writerow([k + 1, 900000 + k, name, 0, f"{p_:.2f}", text, "",
                        pl["player_name"] if pl else "", pl["position"] if pl else "", "5.00%" if pl else "", pts[pl["site_player_id"]] if pl else ""])
    js = tmp_path / "fb.json"
    rc = run_main("flashback", ["--slate-key", "DK-2026-03-main", "--standings", str(std), "--contest", "gpp",
                                "--fee", "3", "--payout", "gpp", "--bench", "100", "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert d["summary"]["n"] == 50 and "consensus" in d["summary"] and "model" in d["summary"]


def test_full_swap_keeps_recorded_lineups_unless_gain_is_real(db, monkeypatch, tmp_path):
    """--keep-recorded (default): a recorded lineup sitting at the exposure cap / min-uniq is not rebuilt for a tiny gain
    (week 3: #24 and #42 were rebuilt for +1.1 / +0.4 p90 only because the cap forced it)."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "k.json"
    rc = run_main("late_swap", ["--contest", "all", "--full", "--stack", "2", "--gain", "99"] + ss + ["--now", "2026-09-27T15:50", "--json", str(js)], monkeypatch)
    assert rc == 0
    rep = json.load(open(js))
    changed = [L for L in rep["lineups"] if set(L["ids"]) != set(L["original_ids"])]
    assert not changed, f"{len(changed)} lineups rebuilt with an impossible gain bar"


def test_build_gpp_own_out_writes_projected_ownership(db, monkeypatch, tmp_path):
    """--own-out writes one row per board player with the build's projection, the ownership it used and the H2 model's
    (jobs/ownership.py, roadmap Q534). H2 sums to the roster slots per position; nothing about the lineups changes."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js, own = tmp_path / "a.json", tmp_path / "own.csv"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--json", str(js), "--own-out", str(own)], monkeypatch) == 0
    rows = list(csv.DictReader(open(own)))
    assert len(rows) == len(board(db))
    tot = Counter()
    for r in rows:
        tot[r["position"]] += float(r["own_h2"])
    assert 90 < tot["QB"] < 101 and 330 < tot["WR"] < 341


def test_build_gpp_select_cover_puts_the_greedy_top_end_first(db, monkeypatch, tmp_path):
    """--select cover (roadmap Q550): #1-#20 are the greedy top-end picks (distinct, valid), #21-#50 follow by --rank k3."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "cover.json"
    rep = tmp_path / "cover_report.csv"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--select", "cover", "--json", str(js), "--cover-report", str(rep)], monkeypatch) == 0
    lineups = json.load(open(js))["lineups"]
    rows = list(csv.DictReader(open(rep)))
    assert len(rows) == 50 and [int(r["cover_pick"]) for r in rows] == [1] * 20 + [0] * 30
    cum = [float(r["cum_cov_pct"]) for r in rows]
    assert cum == sorted(cum) and abs(sum(float(r["marginal_cov_pct"]) for r in rows) - cum[-1]) < 0.1
    assert all(float(r["exp_dupes"]) >= 0 and r["qb"] for r in rows)
    assert len((tmp_path / "cover_report_summary.txt").read_text().strip().splitlines()) == 5
    assert len(lineups) == 50 and len({tuple(sorted(L["ids"])) for L in lineups}) == 50
    b = board(db)
    for L in lineups:
        check_lineup(L["ids"], b, stack=2, max_te=1)
    tail = [L["k3"] for L in lineups[20:]]
    assert tail == sorted(tail, reverse=True)
    js2 = tmp_path / "rank.json"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--json", str(js2)], monkeypatch) == 0
    ranked = json.load(open(js2))["lineups"]
    assert [L["ids"] for L in lineups[:20]] != [L["ids"] for L in ranked[:20]], "cover should change the top 20"


def test_build_gpp_qb_cap_limits_the_distinct_20_per_qb(db, monkeypatch, tmp_path):
    """--qb-cap 2 (roadmap Q563, live value 4): #1-#20 hold at most 2 lineups per QB; the build keeps 50 distinct valid lineups."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    js = tmp_path / "qbcap.json"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--qb-cap", "2", "--json", str(js)], monkeypatch) == 0
    lineups = json.load(open(js))["lineups"]
    b = board(db)
    qbs = Counter(next(i for i in L["ids"] if b[i]["position"] == "QB") for L in lineups[:20])
    assert max(qbs.values()) <= 2
    assert len(lineups) == 50 and len({tuple(sorted(L["ids"])) for L in lineups}) == 50
    for L in lineups:
        check_lineup(L["ids"], b, stack=2, max_te=1)


def test_build_gpp_shadow_out_writes_each_rule_and_grades(db, monkeypatch, tmp_path):
    """--shadow-out (roadmap Q569, info only): the 20 under each rule, gradable by backtests/live/shadow_grade.py on a standings CSV."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    sh = tmp_path / "shadow20.json"
    assert run_main("build_lineups", BASE_GPP + ss + ["--rank", "k3", "--qb-cap", "4", "--shadow-out", str(sh)], monkeypatch) == 0
    z = json.load(open(sh))
    assert z["entered"] == "q4" and set(z["rules"]) == {"rank_k3", "q4", "g1.0"}
    assert all(len(v) == 20 and all(len(l) == 9 for l in v) for v in z["rules"].values())
    b = board(db)
    qbs = Counter(next(i for i in l if b[i]["position"] == "QB") for l in z["rule_ids"]["q4"])
    assert max(qbs.values()) <= 4
    # synthetic standings: 30 field entries + a player FPTS table covering every shadow player
    names = sorted(z["players"])
    st = tmp_path / "st.csv"
    with open(st, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Rank", "EntryId", "EntryName", "TimeRemaining", "Points", "Lineup", "", "Player", "Roster Position", "%Drafted", "FPTS"])
        for k in range(max(30, len(names))):
            row = [k + 1, k, f"u{k}", 0, 200 - 3 * k, "QB " + " WR ".join(z["rules"]["g1.0"][0])] if k < 30 else ["", "", "", "", "", ""]
            row += [""] + ([names[k], z["players"][names[k]]["pos"], "1%", 10 + k % 7] if k < len(names) else ["", "", "", ""])
            w.writerow(row)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backtests", "live"))
    import shadow_grade
    out = tmp_path / "grades.csv"
    assert shadow_grade.main(["--shadow", str(sh), "--standings", str(st), "--out", str(out)]) == 0
    rows = list(csv.DictReader(open(out)))
    assert len(rows) == 3 and sum(int(r["entered"]) for r in rows) == 1 and all(int(r["best_rank"]) >= 1 for r in rows)

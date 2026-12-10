"""Battle Royale job: optimal-roster table, room drafts and the field simulator.

Small hand-built pools for the maths, then the whole job against the frozen week-3 slate (offline)."""
import csv
import json
from collections import Counter

from pathlib import Path

import numpy as np
import pytest

from conftest import run_main

import battle_royale as br
import build_lineups as bl

UD = br.Format(6, ["QB", "RB", "WR", "WR", "TE", "FLEX"], "half")


def tiny_pool(scores, pos, team=None, opp=None):
    """Pool from a {name: [draws]} dict."""
    names = list(scores)
    X = np.array([scores[n] for n in names], dtype=np.float32)
    team = team or {n: "AAA" for n in names}
    opp = opp or {n: "BBB" for n in names}
    teams = sorted(set(team.values()) | set(opp.values()))
    return {"id": names, "name": names, "pos": np.array([pos[n] for n in names]), "team": np.array([team[n] for n in names]),
            "opp": np.array([opp[n] for n in names]), "team_code": np.array([teams.index(team[n]) for n in names]),
            "n_teams": len(teams), "proj": X.mean(1).astype(np.float64), "p90": np.percentile(X, 90, axis=1), "X": X,
            "status": ["" for _ in names], "salary": np.round(X.mean(1) * 400 + 2500, -2).astype(np.float64)}


def random_pool(seed=1, sims=300, teams=8):
    rng = np.random.default_rng(seed)
    scores, pos, team, opp = {}, {}, {}, {}
    for t in range(teams):
        tn, on = f"T{t}", f"T{t ^ 1}"
        for p, n, mu in (("QB", 2, 17), ("RB", 4, 10), ("WR", 6, 9), ("TE", 3, 6)):
            for k in range(n):
                name = f"{tn}-{p}{k}"
                scores[name] = np.maximum(rng.normal(mu / (1 + 0.5 * k), 5, sims), 0)
                pos[name], team[name], opp[name] = p, tn, on
    return tiny_pool(scores, pos, team, opp)


# ------------------------------------------------------------------ format
def test_format_counts_slots():
    assert UD.req == {"QB": 1, "RB": 1, "WR": 2, "TE": 1} and UD.n_flex == 1 and UD.rounds == 6
    assert UD.flex_pos == ("RB", "WR", "TE")
    sf = br.Format(12, ["QB", "RB", "RB", "WR", "WR", "TE", "SFLEX"], "dk")
    assert "QB" in sf.flex_pos and sf.rounds == 7
    with pytest.raises(SystemExit):
        br.Format(6, ["QB", "FLEX", "SFLEX"], "dk")


# ------------------------------------------------------------------ optimal rosters
def test_optimal_roster_picks_the_right_flex():
    pos = {"Q1": "QB", "Q2": "QB", "R1": "RB", "R2": "RB", "W1": "WR", "W2": "WR", "W3": "WR", "T1": "TE", "T2": "TE"}
    #        sim 0: RB2 is the flex   sim 1: WR3 is the flex   sim 2: TE2 is the flex
    scores = {"Q1": [20, 5, 20], "Q2": [10, 30, 10], "R1": [15, 15, 15], "R2": [14, 1, 1], "W1": [12, 12, 12],
              "W2": [11, 11, 11], "W3": [3, 10, 2], "T1": [9, 9, 9], "T2": [1, 1, 8]}
    pool = tiny_pool(scores, pos)
    opt, best = br.optimal_rosters(pool, UD)
    on = lambda s: {pool["name"][i] for i in np.flatnonzero(opt[:, s])}
    assert on(0) == {"Q1", "R1", "R2", "W1", "W2", "T1"}
    assert on(1) == {"Q2", "R1", "W1", "W2", "W3", "T1"}
    assert on(2) == {"Q1", "R1", "W1", "W2", "T1", "T2"}
    assert best.tolist() == [81.0, 87.0, 75.0]


def test_optimal_rosters_are_always_legal_and_best():
    pool = random_pool()
    opt, best = br.optimal_rosters(pool, UD)
    assert (opt.sum(0) == 6).all()
    for p, lo in (("QB", 1), ("RB", 1), ("WR", 2), ("TE", 1)):
        n = opt[pool["pos"] == p].sum(0)
        assert (n >= lo).all() and (n <= lo + (0 if p == "QB" else 1)).all()
    # no drafted roster can beat the best roster in any sim
    rosters = br.draft_rooms(pool, br.vorp_board(pool, UD), UD, 50, np.random.default_rng(3))
    tot = br.roster_totals(rosters.reshape(-1, 6), pool["X"])
    assert (tot <= best[None, :] + 1e-3).all()
    tab = br.optimal_table(pool, opt)
    assert abs(sum(t["opt"] for t in tab) - 6.0) < 1e-6
    assert all(t["opt_own_qb"] is None and t["opt_opp_qb"] is None for t, p in zip(tab, pool["pos"]) if p == "QB")
    assert all(0 <= t["top5"] <= 1 for t in tab)


def test_stack_partner_rate_rises_when_his_qb_hits():
    rng = np.random.default_rng(5)
    g = rng.normal(0, 1, 2000)                                   # shared game factor
    mk = lambda mu, w: np.maximum(mu + 6 * (w * g + (1 - w ** 2) ** 0.5 * rng.normal(0, 1, 2000)), 0)
    pos = {"Q1": "QB", "Q2": "QB", "W1": "WR", "W2": "WR", "W3": "WR", "W4": "WR", "R1": "RB", "R2": "RB", "T1": "TE", "T2": "TE"}
    team = {n: "AAA" for n in pos}
    team.update({"Q2": "BBB", "W3": "BBB", "W4": "BBB"})
    opp = {n: ("BBB" if team[n] == "AAA" else "AAA") for n in pos}
    scores = {"Q1": mk(18, 0.8), "Q2": mk(18, 0.0), "W1": mk(10, 0.8), "W2": mk(10, 0.0), "W3": mk(10, 0.0), "W4": mk(10, 0.0),
              "R1": mk(10, 0), "R2": mk(9, 0), "T1": mk(7, 0), "T2": mk(6, 0)}
    pool = tiny_pool(scores, pos, team, opp)
    opt, _ = br.optimal_rosters(pool, UD)
    tab = dict(zip(pool["name"], br.optimal_table(pool, opt)))
    assert tab["W1"]["opt_own_qb"] > tab["W1"]["opt"] + 0.05


# ------------------------------------------------------------------ ADP
def test_vorp_board_ranks_within_position_by_projection():
    pool = random_pool()
    board = br.vorp_board(pool, UD)
    assert sorted(board.tolist()) == list(range(1, len(board) + 1))
    for p in ("QB", "RB", "WR", "TE"):
        idx = np.flatnonzero(pool["pos"] == p)
        by_board, by_proj = idx[np.argsort(board[idx])], idx[np.argsort(-pool["proj"][idx], kind="stable")]
        assert by_board.tolist() == by_proj.tolist()


def test_salary_points_follow_salary_not_our_opinion():
    pool = random_pool()
    wr = np.flatnonzero(pool["pos"] == "WR")
    cheap, dear = wr[np.argmin(pool["salary"][wr])], wr[np.argmax(pool["salary"][wr])]
    pool["proj"][cheap] = pool["proj"][dear] + 5              # we love a cheap player; the market does not
    pts = br.salary_points(pool)
    assert pts[dear] > pts[cheap]
    assert (pts >= 0).all() and len(pts) == len(pool["name"])
    pool["salary_pts"] = pts
    board = br.vorp_board(pool, UD, "salary_pts")
    assert board[dear] < board[cheap]


def test_field_rarely_flexes_a_tight_end():
    pool = random_pool(teams=10)
    te = np.flatnonzero(pool["pos"] == "TE")
    pool["proj"][te] += 6                                      # tight ends rank high enough to tempt a second one
    adp = br.vorp_board(pool, UD)
    two_te = lambda pen: np.mean([(pool["pos"][ro] == "TE").sum() >= 2 for ro in
                                  br.draft_rooms(pool, adp, UD, 200, np.random.default_rng(6), te_flex=pen).reshape(-1, 6)])
    assert two_te(0.0) > 0.10 and two_te(40.0) < 0.5 * two_te(0.0)
    hero = br.draft_rooms(pool, adp, UD, 50, np.random.default_rng(6), te_flex=40.0, hero={"seat": 0, "board": adp, "stack_pull": 0})
    check_rosters(hero, pool, UD)


def test_read_adp_file(tmp_path):
    pool = random_pool()
    f = tmp_path / "adp.csv"
    with open(f, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["firstName", "lastName", "adp", "slotName"])
        w.writerow(["T3-WR0", "", "1.4", "WR"])
        w.writerow(["T0-QB0", "", "2.2", "QB"])
        w.writerow(["T1-RB0", "", "-", "RB"])            # undrafted
        w.writerow(["Nobody", "Here", "3.0", "WR"])
    adp, matched = br.read_adp_file(str(f), pool, br.vorp_board(pool, UD))
    assert matched == 2
    order = [pool["name"][i] for i in np.argsort(adp)]
    assert order[:2] == ["T3-WR0", "T0-QB0"]
    assert np.isfinite(adp).all() and len(set(adp.tolist())) == len(adp)
    bad = tmp_path / "bad.csv"
    bad.write_text("who,when\nx,1\n")
    with pytest.raises(SystemExit):
        br.read_adp_file(str(bad), pool, br.vorp_board(pool, UD))


# ------------------------------------------------------------------ drafts
def check_rosters(rosters, pool, fmt):
    R, T, n = rosters.shape
    assert T == fmt.teams and n == fmt.rounds
    for r in range(R):
        room = rosters[r].ravel()
        assert len(set(room.tolist())) == len(room), "a player was drafted twice in one room"
        for t in range(T):
            c = Counter(pool["pos"][rosters[r, t]].tolist())
            assert c["QB"] == 1 and c["RB"] >= 1 and c["WR"] >= 2 and c["TE"] >= 1 and sum(c.values()) == 6


def test_draft_rooms_fill_legal_rosters_and_are_repeatable():
    pool = random_pool()
    adp = br.vorp_board(pool, UD)
    a = br.draft_rooms(pool, adp, UD, 200, np.random.default_rng(11))
    b = br.draft_rooms(pool, adp, UD, 200, np.random.default_rng(11))
    assert (a == b).all()
    check_rosters(a, pool, UD)
    # with no noise and no stack lean the first pick is always the top of the board
    c = br.draft_rooms(pool, adp, UD, 20, np.random.default_rng(1), noise=0.0, stack_pull=0.0)
    assert (c[:, 0, 0] == int(np.argmin(adp))).all()
    assert (c == c[0]).all()


def test_snake_order():
    pool = random_pool()
    adp = br.vorp_board(pool, UD)
    c = br.draft_rooms(pool, adp, UD, 1, np.random.default_rng(1), noise=0.0, stack_pull=0.0)[0]
    # round 1 goes seat 1..6 down the board, round 2 comes back: seat 6 picks before seat 1
    assert adp[c[:, 0]].tolist() == sorted(adp[c[:, 0]].tolist())
    assert adp[c[5, 1]] < adp[c[0, 1]]


def test_stack_pull_makes_more_stacks():
    pool = random_pool(teams=10)
    adp = br.vorp_board(pool, UD)
    rate = lambda pull: np.mean([(br.structure(ro, pool)[0] or 0) >= 1 for ro in
                                 br.draft_rooms(pool, adp, UD, 300, np.random.default_rng(2), stack_pull=pull).reshape(-1, 6)])
    assert rate(12.0) > rate(0.0) + 0.05


def test_hero_seat_follows_his_own_board():
    pool = random_pool()
    adp = br.vorp_board(pool, UD)
    hero_board = adp.max() + 1 - adp                             # the field's board upside down
    worst = int(np.argmax(adp))
    ro = br.draft_rooms(pool, adp, UD, 40, np.random.default_rng(4), hero={"seat": 2, "board": hero_board, "stack_pull": 0})
    assert (ro[:, 2, 0] == worst).all()
    check_rosters(ro, pool, UD)


def test_structure():
    pos = {"Q": "QB", "W": "WR", "T": "TE", "R": "RB", "X": "WR", "Y": "WR"}
    team = {"Q": "AAA", "W": "AAA", "T": "AAA", "R": "AAA", "X": "BBB", "Y": "CCC"}
    opp = {"Q": "BBB", "W": "BBB", "T": "BBB", "R": "BBB", "X": "AAA", "Y": "DDD"}
    pool = tiny_pool({n: [1.0] for n in pos}, pos, team, opp)
    i = {n: k for k, n in enumerate(pool["name"])}
    assert br.structure([i["Q"], i["W"], i["T"], i["R"], i["Y"]], pool) == (2, False)      # the RB is not a stack piece
    assert br.structure([i["Q"], i["X"], i["Y"]], pool) == (0, True)
    assert br.structure([i["W"], i["X"]], pool) == (None, False)


# ------------------------------------------------------------------ field
def test_field_lines_and_rates():
    pool = random_pool(sims=400)
    rosters = br.draft_rooms(pool, br.vorp_board(pool, UD), UD, 400, np.random.default_rng(9))
    rep = br.field_report(pool, rosters, UD)
    assert rep["n_rosters"] == 2400
    assert abs(np.mean([s["top1"] for s in rep["seats"]]) - 0.01) < 0.002
    assert abs(np.mean([s["top01"] for s in rep["seats"]]) - 0.001) < 0.0006
    assert abs(sum(s["room_win"] for s in rep["seats"]) - 1.0) < 0.01
    assert abs(sum(s["share"] for s in rep["structures"]) - 1.0) < 1e-9
    assert rep["players"]["drafted"].max() <= 1 / 6 + 1e-9
    assert abs(rep["players"]["drafted"].sum() - 6.0) < 1e-9
    assert rep["avg_line01"] > rep["avg_line1"] > rep["avg_total"]
    # the best possible roster in a sim always clears that sim's top-0.1% line
    opt, best = br.optimal_rosters(pool, UD)
    assert (best >= rep["lines"][1] - 1e-3).all()


def test_half_factor():
    wr = {"position": "WR", "method": "sim", "components": {"stats": {"receptions": 6, "receiving_yards": 70, "receiving_tds": 0.5}}}
    qb = {"position": "QB", "method": "sim", "components": {"stats": {"passing_yards": 250, "passing_tds": 1.8, "interceptions": 0.6, "rushing_yards": 20}}}
    assert br.half_factor(wr, 16.5) == pytest.approx(13.0 / 16.5)
    assert br.half_factor(qb, 18.9) > 0.95
    assert br.half_factor({"position": "WR", "method": "baseline", "components": None}, 10) == br.HALF_DEFAULT["WR"]
    assert 0.4 <= br.half_factor(wr, 100) <= 1.0 and br.half_factor(wr, 5) == 1.0


def test_find_roster_checks_the_shape():
    pool = random_pool()
    good = ["T0-QB0", "T0-RB0", "T0-WR0", "T1-WR0", "T2-TE0", "T3-RB0"]
    assert len(br.find_roster(good, pool, UD)) == 6
    for bad in (good[:5], good[:5] + ["T1-QB0"], good[:5] + ["Nobody"], good[:5] + ["T0-QB0"]):
        with pytest.raises(SystemExit):
            br.find_roster(bad, pool, UD)


# ------------------------------------------------------------------ the whole job, week 3
def test_main_on_week3(db, monkeypatch, tmp_path):
    out = tmp_path / "br"
    js = tmp_path / "br.json"
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--format", "underdog", "--rooms", "300", "--hero", "--hero-rooms", "60", "--seed", "3",
                                    "--out-dir", str(out), "--json", str(js)], monkeypatch)
    assert rc == 0
    rows = list(csv.DictReader(open(out / "battle_royale_DK-2026-03-main_underdog_players.csv", encoding="utf-8")))
    assert len(rows) > 150 and {"player", "adp", "drafted", "optimal", "optimal_if_own_qb", "top1_when_rostered"} <= set(rows[0])
    assert abs(sum(float(r["optimal"]) for r in rows) - 6.0) < 0.01
    assert abs(sum(float(r["drafted"]) for r in rows) - 6.0) < 0.01
    assert max(float(r["drafted"]) for r in rows) <= 1 / 6 + 1e-3
    assert not any(r["pos"] == "DST" for r in rows)
    d = json.load(open(js))
    assert d["format"] == {"teams": 6, "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX"], "scoring": "half"}
    assert len(d["hero"]) == 6 and len(d["field"]["seats"]) == 6
    assert "DraftKings salaries" in d["meta"]["adp_line"]
    md = (out / "battle_royale_DK-2026-03-main_underdog.md").read_text(encoding="utf-8")
    assert "Optimal-roster table" in md and "Board tests" in md and "stand-in" in md


def test_main_dk_format_roster_and_adp_file(db, monkeypatch, tmp_path):
    board = [r for r in db.rows("slate_board") if r["position"] in ("QB", "RB", "WR", "TE") and (r["mean"] or 0) > 0]
    top = lambda pos, n: [r["player_name"] for r in sorted([b for b in board if b["position"] == pos], key=lambda r: -float(r["mean"]))[:n]]
    roster = top("QB", 1) + top("RB", 2) + top("WR", 2) + top("TE", 1)
    adp = tmp_path / "adp.csv"
    with open(adp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Player", "ADP"])
        for k, r in enumerate(sorted(board, key=lambda r: -float(r["mean"]))[:80]):
            w.writerow([r["player_name"], k + 1])
    js = tmp_path / "dk.json"
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--format", "underdog", "--scoring", "dk", "--rooms", "300", "--seed", "3", "--adp-file", str(adp),
                                    "--roster", ", ".join(roster), "--out-dir", str(tmp_path), "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert d["format"]["scoring"] == "dk" and d["hero"] is None
    assert d["roster"]["names"] == roster and 0 <= d["roster"]["top01"] <= d["roster"]["top1"] <= 1
    assert d["roster"]["top1"] > 0.01                 # the best projected player at every slot beats the field average
    assert "adp.csv" in d["meta"]["adp_line"]


def test_main_custom_format_and_bad_roster(db, monkeypatch, tmp_path):
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--teams", "12", "--slots", "QB,RB,RB,WR,WR,TE,FLEX", "--scoring", "dk",
                                    "--rooms", "100", "--seed", "1", "--out-dir", str(tmp_path)], monkeypatch)
    assert rc == 0
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--format", "underdog", "--adp-source", "proj", "--corr", "on", "--rooms", "100", "--seed", "1",
                                    "--out-dir", str(tmp_path / "p")], monkeypatch)
    assert rc == 0
    md = (tmp_path / "p" / "battle_royale_DK-2026-03-main_underdog.md").read_text(encoding="utf-8")
    assert "our own projection" in md and "Correlations calibrated" in md
    rows = list(csv.DictReader(open(tmp_path / "battle_royale_DK-2026-03-main_custom_pod12_players.csv", encoding="utf-8")))
    assert "our own projection" not in (tmp_path / "battle_royale_DK-2026-03-main_custom_pod12.md").read_text(encoding="utf-8")
    assert max(float(r["drafted"]) for r in rows) <= 1 / 12 + 1e-3
    assert abs(sum(float(r["optimal"]) for r in rows) - 7.0) < 0.01
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--format", "underdog", "--rooms", "50", "--roster", "Josh Allen", "--out-dir", str(tmp_path)], monkeypatch)
    assert rc == 1


# ------------------------------------------------------------------ boards on actual results
def test_check_on_week3(db, monkeypatch, tmp_path, capsys):
    import battle_royale_check as chk
    # the frozen slate has no graded results: give every player his sim mean as the "actual"
    sid = db.rows("slates")[0]["slate_id"]
    db.tables["slate_results"] = [{"slate_id": sid, "site_player_id": r["site_player_id"], "actual": r["mean"] or 0.0}
                                  for r in db.rows("slate_board")]
    js = tmp_path / "chk.json"
    rc = run_main("battle_royale_check", ["--season", "2026", "--weeks", "2-3", "--rooms", "200", "--hero-rooms", "30", "--out-dir", str(tmp_path),
                                          "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert [w["slate"] for w in d["weeks"]] == ["DK-2026-03-main"]            # week 2 is not in the fixture: skipped, not fatal
    by = {s["board"]: s for s in d["summary"]}
    assert set(by) == set(chk.BOARDS) and all(s["weeks"] == 1 for s in by.values())
    # when the "actual" IS our projection, drafting from our projection must beat drafting from salary
    assert by["Our projection"]["pts_vs_field"] > by["ADP exactly"]["pts_vs_field"]
    assert by["Our projection"]["pct"] > 0.5


# ------------------------------------------------------------------ DraftKings NFL: FLEX + a bench that takes any position
DK = br.Format(6, br.FORMATS["dk"]["slots"], "dk")


def test_dk_format_has_a_bench():
    assert DK.req == {"QB": 1, "RB": 1, "WR": 2, "TE": 1} and DK.n_flex == 1 and DK.n_bench == 1 and DK.rounds == 7
    assert DK.flex_pos == ("RB", "WR", "TE") and DK.positions == ["QB", "RB", "TE", "WR"]
    assert br.FORMATS["underdog"]["slots"] == ["QB", "RB", "WR", "WR", "TE", "FLEX"]


def test_dk_bench_two_quarterbacks_one_must_sit():
    pos = {"Q1": "QB", "Q2": "QB", "R1": "RB", "R2": "RB", "W1": "WR", "W2": "WR", "W3": "WR", "T1": "TE"}
    scores = {"Q1": [20, 5], "Q2": [10, 30], "R1": [15, 15], "R2": [2, 2], "W1": [12, 12], "W2": [11, 11], "W3": [1, 40], "T1": [9, 9]}
    pool = tiny_pool(scores, pos)
    i = {n: k for k, n in enumerate(pool["name"])}
    two_qb = [i[n] for n in ("Q1", "Q2", "R1", "W1", "W2", "W3", "T1")]
    ok = br.can_sit(np.array([two_qb]), pool, DK)[0]
    assert ok.tolist() == [True, True, False, False, False, False, False]                 # only a quarterback may sit
    # the better quarterback starts in each sim; W3's 1 point still counts in sim 0 (he is the flex)
    assert br.roster_scores(np.array([two_qb]), pool, DK)[0].tolist() == [68.0, 117.0]
    one_qb = [i[n] for n in ("Q1", "R1", "R2", "W1", "W2", "W3", "T1")]
    ok = br.can_sit(np.array([one_qb]), pool, DK)[0]
    assert ok.tolist() == [False, True, True, True, True, True, False]                    # not the QB, not the only TE
    assert br.roster_scores(np.array([one_qb]), pool, DK)[0].tolist() == [69.0, 92.0]      # W3 sits, then R2 sits
    assert br.find_roster(["Q1", "Q2", "R1", "W1", "W2", "W3", "T1"], pool, DK) and br.find_roster(["Q1", "R1", "R2", "W1", "W2", "W3", "T1"], pool, DK)
    with pytest.raises(SystemExit):                                                       # two QBs and two extras: eight players' worth
        br.find_roster(["Q1", "Q2", "R1", "R2", "W1", "W2", "W3"], pool, DK)


def check_dk_rosters(rosters, pool):
    for room in rosters:
        assert len(set(room.ravel().tolist())) == room.size
        for r in room:
            c = Counter(pool["pos"][r].tolist())
            assert sum(c.values()) == 7 and c["QB"] in (1, 2) and c["RB"] >= 1 and c["WR"] >= 2 and c["TE"] >= 1
            assert br.can_sit(np.array([r]), pool, DK).any()                              # a legal six always exists


def test_dk_rooms_draft_legal_rosters_and_bench_tests():
    pool = random_pool(teams=10)
    adp = br.vorp_board(pool, DK)
    ro = br.draft_rooms(pool, adp, DK, 150, np.random.default_rng(8))
    check_dk_rosters(ro, pool)
    sc = br.roster_scores(ro, pool, DK)
    _, best = br.optimal_rosters(pool, DK)
    assert (sc <= best[None, :] + 1e-3).all() and (sc <= br.roster_totals(ro.reshape(-1, 7), pool["X"]) + 1e-3).all()
    b = br.bench_value(pool, DK, ro)
    assert b["gain"] > 0 and 0 < b["swapped"] < 1 and 0 <= b["two_qb"] < 0.5
    # a hero who holds his bench and spends the last pick on a quarterback always ends with exactly two
    qb_first = np.argsort(np.argsort(-(pool["proj"] + 1000.0 * (pool["pos"] == "QB")))) + 1.0
    hero = br.draft_rooms(pool, adp, DK, 60, np.random.default_rng(8), hero={"seat": 3, "board": adp, "stack_pull": 0, "last_board": qb_first, "hold_bench": True})
    assert all((pool["pos"][r] == "QB").sum() == 2 and pool["pos"][r[6]] == "QB" for r in hero[:, 3])
    check_dk_rosters(hero, pool)
    rep = br.field_report(pool, ro, DK)
    tests = br.hero_tests(pool, adp, DK, rep, np.ones(len(adp)) / len(adp), np.random.default_rng(1), 10, 1.0, 3.0)
    assert len(tests) == 10 and sum("seventh pick" in t["test"] for t in tests) == 4


def test_read_dk_rank_and_fetch_snake(tmp_path, monkeypatch):
    import fetch_dk_salaries as fds
    pool = random_pool()
    names = pool["name"]
    def snake_csv(rows):
        return "Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame\n" + "".join(
            f"{p},{n} (1),{n},1,X,{k},G,T,1\n" for n, p, k in rows)
    main = snake_csv([(names[5], "WR", 1), (names[0], "QB", 2), ("Somebody Else", "WR", 3), (names[9], "RB", 7)])
    week = snake_csv([(n, "WR", k + 1) for k, n in enumerate(names)] + [(f"Stranger {k}", "WR", 900 + k) for k in range(40)])
    f = tmp_path / "snake.csv"
    f.write_text(main)
    adp, matched = br.read_dk_rank(str(f), pool, br.vorp_board(pool, DK))
    assert matched == 3 and adp[5] == 1 and adp[0] == 2 and adp[9] == 3                    # re-ranked among the pool
    assert sorted(adp.tolist()) == list(range(1, len(names) + 1))
    lobby = {"GameTypes": [{"GameTypeId": 1, "Name": "Classic"}, {"GameTypeId": 189, "Name": "Snake"}, {"GameTypeId": 192, "Name": "Snake Showdown"}],
             "DraftGroups": [{"DraftGroupId": 1, "GameTypeId": 1}, {"DraftGroupId": 20, "GameTypeId": 189}, {"DraftGroupId": 21, "GameTypeId": 189},
                             {"DraftGroupId": 22, "GameTypeId": 192}]}
    files = {20: week, 21: snake_csv([(n, "WR", k + 1) for k, n in enumerate(names)])}
    monkeypatch.setattr(fds, "lobby", lambda sport="NFL": lobby)
    monkeypatch.setattr(fds, "fetch", lambda url, timeout=60: files[int(url.rsplit("=", 1)[1])].encode())
    got = br.fetch_snake_csv("NFL", names, tmp_path / "out.csv")
    assert got and Path(got).read_text() == files[21]                                     # same players, fewer strangers
    files[21] = snake_csv([("Nobody", "WR", 1)]); files[20] = snake_csv([("Nobody Two", "WR", 1)])
    assert br.fetch_snake_csv("NFL", names, tmp_path / "out2.csv") is None


def test_main_dk_format_on_week3(db, monkeypatch, tmp_path):
    board = sorted([r for r in db.rows("slate_board") if r["position"] in ("QB", "RB", "WR", "TE") and (r["mean"] or 0) > 0], key=lambda r: -float(r["salary"] or 0))
    snake = tmp_path / "DKSnake.csv"
    with open(snake, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Position", "Name + ID", "Name", "ID", "Roster Position", "Salary", "Game Info", "TeamAbbrev", "AvgPointsPerGame"])
        for k, r in enumerate(board):
            w.writerow([r["position"], r["player_name"], r["player_name"], k, "X", k + 1, "G", r["team"], 1])
    js = tmp_path / "dk.json"
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--adp-source", "dk", "--snake", str(snake), "--pod", "12", "--rooms", "150",
                                    "--hero", "--hero-rooms", "20", "--seed", "3", "--out-dir", str(tmp_path), "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert d["format"] == {"teams": 12, "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX", "BENCH"], "scoring": "dk"}
    assert "default draft rank" in d["meta"]["adp_line"] and len(d["hero"]) == 10 and d["field"]["bench"]["gain"] > 0
    rows = list(csv.DictReader(open(tmp_path / "battle_royale_DK-2026-03-main_dk_pod12_players.csv", encoding="utf-8")))
    assert abs(sum(float(r["optimal"]) for r in rows) - 6.0) < 0.01 and abs(sum(float(r["drafted"]) for r in rows) - 7.0) < 0.01
    assert max(float(r["drafted"]) for r in rows) <= 1 / 12 + 1e-3
    top = min(rows, key=lambda r: float(r["adp"]))
    assert top["player"] == board[0]["player_name"]                                       # ADP follows the Snake file's rank
    md = (tmp_path / "battle_royale_DK-2026-03-main_dk_pod12.md").read_text(encoding="utf-8")
    assert "## The bench" in md and "seventh pick = a second quarterback" in md


# ------------------------------------------------------------------ contest prizes
def test_payout_vector_matches_the_opening_drive_table():
    c = br.make_contest("opening-drive")
    pay = c["pay"]
    assert len(pay) == 11800 and pay.sum() == 200000 and c["prizes"] == 200000 and c["paid"] == 2766
    assert pay[0] == 50000 and pay[4] == 4000 and pay[5] == pay[6] == 2000 and pay[2765] == 30 and pay[2766] == 0
    assert br.payout_vector(10, "1:5, 2-3:2").tolist() == [5, 2, 2, 0, 0, 0, 0, 0, 0, 0]
    assert br.payout_vector(2, "1:5,2-9:1").tolist() == [5, 1]                 # places beyond the contest are dropped
    assert br.make_contest() is None
    custom = br.make_contest(fee=5, entries=100, payouts="1:200,2-10:20")
    assert custom["prizes"] == 380 and custom["paid"] == 10
    for bad in (dict(fee=5, payouts="1:10"), dict(entries=10, payouts="1:10")):
        with pytest.raises(SystemExit):
            br.make_contest(**bad)
    with pytest.raises(SystemExit):
        br.payout_vector(10, "3-1:5")


def test_payouts_for_places_and_scaling():
    # same size field and contest: each place gets its own prize, and the field gets back exactly the prize pool
    field = np.sort(np.array([[10.0], [20.0], [30.0], [40.0]], dtype=np.float32), axis=0)
    pay4 = np.array([8.0, 4.0, 2.0, 0.0])
    own = br.payouts_for(field, field, pay4)
    assert own.tolist() == [0.0, 2.0, 4.0, 8.0] and own.sum() == pay4.sum()
    got = br.payouts_for(np.array([[45.0], [40.0], [35.0], [25.0], [5.0]], dtype=np.float32), field, pay4)
    assert got.tolist() == [8.0, 8.0, 4.0, 2.0, 0.0]
    # rosters level on points split the places they cover
    tied = np.sort(np.array([[10.0], [30.0], [30.0], [40.0]], dtype=np.float32), axis=0)
    assert br.payouts_for(tied, tied, pay4).tolist() == [0.0, 3.0, 3.0, 8.0]
    assert br.payouts_for(np.array([[30.0]], dtype=np.float32), tied, pay4).tolist() == [3.0]
    # a 4-roster field standing in for an 8-entry contest: each simulated place is two contest places, averaged
    pay8 = np.array([100.0, 60.0, 20.0, 10.0, 6.0, 4.0, 0.0, 0.0])
    assert br.resample_pay(pay8, 4).tolist() == [80.0, 15.0, 5.0, 0.0]
    assert br.payouts_for(field, field, pay8).mean() == pytest.approx(pay8.sum() / 8)
    # a bigger field than the contest: still the same average prize per entry
    for m in (3, 5, 16, 1000):
        assert br.resample_pay(pay8, m).mean() == pytest.approx(pay8.sum() / 8)
    assert br.resample_pay(br.make_contest("opening-drive")["pay"], 15000)[0] == pytest.approx(50000.0)


def test_field_report_with_a_contest_pays_out_the_prize_pool():
    pool = random_pool(teams=10)
    c = br.make_contest("opening-drive")
    ro = br.draft_rooms(pool, br.vorp_board(pool, DK), DK, 400, np.random.default_rng(8))
    rep = br.field_report(pool, ro, DK, c)
    fair = c["prizes"] / c["entries"]
    assert abs(rep["avg_payout"] - fair) / fair < 0.01                      # the simulated field gets back the prize pool
    assert abs(np.mean([s["payout"] for s in rep["seats"]]) - fair) / fair < 0.01
    assert rep["sorted"].shape == (2400, pool["X"].shape[1]) and (np.diff(rep["sorted"], axis=0) >= 0).all()
    assert np.nanmax(rep["players"]["payout"]) > fair > np.nanmin(rep["players"]["payout"])
    _, best = br.optimal_rosters(pool, DK)
    top = br.payouts_for(best[None, :] + 1.0, rep["sorted"], c["pay"])[0]     # beating everyone every time: the top block of places
    assert top == pytest.approx(br.resample_pay(c["pay"], 2400)[0]) and 15000 < top < 50000
    none = br.field_report(pool, ro, DK)
    assert none["avg_payout"] is None and none["sorted"] is None and none["seats"][0]["payout"] is None
    assert np.allclose(none["lines"][0], rep["lines"][0])                   # the lines do not depend on the contest
    tests = br.hero_tests(pool, br.vorp_board(pool, DK), DK, rep, np.ones(len(pool["name"])), np.random.default_rng(1), 10, 1.0, 3.0, contest=c)
    assert all(t["payout"] is not None and t["payout"] >= 0 for t in tests)


def test_main_with_the_opening_drive_contest(db, monkeypatch, tmp_path):
    board = [r for r in db.rows("slate_board") if r["position"] in ("QB", "RB", "WR", "TE") and (r["mean"] or 0) > 0]
    top = lambda pos, n: [r["player_name"] for r in sorted([b for b in board if b["position"] == pos], key=lambda r: -float(r["mean"]))[:n]]
    roster = top("QB", 1) + top("RB", 2) + top("WR", 3) + top("TE", 1)
    js = tmp_path / "c.json"
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--contest", "opening-drive", "--rooms", "200", "--hero", "--hero-rooms", "15",
                                    "--roster", ", ".join(roster), "--seed", "3", "--out-dir", str(tmp_path), "--json", str(js)], monkeypatch)
    assert rc == 0
    d = json.load(open(js))
    assert d["meta"]["contest"]["fee"] == 20 and d["meta"]["contest"]["first"] == 50000 and d["meta"]["contest"]["min_cash"] == 30
    assert abs(d["field"]["avg_payout"] - 200000 / 11800) < 1.0
    assert d["roster"]["payout"] > 200000 / 11800                              # the best projected player at every spot
    assert all(h["payout"] is not None for h in d["hero"]) and all(s["payout"] is not None for s in d["field"]["seats"])
    rows = list(csv.DictReader(open(tmp_path / "battle_royale_DK-2026-03-main_dk_players.csv", encoding="utf-8")))
    assert "payout_when_rostered" in rows[0] and any(r["payout_when_rostered"] for r in rows)
    md = (tmp_path / "battle_royale_DK-2026-03-main_dk.md").read_text(encoding="utf-8")
    assert "Opening Drive" in md and "Avg prize" in md and "DraftKings' cut" in md and "$16.95" in md
    assert "Success measure" in md and "1 in 3,933" in md and "Top-3 finish" in md and "Duplicated" in md
    assert abs(d["field"]["avg_podium"] - 3 / 11800) < 2e-5 and 0 <= d["field"]["dup"]["share"] <= 1
    assert all(h["podium"] is not None and 0 <= h["dup"] <= 1 for h in d["hero"]) and d["roster"]["twins"] >= 0
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--fee", "5", "--entries", "1000", "--payouts", "1:1000,2-100:20", "--rooms", "100",
                                    "--seed", "3", "--out-dir", str(tmp_path / "x")], monkeypatch)
    assert rc == 0 and "custom contest" in (tmp_path / "x" / "battle_royale_DK-2026-03-main_dk.md").read_text(encoding="utf-8")


def test_duplicates_and_hero_controls():
    pool = random_pool(teams=10)
    adp = br.vorp_board(pool, DK)
    same = np.array([[0, 1, 2, 3, 4, 5, 6], [6, 5, 4, 3, 2, 1, 0], [0, 1, 2, 3, 4, 5, 7]])
    d = br.duplicate_stats(same, entries=3)
    assert d["twins"] == pytest.approx(2 / 3) and 0 < d["share"] < 1          # two of three are the same seven
    cnt = (Counter(br.roster_keys(same)), 3)
    assert br.duplicate_stats(np.array([[3, 2, 1, 0, 6, 5, 4]]), 300, cnt)["twins"] == pytest.approx(200.0)
    assert br.duplicate_stats(np.array([[9, 2, 1, 0, 6, 5, 4]]), 300, cnt)["twins"] == 0.0
    rng = lambda: np.random.default_rng(4)
    pos = pool["pos"]
    qb_r1 = br.draft_rooms(pool, adp, DK, 40, rng(), hero={"seat": 2, "board": adp, "stack_pull": 0, "force_by": {"QB": 0}})[:, 2, :]
    assert (pos[qb_r1[:, 0]] == "QB").all()
    qb_late = br.draft_rooms(pool, adp, DK, 40, rng(), hero={"seat": 2, "board": adp, "stack_pull": 0, "not_before": {"QB": 5}})[:, 2, :]
    assert (pos[qb_late[:, :5]] != "QB").all() and (pos[qb_late] == "QB").any(1).all()
    worst_first = adp.max() + 1 - adp
    free = br.draft_rooms(pool, adp, DK, 40, rng(), hero={"seat": 2, "board": worst_first, "stack_pull": 0})[:, 2, :]
    held = br.draft_rooms(pool, adp, DK, 40, rng(), hero={"seat": 2, "board": worst_first, "stack_pull": 0, "reach": 5})[:, 2, :]
    assert adp[free[:, 0]].min() > 60 and (adp[held[:, 0]] <= 3 + 5).all()      # seat 3 picks third: nobody past ADP 8
    back = br.draft_rooms(pool, adp, DK, 150, rng(), hero={"seat": 2, "board": adp, "stack_pull": 0, "bring_pull": 40.0})[:, 2, :]
    none = br.draft_rooms(pool, adp, DK, 150, rng(), hero={"seat": 2, "board": adp, "stack_pull": 0})[:, 2, :]
    share = lambda ro: np.mean([br.structure(r, pool)[1] for r in ro])
    assert share(back) > share(none) + 0.2
    seen = []
    def fn(ctx, avail, ok, mine):
        seen.append((ctx["rnd"], len(mine), int(ok.sum())))
        return int(np.flatnonzero(ok)[-1])                                     # the last eligible player
    eng = br.draft_rooms(pool, adp, DK, 5, rng(), hero={"seat": 0, "board": adp, "fn": fn})
    assert len(seen) == 35 and all(r == n for r, n, _ in seen) and all(len(set(room.ravel().tolist())) == 42 for room in eng)


# ------------------------------------------------------------------ questionable players
def inj_row(pid, name, pos="WR", status="Q", report=None, practice=None, mean=10.0, props=None):
    return {"site_player_id": pid, "player_name": name, "position": pos, "team": "AAA", "opponent": "BBB", "status": status,
            "injury_report": report, "practice_status": practice, "mean": mean, "salary": 5000, "props": props}


def test_play_chance_by_tag_and_practice():
    assert br.play_chance("Q", "Full Participation in Practice") == 0.91
    assert br.play_chance("Q", "Limited Participation in Practice") == 0.68
    assert br.play_chance("Q", "Did Not Participate In Practice") == 0.53
    assert br.play_chance("Q", "") == 0.70 and br.play_chance("D") == 0.02
    assert br.play_chance("O") == 0.0 and br.play_chance("IR") == 0.0 and br.play_chance("") == 1.0
    assert br.play_chance("Q", "Full Participation in Practice", {"Q": 0.5}) == 0.5          # --play wins over practice
    assert br.worst("Q", "OUT") == "OUT" and br.worst("", "Q") == "Q" and br.worst("D", "Q") == "D" and br.worst() == ""
    assert br.status_of({"status": "Q", "injury_report": "Out"}) == "OUT"                     # DraftKings lags the report
    assert br.parse_play("Q=0.6, D=0") == {"Q": 0.6, "D": 0.0}
    assert br.parse_play_players("Mike Evans=0.95; Brock Bowers=0") == {br.norm_name("Mike Evans"): 0.95, br.norm_name("Brock Bowers"): 0.0}


def test_if_plays_removes_the_stored_sit_outs_once():
    rng = np.random.default_rng(0)
    played = rng.uniform(5, 25, 2000).astype(np.float32)
    x = played.copy()
    x[:300] = 0                                                       # simulate.py sat him in 15% (Q, limited practice)
    rows = [inj_row("q", "Hurt Guy", practice="Limited Participation in Practice", mean=float(x.mean())),
            inj_row("h", "Healthy Guy", status=None, mean=12.0)]
    m = {"q": x.copy(), "h": np.full(2000, 12.0, dtype=np.float32)}
    done = br.if_plays(rows, m)
    assert done == {"q"} and (m["q"] == 0).sum() == 0
    assert rows[0]["_sat_up"].sum() == 300 and rows[0]["_sat_up"][:300].all()
    assert abs(rows[0]["mean"] - played.mean()) < 0.6 and rows[1]["_sat_up"] is None
    before = m["q"].copy()
    br.if_plays(rows, m)                                              # second call: untouched
    assert (m["q"] == before).all()


def test_props_blend_no_longer_lifts_a_questionable_player():
    """A prop is an if-he-plays number. Before, a Q player's sit-out zeros made his mean look low against it and the
    blend scaled his played draws up; now the blend compares like with like and the sit-outs go back afterwards."""
    played = np.full(1000, 15.0, dtype=np.float32)
    x = played.copy(); x[:150] = 0                                    # stored mean 12.75
    rows = [inj_row("q", "Hurt Guy", practice="Limited Participation in Practice", mean=float(x.mean()), props=15.0)]
    m = {"q": x}
    br.if_plays(rows, m)
    bl.apply_props(rows, m, 0.6)
    assert abs(rows[0]["mean"] - 15.0) < 1e-4 and abs(float(m["q"].max()) - 15.0) < 1e-4
    pool = br.make_pool(rows, m, br.Format(6, br.FORMATS["dk"]["slots"], "dk"))
    assert pool["play"][0] == 0.68 and abs(pool["proj"][0] - 15.0 * br.ROLE_IF_PLAYS * 0.68) < 1e-6
    assert abs((pool["X"][0] == 0).mean() - 0.32) < 0.04 and abs(pool["proj_play"][0] - 15.0 * br.ROLE_IF_PLAYS) < 1e-6


def test_apply_injuries_sits_him_in_the_stored_sit_outs_first_and_takes_draftkings_tags():
    S = 4000
    x = np.full(S, 10.0, dtype=np.float32); x[:S // 10] = 0            # simulate.py: 90% (generic Q)
    rows = [inj_row("q", "Hurt Guy", mean=float(x.mean())), inj_row("h", "Healthy Guy", status=None, mean=8.0)]
    m = {"q": x, "h": np.full(S, 8.0, dtype=np.float32)}
    br.if_plays(rows, m)
    fmt = br.Format(6, br.FORMATS["dk"]["slots"], "dk")
    pool = br.make_pool(rows, m, fmt)
    sit = pool["X"][0] == 0
    assert sit[:S // 10].all() and abs(sit.mean() - 0.30) < 0.03      # all of the stored sit-outs, then more at random
    assert (pool["X"][1] == 8.0).all() and pool["play"][1] == 1.0
    again = br.apply_injuries(dict(pool))                              # idempotent
    assert (again["X"] == pool["X"]).all()
    late = br.apply_injuries(pool, {(br.norm_name("Hurt Guy"), "WR"): "O", (br.norm_name("Healthy Guy"), "WR"): "Q"})
    assert (late["X"][0] == 0).all() and late["proj"][0] == 0 and late["status"][0] == "O"
    assert late["status"][1] == "Q" and abs(late["play"][1] - 0.70) < 1e-9
    named = br.make_pool(rows, m, fmt, play_players={br.norm_name("Hurt Guy"): 1.0})
    assert (named["X"][0] == 10.0).all() and named["play"][0] == 1.0  # news says he plays: full value
    rows2 = [dict(r) for r in rows]
    up = br.make_pool(rows2, m, fmt, play={"Q": 0.95})
    sit = up["X"][0] == 0
    assert abs(sit.mean() - 0.05) < 0.02 and sit[:S // 10].sum() == sit.sum()   # fewer sit-outs: only stored ones


def test_snake_status(tmp_path):
    p = tmp_path / "snake.csv"
    p.write_text("Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame,Status\n"
                 "WR,A (1),Christian Watson,1,FLEX/WR/TE/BENCH,11,GB@CHI 12/06/2026 01:00PM ET,GB,10,Q\n"
                 "RB,B (2),Some Back,2,FLEX/RB/BENCH,40,GB@CHI 12/06/2026 01:00PM ET,CHI,8,O\n"
                 "TE,C (3),Fine Guy,3,FLEX/WR/TE/BENCH,50,GB@CHI 12/06/2026 01:00PM ET,CHI,8,\n", encoding="utf-8")
    st = br.snake_status(str(p))
    assert st[(br.norm_name("Christian Watson"), "WR")] == "Q" and st[(br.norm_name("Some Back"), "RB")] == "O"
    assert st[(br.norm_name("Fine Guy"), "TE")] == "" and br.snake_status(None) == {}


def test_main_reports_questionable_players_on_week3(db, monkeypatch, tmp_path):
    out = tmp_path / "br"
    rc = run_main("battle_royale", ["--slate-key", "DK-2026-03-main", "--rooms", "200", "--seed", "3", "--out-dir", str(out),
                                    "--play-player", "Malik Nabers=1"], monkeypatch)
    assert rc == 0
    rows = {r["player"]: r for r in csv.DictReader(open(out / "battle_royale_DK-2026-03-main_dk_players.csv", encoding="utf-8"))}
    w = rows["Jaylen Warren"]                                        # Q, limited practice
    assert w["status"] == "Q" and float(w["play"]) == 0.68
    assert abs(float(w["proj"]) - 0.68 * float(w["proj_if_plays"])) < 0.05
    assert float(rows["Malik Nabers"]["play"]) == 1.0                # named from the news
    assert "Daniels" not in " ".join(rows)                           # doubtful + ruled out: never in the pool
    md = (out / "battle_royale_DK-2026-03-main_dk.md").read_text(encoding="utf-8")
    assert "## Questionable and doubtful players" in md and "| Jaylen Warren | RB | PIT | Q | 68% |" in md


def test_stale_draftkings_ir_yields_to_an_official_questionable():
    """PR 18 for the Battle Royale: DraftKings' early-week IR tag no longer zeroes a player this week's official report
    lists as Questionable (in our data or in the Snake pool's tags). A real IR with no report row still sits him."""
    S = 2000
    rows = [inj_row("q", "Back Off Ir", status="IR", mean=10.0), inj_row("i", "Real Ir", status="IR", mean=9.0)]
    rows[0]["injury_report"], rows[1]["injury_report"] = "Questionable", None
    assert br.status_of(rows[0]) == "Q" and br.status_of(rows[1]) == "IR"
    assert br.resolve("IR", "Q") == "Q" and br.resolve("IR", "") == "IR" and br.resolve("Q", "OUT") == "OUT"
    m = {"q": np.full(S, 10.0, dtype=np.float32), "i": np.full(S, 9.0, dtype=np.float32)}
    br.if_plays(rows, m)
    fmt = br.Format(6, br.FORMATS["dk"]["slots"], "dk")
    pool = br.make_pool(rows, m, fmt)
    assert pool["name"] == ["Back Off Ir"]                               # the real IR is not in the pool
    assert pool["status"][0] == "Q" and abs(pool["play"][0] - br.PLAY["Q"]) < 1e-9
    late = br.apply_injuries(pool, {(br.norm_name("Back Off Ir"), "WR"): "IR"})  # the Snake pool still says IR
    assert late["status"][0] == "Q" and late["play"][0] > 0 and late["proj"][0] > 0
    out = br.apply_injuries(pool, {(br.norm_name("Back Off Ir"), "WR"): "O"})    # ruled out later: still zero
    assert out["proj"][0] == 0

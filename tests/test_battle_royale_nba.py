"""NBA Battle Royale (DraftKings): the bench rule in the core module and the NBA job, offline."""
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

import battle_royale as br
from sports import battle_royale_nba as nb

NBA_FIX = Path(__file__).parent / "fixtures" / "nba"
NBA_DK = NBA_FIX / "DKSalaries_NBA_2026-10-21.csv"
NBA_PROPS = NBA_FIX / "props_2026-10-21.json"
FMT = br.Format(6, nb.SLOTS, "dk")


def tiny(scores, pos):
    names = list(scores)
    X = np.array([scores[n] for n in names], dtype=np.float32)
    return {"id": names, "name": names, "pos": np.array([pos[n] for n in names]), "team": np.array(["AAA"] * len(names)),
            "opp": np.array(["BBB"] * len(names)), "team_code": np.zeros(len(names), dtype=int), "n_teams": 2,
            "proj": X.mean(1).astype(np.float64), "p90": np.percentile(X, 90, axis=1), "p25": np.percentile(X, 25, axis=1), "X": X,
            "status": [""] * len(names), "sit": np.zeros(len(names)), "rank": np.arange(1, len(names) + 1, dtype=float),
            "salary": np.zeros(len(names)), "src": [""] * len(names), "if_plays": X.mean(1).astype(np.float64)}


def random_pool(seed=1, sims=300, n_g=40, n_fc=50):
    rng = np.random.default_rng(seed)
    scores, pos = {}, {}
    for p, n in (("G", n_g), ("FC", n_fc)):
        for k in range(n):
            scores[f"{p}{k}"] = np.maximum(rng.normal(45 - 0.7 * k, 9, sims), 0)
            pos[f"{p}{k}"] = p
    pool = tiny(scores, pos)
    pool["rank"] = nb.rank_board(pool["proj"])
    return pool


# ------------------------------------------------------------------ format and scoring
def test_format_with_util_and_bench():
    assert FMT.req == {"G": 2, "FC": 2} and FMT.n_flex == 2 and FMT.n_bench == 1 and FMT.draft_flex == 3 and FMT.rounds == 7
    assert set(FMT.flex_pos) == {"G", "FC"} and FMT.positions == ["FC", "G"]
    nfl = br.Format(6, ["QB", "RB", "WR", "WR", "TE", "FLEX"], "half")
    assert nfl.n_bench == 0 and nfl.draft_flex == nfl.n_flex == 1                 # the NFL format is unchanged
    with pytest.raises(SystemExit):
        br.Format(6, ["G", "G", "BENCH", "BENCH"], "dk")
    mixed = br.Format(6, ["QB", "RB", "FLEX", "BENCH"], "dk")                    # a restricted flex plus a bench is legal (NFL)
    assert mixed.flex_pos == ("RB", "WR", "TE") and mixed.n_bench == 1


def test_bench_drops_the_lowest_player_who_may_sit():
    pos = {"g1": "G", "g2": "G", "g3": "G", "f1": "FC", "f2": "FC", "f3": "FC", "f4": "FC", "f5": "FC"}
    #                      sim 0: g3 is lowest      sim 1: g1 is lowest      sim 2: f1 is lowest
    scores = {"g1": [30, 5, 30], "g2": [25, 25, 25], "g3": [4, 40, 40], "f1": [20, 20, 3], "f2": [21, 21, 21], "f3": [22, 22, 22],
              "f4": [23, 23, 23], "f5": [50, 50, 50]}
    pool = tiny(scores, pos)
    i = {n: k for k, n in enumerate(pool["name"])}
    three_g = [i[n] for n in ("g1", "g2", "g3", "f1", "f2", "f3", "f4")]
    assert br.roster_scores(np.array([three_g]), pool, FMT)[0].tolist() == [141.0, 151.0, 161.0]     # total minus the lowest
    two_g = [i[n] for n in ("g1", "g2", "f1", "f2", "f3", "f4", "f5")]
    # both guards must start: the lowest forward sits even when a guard scored less
    assert br.roster_scores(np.array([two_g]), pool, FMT)[0].tolist() == [171.0, 146.0, 171.0]
    ok = br.can_sit(np.array([two_g, three_g]), pool, FMT)
    assert ok[0].tolist() == [False, False, True, True, True, True, True] and ok[1].all()
    # no bench in the format: plain total
    nfl_like = br.Format(6, ["G", "G", "FC", "FC", "UTIL", "UTIL", "UTIL"], "dk")
    assert br.roster_scores(np.array([three_g]), pool, nfl_like)[0].tolist() == [145.0, 156.0, 164.0]


def test_optimal_six_and_bench_score_never_beats_it():
    pool = random_pool()
    opt, best = br.optimal_rosters(pool, FMT)
    assert (opt.sum(0) == 6).all()
    assert (opt[pool["pos"] == "G"].sum(0) >= 2).all() and (opt[pool["pos"] == "FC"].sum(0) >= 2).all()
    rosters = br.draft_rooms(pool, nb.rank_board(pool["rank"], descending=False), FMT, 60, np.random.default_rng(2), stack_pull=0.0, te_flex=0.0)
    sc = br.roster_scores(rosters, pool, FMT)
    assert (sc <= best[None, :] + 1e-3).all()
    assert (sc <= br.roster_totals(rosters.reshape(-1, 7), pool["X"]) + 1e-3).all()


# ------------------------------------------------------------------ drafts
def test_rooms_draft_seven_legal_players():
    pool = random_pool()
    adp = nb.rank_board(pool["rank"], descending=False)
    ro = br.draft_rooms(pool, adp, FMT, 150, np.random.default_rng(5), stack_pull=0.0, te_flex=0.0)
    assert ro.shape == (150, 6, 7)
    for room in ro:
        assert len(set(room.ravel().tolist())) == 42
        for r in room:
            c = Counter(pool["pos"][r].tolist())
            assert c["G"] >= 2 and c["FC"] >= 2
    big = br.draft_rooms(pool, adp, br.Format(12, nb.SLOTS, "dk"), 20, np.random.default_rng(5), stack_pull=0.0, te_flex=0.0)
    assert big.shape == (20, 12, 7) and all(len(set(room.ravel().tolist())) == 84 for room in big)


def test_hero_last_pick_uses_its_own_board():
    pool = random_pool()
    adp = nb.rank_board(pool["rank"], descending=False)
    worst_first = nb.rank_board(pool["proj"], descending=False)                # the worst player first
    ro = br.draft_rooms(pool, adp, FMT, 40, np.random.default_rng(3), stack_pull=0.0, te_flex=0.0,
                        hero={"seat": 1, "board": adp, "stack_pull": 0.0, "last_board": worst_first})
    last = ro[:, 1, 6]
    worst = {p: pool["proj"][pool["pos"] == p].min() for p in ("G", "FC")}
    # the seventh pick came off the other board: the worst player at whichever position was taken
    assert all(pool["proj"][i] == worst[pool["pos"][i]] for i in last)
    assert (pool["proj"][ro[:, 1, :6]] > np.percentile(pool["proj"], 40)).all()  # the first six did not


def test_rank_board():
    assert nb.rank_board([3.0, 9.0, 5.0]).tolist() == [3.0, 1.0, 2.0]
    assert nb.rank_board([3.0, 9.0, 5.0], descending=False).tolist() == [1.0, 3.0, 2.0]
    assert nb.rank_board([5.0, 5.0, 1.0], tie=np.array([2.0, 1.0, 0.0])).tolist() == [2.0, 1.0, 3.0]


# ------------------------------------------------------------------ pool
def snake_from_classic(path, tmp_path, status=None):
    """A Snake-pool file the way DraftKings exports it: G or F/C per player, Salary = default rank, a Status column."""
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    rows.sort(key=lambda r: -float(r["Salary"]))
    out = tmp_path / "snake.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Position", "Name + ID", "Name", "ID", "Roster Position", "Salary", "Game Info", "TeamAbbrev", "AvgPointsPerGame", "Status", "Starting"])
        for k, r in enumerate(rows):
            first = r["Position"].split("/")[0]
            rp = "G/UTIL/BENCH" if first in ("PG", "SG") else "UTIL/F/C/BENCH"
            w.writerow([first, r["Name + ID"], r["Name"], str(int(r["ID"]) + 500000), rp, k + 1, r["Game Info"], r["TeamAbbrev"], r["AvgPointsPerGame"],
                        (status or {}).get(r["Name"], ""), ""])
    return out, rows


def test_make_pool_statuses_positions_and_rank(tmp_path):
    rows = list(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")))
    top = sorted(rows, key=lambda r: -float(r["Salary"]))
    out_name, q_name, d_name, fixed = top[0]["Name"], top[1]["Name"], top[2]["Name"], top[3]["Name"]
    snake, _ = snake_from_classic(NBA_DK, tmp_path, {out_name: "OUT", q_name: "Q", d_name: "D"})
    ps = [{"name": r["Name"], "uuid": r["ID"], "team": r["TeamAbbrev"], "opp": "X", "proj": 30.0, "salary": float(r["Salary"]), "pos_str": r["Position"]} for r in rows]
    D = np.full((len(ps), 4000), 30.0, dtype=np.float32)
    pool = nb.make_pool(ps, D, rows, nb.read_csv(snake), nb.parse_sit(""), {nb.norm_name(fixed): 0.0}, [top[4]["Name"]], np.random.default_rng(0))
    idx = {n: k for k, n in enumerate(pool["name"])}
    assert out_name not in idx and top[4]["Name"] not in idx and len(idx) == len(rows) - 2
    zero = lambda n: float((pool["X"][idx[n]] == 0).mean())
    assert abs(zero(q_name) - 0.40) < 0.03 and abs(zero(d_name) - 0.80) < 0.03 and zero(fixed) == 0.0
    assert abs(zero(top[6]["Name"]) - 0.02) < 0.01
    assert pool["proj"][idx[q_name]] == pytest.approx(30 * (1 - zero(q_name)), rel=1e-4) and pool["if_plays"][idx[q_name]] == 30.0
    assert pool["rank"][idx[q_name]] == 2 and pool["rank"][idx[d_name]] == 3
    for r in rows:
        if r["Name"] in idx:
            assert pool["pos"][idx[r["Name"]]] == ("G" if r["Position"].split("/")[0] in ("PG", "SG") else "FC")
    assert nb.parse_sit("Q=0.6,ok=0.05")["Q"] == 0.6 and nb.parse_sit("Q=0.6,ok=0.05")[""] == 0.05 and nb.parse_sit("")["D"] == 0.8
    # without a Snake file: positions from the Classic file's first position, rank from salary order
    p2 = nb.make_pool(ps, D, rows, None, nb.parse_sit(""), {}, [], np.random.default_rng(0))
    i2 = {n: k for k, n in enumerate(p2["name"])}
    assert p2["rank"][i2[out_name]] == 1 and len(i2) == len(rows)


def test_fetch_pools_pairs_the_snake_group_by_game_set(tmp_path, monkeypatch):
    import fetch_dk_salaries as fds
    lobby = {"GameTypes": [{"GameTypeId": 70, "Name": "Classic", "SportId": 4}, {"GameTypeId": 188, "Name": "Snake", "SportId": 4},
                           {"GameTypeId": 193, "Name": "Snake Showdown", "SportId": 4}],
             "DraftGroups": [
                 {"DraftGroupId": 10, "ContestTypeId": 70, "GameTypeId": 70, "SportId": 4, "StartDateEst": "2026-12-01T19:00:00.0000000", "GameCount": 6,
                  "DraftGroupTag": "Featured", "ContestStartTimeSuffix": None, "GameSetKey": "MAIN"},
                 {"DraftGroupId": 11, "ContestTypeId": 188, "GameTypeId": 188, "SportId": 4, "StartDateEst": "2026-12-01T19:00:00.0000000", "GameCount": 6,
                  "DraftGroupTag": "Featured", "ContestStartTimeSuffix": None, "GameSetKey": "MAIN"},
                 {"DraftGroupId": 12, "ContestTypeId": 188, "GameTypeId": 188, "SportId": 4, "StartDateEst": "2026-12-01T22:00:00.0000000", "GameCount": 2,
                  "DraftGroupTag": "Featured", "ContestStartTimeSuffix": " (Night)", "GameSetKey": "NIGHT"},
                 {"DraftGroupId": 13, "ContestTypeId": 193, "GameTypeId": 193, "SportId": 4, "StartDateEst": "2026-12-01T19:00:00.0000000", "GameCount": 1,
                  "DraftGroupTag": "", "ContestStartTimeSuffix": " (A @ B)", "GameSetKey": "MAIN"}]}
    asked = []
    monkeypatch.setattr(fds, "lobby", lambda sport="NFL": lobby)
    monkeypatch.setattr(fds, "fetch", lambda url, timeout=60: (asked.append(url), b"Position,Name\nPG,x\n")[1])
    c, s = nb.fetch_pools("2026-12-01", tmp_path)
    assert c.name == "DKSalaries_NBA_2026-12-01.csv" and s.name == "DKSnake_NBA_2026-12-01.csv"
    assert "contestTypeId=70&draftGroupId=10" in asked[0] and "contestTypeId=188&draftGroupId=11" in asked[1]
    lobby["DraftGroups"] = [g for g in lobby["DraftGroups"] if g["DraftGroupId"] != 11]
    c, s = nb.fetch_pools("2026-12-01", tmp_path)
    assert s is None                                                           # no Snake pool for the game set: Classic only
    with pytest.raises(SystemExit):
        nb.fetch_pools("2026-12-05", tmp_path)


# ------------------------------------------------------------------ the whole job, offline
def test_main_offline_with_props_and_a_snake_pool(tmp_path):
    rows = sorted(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")), key=lambda r: -float(r["Salary"]))
    q_star, out_star = rows[0]["Name"], rows[5]["Name"]
    snake, _ = snake_from_classic(NBA_DK, tmp_path, {q_star: "Q", out_star: "OUT"})
    out = tmp_path / "br"
    js = tmp_path / "br.json"
    rc = nb.main(["--date", "2026-10-21", "--dk", str(NBA_DK), "--snake", str(snake), "--props-json", str(NBA_PROPS), "--props-sims", "2000",
                  "--sims", "500", "--rooms", "200", "--hero", "--hero-rooms", "25", "--seed", "3", "--out-dir", str(out), "--json", str(js)])
    assert rc == 0
    got = list(csv.DictReader(open(out / "battle_royale_NBA_2026-10-21_pod6_players.csv", encoding="utf-8")))
    by = {r["player"]: r for r in got}
    assert out_star not in by and by[q_star]["status"] == "Q" and by[q_star]["sit_chance"] == "0.4"
    assert float(by[q_star]["proj"]) < 0.75 * float(by[q_star]["proj_if_plays"])
    assert {r["pos"] for r in got} == {"G", "F/C"} and len(got) >= 60
    assert abs(sum(float(r["optimal"]) for r in got) - 6.0) < 0.01               # six starters in the best roster
    assert abs(sum(float(r["drafted"]) for r in got) - 7.0) < 0.01               # seven picks per roster
    assert max(float(r["drafted"]) for r in got) <= 1 / 6 + 1e-3
    assert by[q_star]["dk_rank"] == "1" and Counter(r["source"] for r in got)["fallback"] < len(got)
    d = json.load(open(js))
    assert d["pod"] == 6 and len(d["tests"]) == 8 and len(d["field"]["seats"]) == 6 and d["field"]["structures"] == []
    assert d["bench"]["gain"] > 0 and 0 < d["bench"]["swapped"] < 1
    assert abs(np.mean([s["top1"] for s in d["field"]["seats"]]) - 0.01) < 0.003
    md = (out / "battle_royale_NBA_2026-10-21_pod6.md").read_text(encoding="utf-8")
    for part in ("Optimal-roster table", "Questionable players", "The bench", "Board tests", "Draft seat", "Limits", "default draft rank"):
        assert part in md, part
    assert "Preliminary" not in md                                               # props covered the slate


def test_main_season_average_fallback_and_roster(tmp_path):
    rows = sorted(csv.DictReader(open(NBA_DK, encoding="utf-8-sig")), key=lambda r: -float(r["Salary"]))
    g = [r["Name"] for r in rows if r["Position"].split("/")[0] in ("PG", "SG")]
    fc = [r["Name"] for r in rows if r["Position"].split("/")[0] not in ("PG", "SG")]
    roster = g[:3] + fc[:4]
    empty = tmp_path / "none.json"
    empty.write_text("[]")
    js = tmp_path / "fb.json"
    rc = nb.main(["--date", "2026-10-21", "--dk", str(NBA_DK), "--props-json", str(empty), "--pod", "3", "--sims", "400", "--rooms", "200", "--seed", "1",
                  "--roster", ", ".join(roster), "--out-dir", str(tmp_path), "--json", str(js)])
    assert rc == 0
    d = json.load(open(js))
    assert d["meta"]["props"] == 0 and d["meta"]["fallback"] > 60 and "Preliminary" in d["meta"]["warning"] and d["tests"] is None
    assert d["roster"]["names"] == roster and d["roster"]["top1"] > 0.01          # the best players at every spot beat the field
    md = (tmp_path / "battle_royale_NBA_2026-10-21_pod3.md").read_text(encoding="utf-8")
    assert "Preliminary" in md and "Classic salary order" in md and "Your roster" in md
    with pytest.raises(SystemExit):                                               # six guards: not a legal roster
        nb.main(["--date", "2026-10-21", "--dk", str(NBA_DK), "--props-json", str(empty), "--sims", "200", "--rooms", "50",
                 "--roster", ", ".join(g[:6] + fc[:1]), "--out-dir", str(tmp_path)])
    with pytest.raises(SystemExit):                                               # no props and no fallback: nothing to project
        nb.main(["--date", "2026-10-21", "--dk", str(NBA_DK), "--props-json", str(empty), "--fallback", "none", "--out-dir", str(tmp_path)])

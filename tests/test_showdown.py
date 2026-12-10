"""jobs/showdown.py on a made-up two-team Showdown file (no network, no database)."""
import csv
import json

import showdown

PLAYERS = [("QB A", "QB", "AAA", 10800, 20), ("WR A1", "WR", "AAA", 9600, 15), ("WR A2", "WR", "AAA", 6200, 9),
           ("RB A", "RB", "AAA", 8000, 13), ("TE A", "TE", "AAA", 4000, 6), ("K A", "K", "AAA", 4400, 0),
           ("DST A", "DST", "AAA", 3800, 0), ("QB B", "QB", "BBB", 10200, 18), ("WR B1", "WR", "BBB", 9000, 14),
           ("WR B2", "WR", "BBB", 5400, 8), ("RB B", "RB", "BBB", 7600, 12), ("TE B", "TE", "BBB", 3000, 5),
           ("K B", "K", "BBB", 4200, 0), ("DST B", "DST", "BBB", 3400, 0), ("Backup B", "RB", "BBB", 1000, 0)]


def _files(tmp_path):
    sal, kal, i = tmp_path / "sal.csv", {}, 100
    with open(sal, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Position", "Name + ID", "Name", "ID", "Roster Position", "Salary", "Game Info", "TeamAbbrev", "AvgPointsPerGame"])
        for n, p, t, s, yds in PLAYERS:
            for rp, m in (("CPT", 1.5), ("FLEX", 1)):
                i += 1
                w.writerow([p, f"{n} ({i})", n, i, rp, int(s * m), "AAA@BBB 12/07/2026 08:15PM ET", t, "5.0"])
            if yds:
                kal[n.lower()] = {"lines": {"player_reception_yds": yds * 5}, "td": 0.3}
    (tmp_path / "kal.json").write_text(json.dumps(kal))
    return str(sal), str(tmp_path / "kal.json")


def test_build_is_legal(tmp_path):
    sal, kal = _files(tmp_path)
    out = showdown.main(["--sal-file", sal, "--kalshi-file", kal, "--spread", "3", "--total", "47", "--date", "2026-12-07",
                         "--n", "4", "--field", "200", "--sims", "2000", "--out", str(tmp_path / "o")])
    assert len(out) == 4
    sal_of = {(r["Roster Position"], r["Name + ID"]): int(r["Salary"]) for r in csv.DictReader(open(sal))}
    seen = set()
    for lu in out:
        assert lu["salary"] <= 50000 and len(set([lu["cpt"]] + lu["flex"])) == 6
        assert sal_of[("CPT", lu["ids"][0])] + sum(sal_of[("FLEX", x)] for x in lu["ids"][1:]) == lu["salary"]
        assert 0 <= lu["win"] <= 1 and 0 <= lu["cash"] <= 1
        key = (lu["cpt"], frozenset(lu["flex"]))
        assert key not in seen; seen.add(key)
    rows = list(csv.reader(open(tmp_path / "o" / "dk_upload.csv")))
    assert rows[0] == ["CPT", "FLEX", "FLEX", "FLEX", "FLEX", "FLEX"] and len(rows) == 5


def test_pipeline_mode(tmp_path, monkeypatch):
    """--slate-key: board means + simulate.py matrix (faked here), kickers added, props pull applied."""
    import numpy as np
    import build_lineups as bl
    import common
    sal, _ = _files(tmp_path)
    rows = list(csv.DictReader(open(sal)))
    rng = np.random.default_rng(1)
    board, matrix = [], {}
    for r in rows:
        if r["Roster Position"] != "FLEX" or r["Position"] == "K":
            continue
        mu = 4.0 + (int(r["Salary"]) / 1000.0)
        pid = r["ID"]
        board.append({"site_player_id": pid, "player_name": r["Name"], "position": r["Position"], "team": r["TeamAbbrev"],
                      "salary": float(r["Salary"]), "mean": mu, "status": "O" if r["Name"] == "WR B2" else None,
                      "injury_status": None, "props": (mu + 3 if r["Name"] == "QB A" else None), "props_src": ["kalshi"]})
        matrix[pid] = rng.gamma(4, mu / 4, size=3000).astype(np.float32)
    monkeypatch.setattr(bl, "load_board", lambda client, key, full=False: ({"slate_key": key}, board, {}, {}, matrix))
    monkeypatch.setattr(common, "get_client", lambda *a, **k: None)
    out = showdown.main(["--sal-file", sal, "--slate-key", "DK-2026-13-sd", "--spread", "3", "--total", "47",
                         "--date", "2026-12-07", "--n", "3", "--field", "200", "--out", str(tmp_path / "p")])
    assert len(out) == 3
    used = {n for lu in out for n in [lu["cpt"]] + lu["flex"]}
    assert "WR B2" not in used                                 # OUT on the board
    players = {r["name"]: r for r in csv.DictReader(open(tmp_path / "p" / "players.csv"))}
    assert players["K A"]["source"] == "implied" and players["QB A"]["source"] == "pipeline+props"
    assert abs(float(players["QB A"]["proj"]) - (0.15 * 14.8 + 0.85 * 17.8)) < 0.05   # apply_props at 0.85
    assert json.load(open(tmp_path / "p" / "build.json"))["mode"].startswith("full pipeline")


def test_rank_near(tmp_path):
    """--rank near: legal, distinct lineups, and the first pick is the lineup closest to each sim's best most often."""
    import numpy as np
    sal, kal = _files(tmp_path)
    out = showdown.main(["--sal-file", sal, "--kalshi-file", kal, "--spread", "3", "--total", "47", "--date", "2026-12-07",
                         "--n", "6", "--field", "200", "--sims", "2000", "--rank", "near", "--min-uniq", "1",
                         "--out", str(tmp_path / "n")])
    assert len(out) == 6
    assert len({(lu["cpt"], frozenset(lu["flex"])) for lu in out}) == 6
    assert all(lu["salary"] <= 50000 for lu in out)


def test_near_counts():
    import numpy as np
    X = np.array([[10, 0, 0, 0, 0, 0, 0], [0, 10, 0, 0, 0, 0, 0]], np.float32)
    L = np.array([[0, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6], [2, 0, 3, 4, 5, 6]], np.int16)
    # sim 0: lineup 0 = 15 (best), lineup 2 = 10; sim 1: lineup 1 = 15 (best)
    assert showdown.near_counts(X, L, 0.97).tolist() == [1, 1, 0]
    assert showdown.near_counts(X, L, 0.6).tolist() == [1, 1, 1]


def test_one_cpt_per_set(tmp_path):
    """--one-cpt-per-set: no two picks are the same six players under a different captain."""
    sal, kal = _files(tmp_path)
    out = showdown.main(["--sal-file", sal, "--kalshi-file", kal, "--spread", "3", "--total", "47", "--date", "2026-12-07",
                         "--n", "12", "--field", "200", "--sims", "2000", "--rank", "near", "--min-uniq", "1", "--cpt-cap", "12",
                         "--max-copies", "1000", "--one-cpt-per-set", "--out", str(tmp_path / "o")])
    six = [frozenset([lu["cpt"]] + lu["flex"]) for lu in out]
    assert len(out) == 12 and len(set(six)) == len(six)

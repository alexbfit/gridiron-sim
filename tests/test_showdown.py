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
    assert abs(float(players["QB A"]["proj"]) - 17.8) < 0.05   # apply_props at 1.0 (PR 41)
    assert json.load(open(tmp_path / "p" / "build.json"))["mode"].startswith("full pipeline")


def test_trained_field_model(tmp_path):
    """The trained field is the default for Win %, Cash % and Est. copies; --field-model softmax keeps the old field and shows
    the trained copies beside it. With the default ranking (near, no copies cap) both pick the same lineups."""
    sal, kal = _files(tmp_path)
    base = ["--sal-file", sal, "--kalshi-file", kal, "--spread", "3", "--total", "47", "--date", "2026-12-07",
            "--n", "4", "--field", "20000", "--sims", "1000", "--max-entries", "20"]
    out_s = showdown.main(base + ["--field-model", "softmax", "--out", str(tmp_path / "s")])
    assert all(lu["copies_trained"] is not None and lu["copies_trained"] >= 0 for lu in out_s)
    assert "Copies (trained)" in (tmp_path / "s" / "lineups.md").read_text()
    out_t = showdown.main(base + ["--out", str(tmp_path / "t")])
    assert len(out_t) == 4 and all(abs(lu["copies"] - lu["copies_trained"]) < 0.1 for lu in out_t)
    md = (tmp_path / "t" / "lineups.md").read_text()
    assert "Field model: trained" in md and "Copies (trained)" not in md
    assert [(lu["cpt"], sorted(lu["flex"])) for lu in out_t] == [(lu["cpt"], sorted(lu["flex"])) for lu in out_s]


def test_head_shrink():
    import numpy as np
    import field_model
    pf = np.array([0.02, 0.004, 0.0008] + [0.9752 / 1000] * 1000)
    out = field_model.head_shrink(pf, 50000)                   # 1,000 / 200 / 40 expected copies, then a flat tail
    assert abs(out.sum() - 1) < 1e-12
    c = out * 50000
    assert 500 < c[0] < 700 and 130 < c[1] < 180 and 38 < c[2] < 45
    assert np.allclose(field_model.head_shrink(pf, 1000) * 1000, pf * 1000)   # nothing above 40 copies: unchanged


def test_field_model_probabilities():
    import itertools
    import numpy as np
    import field_model
    pl = [dict(pos=p, team=t, sal=s, proj=max(1.0, y / 5 + (3 if p in ("K", "DST") else 0))) for _, p, t, s, y in PLAYERS[:-1]]
    L = np.array([(c,) + f for c in range(len(pl)) for f in itertools.combinations([i for i in range(len(pl)) if i != c], 5)])
    sals = np.array([pl[r[0]]["sal"] * 1.5 + sum(pl[i]["sal"] for i in r[1:]) for r in L])
    keep = sals <= 50000; L, sals = L[keep], sals[keep]
    means = np.array([1.5 * pl[r[0]]["proj"] + sum(pl[i]["proj"] for i in r[1:]) for r in L])
    pf = field_model.lineup_pf(pl, L, means, sals, field=50000, max_entries=150)
    assert pf.shape == (len(L),) and abs(pf.sum() - 1) < 1e-9 and (pf > 0).all()
    oc, of = field_model.player_own(pl, 50000, 150)
    assert abs(oc.sum() - 1) < 1e-9 and abs(of.sum() - 5) < 1e-9
    # the field leans to spending the cap: the mean probability at $50K beats lineups with $5K+ left
    assert pf[sals == sals.max()].mean() > pf[sals <= 45000].mean()


def test_home_team_uses_the_salary_files_own_abbreviation():
    """DraftKings now writes JAX; the old reverse map returned JAC and the opponent lookup raised KeyError."""
    import showdown
    assert showdown.home_abbrev(["PIT", "JAX"], "JAX") == "JAX"
    assert showdown.home_abbrev(["PIT", "JAC"], "JAX") == "JAC"
    assert showdown.home_abbrev(["LAR", "SEA"], "LA") == "LAR"
    assert showdown.home_abbrev(["WAS", "DAL"], "WAS") == "WAS"

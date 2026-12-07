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

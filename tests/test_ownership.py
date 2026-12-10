"""jobs/ownership.py (H2 projected ownership) and jobs/own_grade.py (grade vs a DK standings export), roadmap Q534."""
import csv

import ownership
import own_grade


def _rows():
    rows = []
    for pos, n in (("QB", 4), ("RB", 6), ("WR", 8), ("TE", 4), ("DST", 4)):
        for k in range(n):
            rows.append({"site_player_id": f"{pos}{k}", "player_name": f"{pos} Player{chr(65 + k)}", "position": pos, "team": "AAA",
                         "salary": 4000 + 500 * k, "mean": 5.0 + 2 * k, "status": ""})
    return rows


def test_h2_own_sums_to_slots_and_respects_out():
    rows = _rows(); rows[0]["status"] = "OUT"
    own = ownership.h2_own(rows, lambda r: r["mean"], lambda r: r["status"], {"OUT"})
    assert "QB0" not in own
    for pos, slots in ownership.SLOTS.items():
        tot = sum(v for k, v in own.items() if k.startswith(pos))
        assert abs(tot - 100 * slots) < 1e-6 or max(v for k, v in own.items() if k.startswith(pos)) == ownership.CAP


def test_write_and_grade(tmp_path):
    rows = _rows(); proj = lambda r: r["mean"]
    out = tmp_path / "own.csv"
    ownership.write(str(out), "DK-TEST", rows, proj, {r["site_player_id"]: 5.0 for r in rows}, lambda r: r["status"], {"OUT"})
    got = list(csv.DictReader(open(out)))
    assert len(got) == len(rows) and {"own_used", "own_h2"} <= set(got[0])
    st = tmp_path / "standings.csv"
    with open(st, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Rank", "EntryId", "EntryName", "TimeRemaining", "Points", "Lineup", "", "Player", "Roster Position", "%Drafted", "FPTS"])
        for r in rows:
            w.writerow(["", "", "", "", "", "", "", r["player_name"], r["position"], "7.5%", "1"])
        w.writerow(["", "", "", "", "", "", "", rows[5]["player_name"], "FLEX", "2.5%", "1"])   # a second slot row is summed
    real = own_grade.real_own(str(st))
    assert abs(real[own_grade.norm_name(rows[5]["player_name"])] - 10.0) < 1e-9
    res, n = own_grade.grade(got, real)
    assert n == len(rows) and res[("own_used", "ALL")]["n"] == len(rows)


def test_sd_own_shape():
    import ownership
    P = {"QB A": dict(pos="QB", sal=10000, proj=20.0), "WR A": dict(pos="WR", sal=10000, proj=20.0),
         "K A": dict(pos="K", sal=4000, proj=7.0), "Zero": dict(pos="RB", sal=1000, proj=0.0)}
    o = ownership.sd_own(P)
    assert o["Zero"] == (0.0, 0.0)
    assert abs(sum(c for c, _ in o.values()) - 100) < 1e-6
    assert o["WR A"][0] > o["QB A"][0]   # equal proj and salary: the WR term (+.276) is above the QB baseline

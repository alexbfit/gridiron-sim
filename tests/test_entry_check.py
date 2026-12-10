import csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backtests", "live"))
import entry_check as ec  # noqa: E402


def _shadow():
    rules = {"rank_k3": [[f"P{i}_{j}" for j in range(9)] for i in range(20)], "g1.0": [[f"G{i}_{j}" for j in range(9)] for i in range(20)]}
    return {"entered": "rank_k3", "rules": rules}


def _write(path, lineups, edit=False):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow((["Entry ID", "Contest Name", "Contest ID", "Entry Fee"] if edit else []) + ec.SLOTS)
        for k, L in enumerate(lineups):
            w.writerow(([str(1000 + k), "PA", "1", "$3"] if edit else []) + [f"{n} ({100 + j})" for j, n in enumerate(L)])


def test_pass_and_fail(tmp_path):
    sh = _shadow(); r = sh["rules"]["rank_k3"]; good = r[:3] * 4 + r[3:11]
    p = tmp_path / "up.csv"; _write(p, good, edit=True)
    assert ec.check(sh, ec.read_upload(str(p)))["verdict"] == "PASS"
    bad = good[:-1] + [sh["rules"]["g1.0"][0]]; _write(p, bad)
    res = ec.check(sh, ec.read_upload(str(p)))
    assert res["verdict"] == "FAIL" and len(res["off_plan"]) == 1 and len(res["plan_missing"]) == 1


def test_late_swap_allowed(tmp_path):
    sh = _shadow(); r = sh["rules"]["rank_k3"]; good = r[:3] * 4 + r[3:11]
    swapped = list(good[-1]); swapped[2] = "Sub Player"; up = good[:-1] + [swapped]
    p = tmp_path / "up.csv"; _write(p, up)
    assert ec.check(sh, ec.read_upload(str(p)))["verdict"] == "FAIL"
    res = ec.check(sh, ec.read_upload(str(p)), swaps={ec.norm(good[-1][2]): ec.norm("Sub Player")})
    assert res["verdict"] == "PASS" and res["swapped"] == 1

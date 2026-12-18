"""jobs/own_model.py: trained classic ownership. Sums to 900%, skips ruled-out players, and with the live flags
(--fade 0, no --max-own, default objective) the entered lineups are the same with the trained model or the old heuristic."""
import csv
import json

import numpy as np

import own_model
from conftest import run_main
from test_sunday import ext_flags

FLAGS = "--contest gpp --n 20 --candidates 3 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed 7 --rank k3".split()


def _rows(seed=1):
    rng = np.random.default_rng(seed); rows = []
    teams = [f"T{k}" for k in range(8)]
    for t, o in zip(teams, teams[1::2] + teams[::2]):
        pass
    opp = {teams[k]: teams[k ^ 1] for k in range(8)}
    for t in teams:
        for pos, n, lo, hi in (("QB", 1, 5000, 8000), ("RB", 3, 4000, 9000), ("WR", 5, 3000, 9000), ("TE", 2, 2500, 6500), ("DST", 1, 2400, 4000)):
            for k in range(n):
                sal = int(rng.integers(lo // 100, hi // 100)) * 100
                rows.append({"site_player_id": f"{t}{pos}{k}", "position": pos, "team": t, "opponent": opp[t], "salary": sal,
                             "mean": float(sal / 1000 * rng.uniform(1.5, 3.0)), "status": ""})
    return rows


def test_predict_sums_to_900_and_skips_out():
    rows = _rows(); rows[0]["status"] = "OUT"; rows[1]["mean"] = 0.0
    own = own_model.predict(rows, lambda r: r["mean"], lambda r: r["status"], {"OUT"})
    assert rows[0]["site_player_id"] not in own and rows[1]["site_player_id"] not in own
    assert abs(sum(own.values()) - 900.0) < 1e-6 and min(own.values()) >= 0
    best = max(rows[2:], key=lambda r: r["mean"] / r["salary"] if r["position"] == "RB" else 0)
    med = float(np.median([v for k, v in own.items() if "RB" in k]))
    assert own[best["site_player_id"]] > med                      # the best RB value is more owned than a typical RB


def test_too_few_players_falls_back():
    assert own_model.predict(_rows()[:10], lambda r: r["mean"]) == {}


def test_features_shape_and_ranks():
    rows = _rows(3)
    X = own_model.features([r["position"] for r in rows], [r["salary"] for r in rows], [r["team"] for r in rows],
                           [r["opponent"] for r in rows], [r["mean"] for r in rows])
    assert X.shape == (len(rows), len(own_model.FEATS)) and np.isfinite(X).all()
    f = dict(zip(own_model.FEATS, X.T))
    assert f["n_games"][0] == 4 and f["r_proj"].min() == 1 and (f["val_gap_top"] <= 0).all()


def test_live_flags_pick_the_same_lineups(db, monkeypatch, tmp_path):
    import build_lineups as bl
    assert bl.parse_args([]).own_model == "trained"
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    out = {}
    for name in ("trained", "heuristic"):
        js = tmp_path / f"{name}.json"; oc = tmp_path / f"{name}.csv"
        assert run_main("build_lineups", FLAGS + ss + ["--own-model", name, "--json", str(js), "--own-out", str(oc)], monkeypatch) == 0
        out[name] = ([L["ids"] for L in json.load(open(js))["lineups"]], {r["site_player_id"]: float(r["own_used"]) for r in csv.DictReader(open(oc))})
    assert out["trained"][0] == out["heuristic"][0]
    assert out["trained"][1] != out["heuristic"][1]               # the ownership shown did change
    assert abs(sum(out["trained"][1].values()) - 900) < 5


def test_by_room_keeps_total_and_small_rooms_are_chalkier():
    rows = _rows()
    own = own_model.predict(rows, lambda r: r["mean"])
    se = own_model.by_room(own, rows, *own_model.ROOMS["se"])
    big = own_model.by_room(own, rows, *own_model.ROOMS["150max"])
    assert set(se) == set(own) and abs(sum(se.values()) - 900.0) < 1e-6 and abs(sum(big.values()) - 900.0) < 1e-6
    top = sorted(own, key=own.get)[-5:]
    assert sum(se[i] for i in top) > sum(big[i] for i in top)       # single-entry rooms pile onto the chalk
    assert max(abs(big[i] - own[i]) for i in own) < max(abs(se[i] - own[i]) for i in own)
    assert own_model.by_room(own, rows[:10], 100, 1, 20) == {} and own_model.by_room(own, rows, 0, 1, 20) == {}


def test_room_flag_and_room_columns(db, monkeypatch, tmp_path):
    """--own-out carries own_se / own_3max / own_20max / own_150max; --room reshapes own_used; lineups stay the same."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    base = tmp_path / "base.csv"; room = tmp_path / "room.csv"; j0 = tmp_path / "a.json"; j1 = tmp_path / "b.json"
    assert run_main("build_lineups", FLAGS + ss + ["--json", str(j0), "--own-out", str(base)], monkeypatch) == 0
    assert run_main("build_lineups", FLAGS + ss + ["--json", str(j1), "--own-out", str(room), "--room", "100,1,20"], monkeypatch) == 0
    b = list(csv.DictReader(open(base))); r = list(csv.DictReader(open(room)))
    assert {"own_se", "own_3max", "own_20max", "own_150max"} <= set(b[0]) and "own_se" not in r[0]
    se = {x["site_player_id"]: float(x["own_se"]) for x in b}
    assert abs(sum(se.values()) - sum(float(x["own_used"]) for x in b)) < 1.0
    assert all(abs(float(x["own_used"]) - se[x["site_player_id"]]) < 0.011 for x in r)
    assert any(abs(float(x["own_used"]) - float(x["own_se"])) > 0.5 for x in b)
    ids = lambda p: [L["ids"] for L in json.load(open(p))["lineups"]]
    assert ids(j0) == ids(j1)


def test_trained_own_is_fed_the_public_view_projection(db, monkeypatch, tmp_path):
    """own_used comes from proj * pub_f (apply_props' public-view factor), and the lineups do not move with it."""
    import build_lineups as bl
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    seen = {}
    real_predict = own_model.predict

    def spy(rows, proj, *a, **k):
        seen.setdefault("calls", []).append({r["site_player_id"]: proj(r) for r in rows if r.get("pub_f")})
        return real_predict(rows, proj, *a, **k)

    monkeypatch.setattr(own_model, "predict", spy)
    j0 = tmp_path / "a.json"; j1 = tmp_path / "b.json"
    assert run_main("build_lineups", FLAGS + ss + ["--json", str(j0)], monkeypatch) == 0
    real_build = bl.build

    def build_with_pub(args, slate, rows, *a, **k):
        top = max((r for r in rows if r.get("mean")), key=lambda r: r["mean"])
        top["pub_f"] = 0.5; seen["top"] = (top["site_player_id"], top["mean"])
        return real_build(args, slate, rows, *a, **k)

    monkeypatch.setattr(bl, "build", build_with_pub)
    assert run_main("build_lineups", FLAGS + ss + ["--json", str(j1)], monkeypatch) == 0
    i, mean = seen["top"]; fed = seen["calls"][-1][i]
    assert 0 < fed < 0.75 * mean                                   # the model saw about half of our projection
    ids = lambda p: [L["ids"] for L in json.load(open(p))["lineups"]]
    assert ids(j0) == ids(j1)

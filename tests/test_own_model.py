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

"""jobs/learn.py: the weekly learning loop (rebuild of the live blend, walk-forward refit, gates, apply)."""
import json
import shutil
from pathlib import Path

import numpy as np

import learn

ROOT = Path(__file__).resolve().parent.parent


def synth_rows(weeks=10, true_w=1.0, seed=0):
    """Players whose actual points follow props more than the sim, so a higher props weight should win."""
    rng = np.random.default_rng(seed)
    rows = []
    for w in range(3, 3 + weeks):
        for g in range(6):
            game = f"2026_{w:02d}_G{g}"
            for t in ("A", "B"):
                team = f"T{g}{t}"
                for k, pos in enumerate(["QB", "RB", "RB", "WR", "WR", "WR", "TE", "WR", "RB"]):
                    truth = rng.gamma(2.0, 4.0) + (8 if pos == "QB" else 0)
                    props = truth + rng.normal(0, 2) if k < 7 else None           # 2 players per team without markets
                    sim = truth + rng.normal(0, 6)
                    act = max(0.0, truth + rng.normal(0, 5)) if k < 7 else max(0.0, 0.3 * sim + rng.normal(0, 1))
                    rows.append(dict(season="2026", week=str(w), site_player_id=f"{w}{g}{t}{k}", player_name=f"p{w}{g}{t}{k}",
                                     position=pos, team=team, salary="5000", status="", game_id=game,
                                     props_mean="" if props is None else f"{max(props, 0):.2f}", props_raw="", props_odds="1",
                                     sim_mean=f"{max(sim, 0.5):.2f}", p10=f"{max(sim - 8, 0):.2f}", p90=f"{sim + 8:.2f}",
                                     actual=f"{act:.2f}", played="1", implied="22.5", own=""))
    return rows


def test_live_params_read_from_source():
    live = learn.live_params()
    assert 0 < live["ext_sim"] <= 1
    assert set(live["missing"]) == {"QB", "RB", "WR", "TE"}
    assert set(live["calib"]) >= {"QB", "RB", "WR", "TE"}


def test_final_proj_matches_builder_blend():
    rows = synth_rows(weeks=1)
    d = learn.Data(rows)
    live = learn.live_params()
    f = learn.final_proj(d, live, live)
    w = live["ext_sim"]
    i = int(np.flatnonzero(d.has_props & (d.sim0 > 0.3) & (d.props > 0))[0])
    assert abs(f[i] - ((1 - w) * d.sim0[i] + w * d.props[i])) < 1e-9          # implied 22.5 -> RB factor 1
    j = int(np.flatnonzero(d.posted & ~d.has_props & (d.pos == "RB"))[0])
    assert abs(f[j] - d.sim0[j] * live["missing"]["RB"]) < 1e-9


def test_walk_forward_finds_a_real_signal_and_rejects_noise():
    d = learn.Data(synth_rows(weeks=12))
    live = dict(learn.live_params(), ext_sim=0.5)
    fits = learn.walk_forward(d, live, names=["ext_sim"])
    f = fits["ext_sim"]
    assert f["fit_all"] >= 0.75 and f["held_weeks"] == 8 and f["mean_gain"] > 0
    assert f["gate1"]
    # the live value already optimal -> no proposal
    live2 = dict(live, ext_sim=f["fit_all"])
    assert not learn.walk_forward(d, live2, names=["ext_sim"])["ext_sim"]["gate1"]


def test_wg_spearman_perfect_and_inverse():
    p = np.arange(8, dtype=float)
    game = np.array(["a"] * 4 + ["b"] * 4)
    assert abs(learn.wg_spearman(p, p, game) - 1) < 1e-9
    assert abs(learn.wg_spearman(p, -p, game) + 1) < 1e-9


def test_contest_gate_noninferiority():
    rng = np.random.default_rng(1)
    rows = synth_rows(weeks=5)
    d = learn.Data(rows)
    live = learn.live_params()
    gw = []
    for wk in d.weeks():
        m = d.wk == wk
        ids = d.pid[m].tolist()
        M0 = {i: np.abs(rng.normal(10, 5, 300)) for i in ids}
        act = dict(zip(ids, d.actual[m].tolist()))
        pools = [[list(rng.choice(ids, 9, replace=False)) for _ in range(200)]]
        gw.append(dict(week=wk % 100, wk=wk, source="test", bars=dict(first=150.0, top1=110.0), M0=M0, act=act, pools=pools))
    same = learn.contest_gate(d, live, live, weeks_in=gw)
    assert same["ok"] is True and same["summary"][150]["top1_diff"] == 0
    assert learn.contest_gate(d, live, live, weeks_in=gw[:3])["ok"] is None     # too few weeks: no verdict


def test_apply_proposal_edits_constants(tmp_path):
    for f in ("ext_projections.py", "props.py"):
        (tmp_path / "jobs").mkdir(exist_ok=True)
        shutil.copy(ROOT / "jobs" / f, tmp_path / "jobs" / f)
    learn.apply_proposal(dict(knob="ext_sim", new=0.9), tmp_path)
    learn.apply_proposal(dict(knob="missing_RB", new=0.55), tmp_path)
    learn.apply_proposal(dict(knob="calib_TE", new=[0.1, 1.02]), tmp_path)
    live = learn.live_params(tmp_path)
    assert live["ext_sim"] == 0.9
    assert live["missing"]["RB"] == 0.55 and live["missing"]["QB"] == learn.live_params()["missing"]["QB"]
    assert live["calib"]["TE"] == (0.1, 1.02) and live["calib"]["QB"] == learn.live_params()["calib"]["QB"]


def test_challengers_score_forward_weeks_only():
    d = learn.Data(synth_rows(weeks=8))
    live = dict(learn.live_params(), ext_sim=0.5)
    chs = [dict(name="w1", from_week=202609, params={"ext_sim": 1.0})]
    out = learn.score_challengers(d, live, chs, [])
    assert out[0]["forward_weeks"] == 2 and out[0]["status"].startswith("collecting")
    assert learn.challenger_changes(live, chs[0]) == [("ext_sim", 0.5, 1.0)]


def test_run_writes_report(tmp_path):
    board, proposals, md = learn.run(synth_rows(weeks=6), out=tmp_path, contest=False)
    assert (tmp_path / "report.md").exists() and json.load(open(tmp_path / "scoreboard.json"))["weeks"]
    assert proposals == [] and "Knob refits" in md


def test_challengers_file_is_valid():
    p = ROOT / "data" / "learn" / "challengers.json"
    chs = json.load(open(p))["challengers"]
    live = learn.live_params()
    for c in chs:
        assert c["name"] and int(c["from_week"]) > 202600
        learn.merge_params(live, c["params"])

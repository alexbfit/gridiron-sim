import datetime as dt
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
from sports import nba_news as NN  # noqa: E402

HDR = "Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame,Status,Starting\n"


def row(pos, name, pid, roster, sal, team, game="BOS@ATL 12/08/2026 07:00PM ET", status=""):
    return f"{pos},{name} ({pid}),{name},{pid},{roster},{sal},{game},{team},20,{status},\n"


def slate(status_a=""):
    rows = [row("PG", "A Guard", "1", "PG/G/UTIL", 9000, "BOS", status=status_a), row("SG", "B Guard", "2", "SG/G/UTIL", 6000, "BOS"),
            row("SF", "C Wing", "3", "SF/F/UTIL", 6000, "BOS"), row("PF", "D Fwd", "4", "PF/F/UTIL", 6000, "ATL"),
            row("C", "E Big", "5", "C/UTIL", 6000, "ATL"), row("PG", "F Guard", "6", "PG/G/UTIL", 5000, "ATL"),
            row("SF", "G Wing", "7", "SF/F/UTIL", 5000, "ATL"), row("PF", "H Fwd", "8", "PF/F/UTIL", 4000, "BOS"),
            row("PG", "I Guard", "9", "PG/G/UTIL", 8500, "BOS"),
            row("C", "J Late", "10", "C/UTIL", 3000, "LAL", game="LAL@GSW 12/08/2026 10:00PM ET")]
    return HDR + "".join(rows)


def test_parse_and_diff():
    old, new = NN.parse_dk_csv(slate()), NN.parse_dk_csv(slate("O"))
    assert new["1"]["status"] == "O" and new["1"]["game"] == "BOS@ATL"
    ev = NN.diff_status(old, new)
    assert [(e["id"], e["new"]) for e in ev] == [("1", "O")]


def test_redistribute_conserves_share_and_favours_position():
    p = NN.parse_dk_csv(slate("O"))
    proj = {k: 20.0 for k in p}
    assert NN.redistribute(p, proj, {"1"}) == {**proj, "1": 0.0}     # default: no spread (placeholder lost on hold-out)
    new = NN.redistribute(p, proj, {"1"}, share=0.5)
    assert new["1"] == 0
    bos = [k for k in p if p[k]["team"] == "BOS" and k != "1"]
    assert abs(sum(new[k] - 20 for k in bos) - 10.0) < 1e-6        # half of 20 redistributed
    assert new["9"] > new["3"]                                     # same position group gets more
    assert new["4"] == 20                                          # opponents untouched


def test_swap_respects_lock_salary_and_eligibility():
    p = NN.parse_dk_csv(slate("O"))
    proj = {k: float(int(k)) for k in p}
    L = [["1", "2", "3", "4", "5", "6", "7", "8"]]
    before = dt.datetime(2026, 12, 8, 18, 0, tzinfo=NN.ET)
    s = NN.suggest_swaps(L, p, proj, before)
    assert len(s) == 1 and s[0]["slot"] == "PG" and s[0]["into_id"] == "9"    # PG-eligible, unused, salary fits
    after = dt.datetime(2026, 12, 8, 19, 30, tzinfo=NN.ET)
    assert NN.suggest_swaps(L, p, proj, after)[0]["into"] is None               # game locked


def test_watch_writes_log_and_swaps(tmp_path):
    (tmp_path / "lineups.csv").write_text("PG,SG,SF,PF,C,G,F,UTIL\n1,2,3,4,5,6,7,8\n")
    (tmp_path / "projections.csv").write_text("name,proj\n" + "".join(f"{n},{v}\n" for n, v in
                                              [("A Guard", 40), ("I Guard", 30), ("B Guard", 20), ("C Wing", 20), ("H Fwd", 10)]))
    a = SimpleNamespace(date="2026-12-08", group=None, out_dir=str(tmp_path))
    now = dt.datetime(2026, 12, 8, 17, 0, tzinfo=NN.ET)
    NN.cmd_watch(a, now=now, csv_text=slate())
    r = NN.cmd_watch(a, now=now, csv_text=slate("O"))
    assert r["swaps"][0]["into"] == "I Guard"
    log = (tmp_path / "news.md").read_text()
    assert "A Guard (BOS) status: '' -> 'O' **OUT** (P(play) ~0.08)" in log and "I Guard" in log
    assert (tmp_path / "swaps.csv").exists()


def test_lobby_flags_small_slates(tmp_path):
    data = {"GameTypes": [{"GameTypeId": 70, "Name": "Classic"}],
            "DraftGroups": [{"DraftGroupId": 11, "ContestTypeId": 70, "StartDateEst": "2026-12-08T19:00:00.0000000", "GameCount": 3},
                            {"DraftGroupId": 12, "ContestTypeId": 70, "StartDateEst": "2026-12-08T19:00:00.0000000", "GameCount": 9}],
            "Contests": [{"id": 1, "n": "NBA $3 Shot", "a": 3, "m": 1000, "mec": 20, "nt": 10, "dg": 11},
                         {"id": 2, "n": "NBA Double Up", "a": 5, "m": 100, "mec": 1, "dg": 11, "attr": {"IsDoubleUp": True}},
                         {"id": 3, "n": "NBA Milly", "a": 20, "m": 100000, "mec": 150, "dg": 12}]}
    g = NN.cmd_lobby(SimpleNamespace(date="2026-12-08", out_dir=str(tmp_path)), data=data)
    assert [x["games"] for x in g] == [3, 9] and g[0]["small"] and not g[1]["small"]
    assert [r["kind"] for r in g[0]["rooms"]] == ["20-max"] and g[1]["rooms"][0]["kind"] == "MME"
    assert "SMALL - play" in (tmp_path / "lobby.md").read_text()


def test_uses_minutes_model_when_available(monkeypatch):
    import types
    fake = types.ModuleType("sports.nba_redistribute")
    fake.redistribute = lambda rows, out: {r["id"]: ((0.0, 0.0) if r["id"] in out else (r["minutes"], r["proj"] + 1)) for r in rows}
    monkeypatch.setitem(sys.modules, "sports.nba_redistribute", fake)
    p = NN.parse_dk_csv(slate("O"))
    proj = {k: 20.0 for k in p}
    new = NN.redistribute(p, proj, {"1"}, minutes={k: 30.0 for k in p})
    assert new["1"] == 0 and new["2"] == 21.0
    assert NN.redistribute(p, proj, {"1"})["2"] == 20.0          # no minutes column -> model not used
    assert NN.redistribute(p, proj, {"1"}, minutes={k: 0.0 for k in p})["2"] == 20.0   # blank column -> not used


def test_room_tag():
    assert NN.room_tag(True, "MME") == "TARGET" and NN.room_tag(True, "small") == "TARGET"
    assert NN.room_tag(True, "SE") == "no top end" and NN.room_tag(False, "MME") == "-"


def test_p_play_table():
    assert NN.p_play("", 3) is None
    assert NN.p_play("Q", 0.2) == 0.62 and NN.p_play("Q", 12) == 0.80
    assert NN.p_play("D", 0.5) == 0.03 and NN.p_play("D", 9) == 0.40
    assert 0.04 < NN.p_play("O", 4) < 0.26


def test_espn_fallback_when_dk_unreachable(tmp_path, monkeypatch):
    """Q645: DK 403 -> morning salary file + ESPN tags; same-class tags keep DK spelling, so only real changes log."""
    (tmp_path / "DKSalaries_NBA_2026-12-08.csv").write_text(slate())
    a = SimpleNamespace(date="2026-12-08", group=None, out_dir=str(tmp_path))
    now = dt.datetime(2026, 12, 8, 17, 0, tzinfo=NN.ET)
    NN.cmd_watch(a, now=now, csv_text=slate())                       # DK snapshot first
    monkeypatch.setitem(sys.modules, "fetch_dk_salaries", None)      # import fails like a DK outage
    feed = {"injuries": [{"displayName": "Boston", "injuries": [{"athlete": {"displayName": "A Guard"}, "status": "Out"}]}]}
    orig = NN.espn_statuses
    monkeypatch.setattr(NN, "espn_statuses", lambda text=None: orig(json.dumps(feed)))
    r = NN.cmd_watch(a, now=now + dt.timedelta(minutes=10))
    assert r["source"] == "espn"
    log = (tmp_path / "news.md").read_text()
    assert "A Guard (BOS) status: '' -> 'OUT' **OUT**" in log and "[ESPN]" in log
    assert [e["name"] for e in r["events"]] == ["A Guard"]



def test_espn_status_map_and_names():
    feed = {"injuries": [{"injuries": [{"athlete": {"displayName": "Gary Trent Jr."}, "status": "Day-To-Day"},
                                       {"athlete": {"displayName": "X Y"}, "status": "Doubtful"},
                                       {"athlete": {"displayName": "Z"}, "status": "Suspension"}]}]}
    m = NN.espn_statuses(json.dumps(feed))
    assert m == {"gary trent": "GTD", "x y": "D"}
    old = {"1": {"status": "O", "starting": "Starter"}}
    base = {"1": {"name": "Q", "status": "", "starting": ""}}
    assert NN.overlay_espn(base, old, {"q": "OUT"})["1"] == {"name": "Q", "status": "O", "starting": "Starter"}

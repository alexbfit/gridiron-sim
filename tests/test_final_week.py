"""Week 18 (NP7-NP14, 12/22): players without complete prop lines are cut to a tenth on every team; other weeks unchanged."""
import build_lineups as bl
import ext_projections as xp


def rows():
    return [{"site_player_id": f"{t}{p}{i}", "team": t, "position": p, "mean": 20.0, "game_info": f"{g} 01/10/2027 01:00PM ET"}
            for t, g in (("BUF", "NYJ@BUF"), ("KC", "KC@LAC")) for p, k in (("QB", 1), ("RB", 2), ("WR", 3), ("TE", 1), ("DST", 1)) for i in range(k)]


HAVE = {"BUFQB0", "BUFRB0", "BUFWR0", "BUFTE0"}                 # KC has nothing posted: it is resting its starters


def test_any_cuts_unposted_teams_too():
    rs = rows()
    bl.apply_missing(rs, None, HAVE, xp.FINAL_WEEK_MISSING, overrides=("KCRB0",))
    m = {r["site_player_id"]: r["mean"] for r in rs}
    assert m["KCQB0"] == m["KCWR0"] == m["BUFRB1"] == 2.0
    assert m["BUFQB0"] == m["BUFWR0"] == 20.0                   # posted players untouched
    assert m["KCRB0"] == 20.0                                   # a typed-in projection still wins
    assert m["KCDST0"] == m["BUFDST0"] == 20.0


def test_without_any_unposted_teams_are_left_alone():
    rs = rows()
    bl.apply_missing(rs, None, HAVE, "QB=0.15,RB=0.8,WR=0.4,TE=0.5")
    assert {r["mean"] for r in rs if r["team"] == "KC"} == {20.0}


def flags(db, tmp_path, week, **kw):
    rest = xp.Rest()
    real = rest.get

    def get(path, params=None, count=False):
        out = real(path, params, count)
        return [dict(r, week=week) for r in out] if path == "slates" else out
    rest.get = get
    return xp.choose(rest, "DK-2026-03-main", "props", str(tmp_path), root=tmp_path, **kw)[0]


def test_choose_switches_only_in_week_18(db, tmp_path):
    f18, f17 = flags(db, tmp_path, 18), flags(db, tmp_path, 17)
    assert f"--ext-missing {xp.FINAL_WEEK_MISSING} --max-te 1" in f18
    assert "--ext-missing QB=0.15,RB=0.8,WR=0.4,TE=0.5" in f17
    assert flags(db, tmp_path, 18, final_week=False) == f17


def test_thin_week_18_market_is_used_not_refused(db, tmp_path):
    """82 (2024) and 114 (2025) players had full lines on 13 games; the usual bar is 150."""
    assert xp.min_book_props(13) == 150 and xp.min_book_props(13, 17) == 150
    assert xp.min_book_props(13, 18) == 65
    assert xp.min_book_props(0, 18) == 150

import datetime as dt
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
from sports import nba_news as NN, nba_rooms as R  # noqa: E402

DATA = {"GameTypes": [{"GameTypeId": 70, "Name": "Classic"}, {"GameTypeId": 81, "Name": "Showdown Captain Mode"}],
        "DraftGroups": [{"DraftGroupId": 11, "ContestTypeId": 70, "StartDateEst": "2026-12-16T19:00:00.0000000", "GameCount": 3},
                        {"DraftGroupId": 12, "ContestTypeId": 70, "StartDateEst": "2026-12-16T19:00:00.0000000", "GameCount": 9},
                        {"DraftGroupId": 13, "ContestTypeId": 81, "StartDateEst": "2026-12-16T19:30:00.0000000", "GameCount": 1,
                         "ContestStartTimeSuffix": " (SAS vs BOS)"},
                        {"DraftGroupId": 14, "ContestTypeId": 70, "StartDateEst": "2026-12-17T19:00:00.0000000", "GameCount": 2}],
        "Contests": [{"id": 1, "n": "NBA $3 Shot [20 Entry Max]", "a": 3, "m": 1000, "mec": 20, "nt": 10, "dg": 11, "po": 2550},
                     {"id": 2, "n": "NBA $5 Fast Break [5 Entry Max]", "a": 5, "m": 500, "mec": 5, "nt": 40, "dg": 11, "po": 2150},
                     {"id": 3, "n": "NBA $10 Single Entry", "a": 10, "m": 100, "mec": 1, "nt": 7, "dg": 11, "po": 870},
                     {"id": 4, "n": "NBA $5 Double Up", "a": 5, "m": 100, "mec": 1, "dg": 11, "attr": {"IsDoubleUp": True}},
                     {"id": 5, "n": "NBA $4 3-max", "a": 4, "m": 300, "mec": 3, "dg": 12, "po": 1000},
                     {"id": 6, "n": "NBA Showdown $2 [3 Entry Max]", "a": 2, "m": 400, "mec": 3, "nt": 5, "dg": 13, "po": 700},
                     {"id": 7, "n": "NBA $2 2-max tomorrow", "a": 2, "m": 400, "mec": 2, "dg": 14, "po": 700}]}
PAGE = "<h3>Prize Payouts</h3><table><tr><td>1st</td><td>$500.00</td></tr><tr><td>2nd - 5th</td><td>$100.00</td></tr></table>"


def test_finds_only_few_entry_rooms_on_small_classic_and_showdown():
    s = R.find_rooms(DATA, dt.date(2026, 12, 16))
    assert [(x["type"], x["group"]) for x in s] == [("Classic", 11), ("Showdown", 13)]
    assert [r["id"] for r in s[0]["rooms"]] == [2, 3] and [r["id"] for r in s[1]["rooms"]] == [6]
    assert s[0]["rooms"][0]["rake"] == 0.14          # 1 - 2150 / (5 x 500)


def test_first_prize_and_markdown(tmp_path):
    s = R.write(DATA, dt.date(2026, 12, 16), tmp_path, fetch_page=lambda url: PAGE)
    assert s[0]["rooms"][0]["first"] == 500.0
    md = (tmp_path / "rooms.md").read_text()
    assert "| $5 | 5 | 500 | 40 | $2,150 | $500 | 14% | NBA $5 Fast Break [5 Entry Max] | 2 |" in md
    assert "Showdown  (SAS vs BOS)" in md or "Showdown (SAS vs BOS)" in md
    assert "| $10 | SE |" in md


def test_first_prize_stops_at_dk_refusal():
    s = R.find_rooms(DATA, dt.date(2026, 12, 16))
    def boom(url):
        raise RuntimeError("403")
    assert R.add_first_prizes(s, boom) == 0 and all(r["first"] is None for x in s for r in x["rooms"])


def test_no_rooms_day(tmp_path):
    R.write(DATA, dt.date(2026, 12, 20), tmp_path, prizes=False)
    assert "No NBA Classic slate" in (tmp_path / "rooms.md").read_text()


def test_lobby_command_writes_rooms_md_without_network(tmp_path):
    NN.cmd_lobby(SimpleNamespace(date="2026-12-16", out_dir=str(tmp_path)), data=DATA)
    assert (tmp_path / "lobby.md").exists() and "Fast Break" in (tmp_path / "rooms.md").read_text()

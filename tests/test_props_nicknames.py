"""Props lines filed under another spelling of a first name (12/31: the books' Matthew Hibner = DraftKings' Matt Hibner)."""
import sys

from conftest import JOBS

sys.path.insert(0, str(JOBS))
import props  # noqa: E402


def idx(*players):
    out = {}
    for name, team in players:
        out.setdefault(props.norm_name(name), []).append({"player_name": name, "team": team})
    return out


def test_nickname_line_reaches_the_slate_player():
    slate = idx(("Matt Hibner", "BAL"), ("Joe Burrow", "CIN"))
    names = props.slate_names({"matthew hibner", "joe burrow"}, slate, {"matthew hibner": {"BAL", "CIN"}, "joe burrow": {"BAL", "CIN"}})
    assert names == {"matthew hibner": "matt hibner"}
    got = props.rename({"matthew hibner": ({"player_reception_yds": 15.5}, 0.1), "joe burrow": ({}, 0.0)}, names)
    assert got == {"matt hibner": ({"player_reception_yds": 15.5}, 0.1), "joe burrow": ({}, 0.0)}


def test_kalshi_single_team_and_team_aliases():
    assert props.slate_names({"michael evans"}, idx(("Mike Evans", "LA")), {"michael evans": "LAR"}) == {"michael evans": "mike evans"}


def test_never_guesses():
    f = props.slate_names
    t = {"matthew hibner": {"BAL", "CIN"}}
    assert f({"matthew hibner"}, idx(("Matt Hibner", "NYJ")), t) == {}                        # wrong team
    assert f({"matthew hibner"}, idx(("Matt Hibner", "BAL")), {}) == {}                       # team unknown
    assert f({"matthew hibner"}, idx(("Matt Hibner", "BAL"), ("Matthew Hibner", "CIN")), t) == {}   # exact name exists
    assert f({"matthew hibner"}, idx(("Mark Hibner", "BAL")), t) == {}                        # different first name
    assert f({"michael smith"}, idx(("Mike Smith", "BAL"), ("Mike Smith", "CIN")), {"michael smith": {"BAL", "CIN"}}) == {}  # two fit


def test_existing_entry_is_kept():
    assert props.rename({"matthew x": 1, "matt x": 2}, {"matthew x": "matt x"}) == {"matt x": 2}

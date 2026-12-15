"""--ext-missing on a Sun-Mon slate (Q497, 12/10): a later-day team (MNF) whose books show the QB and rush/TD markets but
no receiving line yet must not have its WRs/TEs cut to x.4/.5. Same-day teams keep the old rule."""
import build_lineups as bl

SPEC = "QB=0.15,RB=0.8,WR=0.4,TE=0.5"


def team(t, game_info, posted_pos):
    """A team of 1 QB, 3 RB, 4 WR, 2 TE; the first player of each position in posted_pos has a props row."""
    rows, have = [], set()
    for pos, k in (("QB", 1), ("RB", 3), ("WR", 4), ("TE", 2)):
        for i in range(k):
            pid = f"{t}{pos}{i}"
            rows.append({"site_player_id": pid, "team": t, "position": pos, "mean": 10.0, "game_info": game_info})
            if posted_pos.get(pos, 0) > i:
                have.add(pid)
    return rows, have


def means(rows, t, pos):
    return [r["mean"] for r in rows if r["team"] == t and r["position"] == pos]


def build(mon_posted):
    sun, h1 = team("BUF", "BUF@GB 12/13/2026 01:00PM ET", {"QB": 1, "RB": 2, "WR": 2, "TE": 1})
    mon, h2 = team("PIT", "PIT@JAX 12/14/2026 08:15PM ET", mon_posted)
    rows = sun + mon
    n = bl.apply_missing(rows, None, h1 | h2, SPEC)
    return rows, n


def test_monday_team_without_receiving_markets_is_not_discounted():
    rows, n = build({"QB": 1, "RB": 3})                       # QB + 3 RBs posted, no WR/TE receiving market yet
    assert means(rows, "PIT", "WR") == [10.0] * 4 and means(rows, "PIT", "TE") == [10.0] * 2
    assert means(rows, "BUF", "WR")[2:] == [4.0, 4.0]          # Sunday team: unposted WRs still discounted
    assert n == 1 + 2 + 1                                       # BUF: RB, 2 WR, TE


def test_monday_team_with_receiving_markets_keeps_the_discount():
    rows, n = build({"QB": 1, "RB": 1, "WR": 2})
    assert means(rows, "PIT", "WR") == [10.0, 10.0, 4.0, 4.0]
    assert means(rows, "PIT", "TE") == [5.0, 5.0]
    assert means(rows, "PIT", "RB") == [10.0, 8.0, 8.0]          # one RB posted: the other two keep the x.8


def test_monday_team_without_rb_markets_keeps_its_rbs():
    rows, n = build({"QB": 1, "WR": 3, "TE": 1})               # Q624: wk14 JAX had QB/WR/TE lines but no complete RB market
    assert means(rows, "PIT", "RB") == [10.0] * 3
    assert means(rows, "PIT", "WR") == [10.0, 10.0, 10.0, 4.0] and means(rows, "PIT", "TE") == [10.0, 5.0]
    assert means(rows, "BUF", "RB") == [10.0, 10.0, 8.0]         # Sunday team unchanged


def test_single_day_slate_unchanged():
    rows, have = team("BUF", "BUF@GB 12/13/2026 01:00PM ET", {"QB": 1, "RB": 3})
    assert bl.apply_missing(rows, None, have, SPEC) == 4 + 2
    assert means(rows, "BUF", "WR") == [4.0] * 4

"""DraftKings locks a player INTO HIS SLOT at kickoff. These tests hold three things:
  1. the builder gives the FLEX to the latest kickoff, so a late swap has room to work with;
  2. fit_slots only accepts lineups whose locked players stay where they were entered;
  3. the late swap (quick and full) never produces a lineup that would need a locked player to move.
"""
import csv
import json
from collections import Counter

from conftest import run_main
from test_sunday import board, ext_flags, recorded

SITE = {"cap": 50000, "slots": ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"], "max_team": 8, "def": "DST"}
EARLY, LATE = "AAA@BBB 12/06/2026 01:00PM ET", "CCC@DDD 12/06/2026 04:25PM ET"


def P(i, pos, sal, game=EARLY):
    return {"site_player_id": str(i), "player_name": f"{pos}{i}", "position": pos, "salary": sal, "game_info": game}


def nine(**over):
    """QB, 3 RB, 3 WR, TE, DST: the third RB is the spare. Override any player by name."""
    ps = dict(qb=P(1, "QB", 7000), rb_a=P(2, "RB", 8000), rb_b=P(3, "RB", 6000), rb_c=P(4, "RB", 4500), wr_a=P(5, "WR", 7500),
              wr_b=P(6, "WR", 5500), wr_c=P(7, "WR", 3500), te=P(8, "TE", 4000), dst=P(9, "DST", 3000))
    ps.update(over)
    return ps


def test_flex_goes_to_the_latest_kickoff_of_the_spare_position():
    import build_lineups as bl
    ps = nine(rb_a=P(2, "RB", 8000, LATE))                          # the most expensive back plays late
    s = bl.assign_slots(list(ps.values()), SITE)
    assert s["FLEX"] is ps["rb_a"]                                  # he takes the FLEX, not the cheapest back
    assert {s["RB1"]["site_player_id"], s["RB2"]["site_player_id"]} == {"3", "4"}
    assert sorted(p["site_player_id"] for p in s.values()) == [str(i) for i in range(1, 10)]   # same nine players, each once
    assert [s[k]["position"] for k in ("QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE", "DST")] == ["QB", "RB", "RB", "WR", "WR", "WR", "TE", "DST"]


def test_flex_is_unchanged_when_kickoffs_are_equal_or_unknown():
    import build_lineups as bl
    ps = nine()
    s = bl.assign_slots(list(ps.values()), SITE)
    assert s["FLEX"] is ps["rb_c"] and s["RB1"] is ps["rb_a"] and s["RB2"] is ps["rb_b"]      # the old rule: cheapest back at FLEX
    for p in ps.values(): p["game_info"] = None
    assert bl.assign_slots(list(ps.values()), SITE)["FLEX"] is ps["rb_c"]
    # a late player at a position WITHOUT the spare does not move anything
    ps = nine(wr_a=P(5, "WR", 7500, LATE))
    assert bl.assign_slots(list(ps.values()), SITE)["FLEX"] is ps["rb_c"]
    # two late backs: the pricier one stays in an RB slot only if the other is later
    ps = nine(rb_a=P(2, "RB", 8000, LATE), rb_c=P(4, "RB", 4500, LATE))
    assert bl.assign_slots(list(ps.values()), SITE)["FLEX"] is ps["rb_c"]                      # same kickoff: nothing to gain, old order kept


def test_fit_slots_keeps_locked_players_where_they_were_entered():
    import build_lineups as bl
    ps = nine(wr_c=P(7, "WR", 3500, LATE), te=P(8, "TE", 4000, LATE))
    s0 = bl.assign_slots(list(ps.values()), SITE)
    assert s0["FLEX"] is ps["rb_c"]
    fixed = {k: p for k, p in s0.items() if p["game_info"] == EARLY}            # everyone early is locked, the FLEX back included
    # swap the open WR for another WR: fine
    new = [p for p in ps.values() if p is not ps["wr_c"]] + [P(20, "WR", 3600, LATE)]
    s = bl.fit_slots(new, SITE, fixed)
    assert s is not None and all(s[k] is p for k, p in fixed.items()) and s["WR3"]["site_player_id"] == "20"
    # swap the open WR for a back: the locked FLEX back would have to move to make room -> not enterable
    assert bl.fit_slots([p for p in ps.values() if p is not ps["wr_c"]] + [P(21, "RB", 3600, LATE)], SITE, fixed) is None
    # swap the open TE for a WR: no tight end left for the TE slot -> not enterable
    assert bl.fit_slots([p for p in ps.values() if p is not ps["te"]] + [P(22, "WR", 3600, LATE)], SITE, fixed) is None
    # nothing locked: the same as assign_slots
    assert bl.fit_slots(list(ps.values()), SITE, {}) == s0


def test_fit_slots_uses_an_open_flex_for_any_flex_position():
    import build_lineups as bl
    ps = nine(rb_a=P(2, "RB", 8000, LATE), wr_c=P(7, "WR", 3500, LATE))
    s0 = bl.assign_slots(list(ps.values()), SITE)
    assert s0["FLEX"] is ps["rb_a"]                                              # the late back holds the FLEX, so it is still open
    fixed = {k: p for k, p in s0.items() if p["game_info"] == EARLY}
    assert "FLEX" not in fixed
    for pos in ("RB", "WR", "TE"):                                               # the late back can be replaced by any of the three
        s = bl.fit_slots([p for p in ps.values() if p is not ps["rb_a"]] + [P(30, pos, 5000, LATE)], SITE, fixed)
        assert s is not None and all(s[k] is p for k, p in fixed.items())
        assert "30" in {p["site_player_id"] for p in s.values()} and s["FLEX"]["game_info"] == LATE and s["FLEX"]["position"] == pos
    # the bounds the full swap hands the solver say the same thing
    assert bl.slot_bounds(fixed, SITE) == {"RB": (2, 3), "WR": (3, 4), "TE": (1, 2)}
    locked_flex = {**fixed, "FLEX": ps["rb_a"]}
    assert bl.slot_bounds(locked_flex, SITE) == {"RB": (3, 3), "WR": (3, 3), "TE": (1, 1)}


def test_fit_slots_rejects_malformed_input():
    import build_lineups as bl
    ps = nine()
    s0 = bl.assign_slots(list(ps.values()), SITE)
    assert bl.fit_slots(list(ps.values())[:8], SITE, {"QB": ps["qb"]}) is None                       # eight players
    assert bl.fit_slots(list(ps.values()), SITE, {"QB": P(99, "QB", 5000)}) is None                 # the locked player is not in the lineup
    assert bl.fit_slots(list(ps.values()), SITE, {"BENCH": ps["qb"]}) is None                       # not a slot
    two_qb = [p for p in ps.values() if p is not ps["rb_c"]] + [P(40, "QB", 5000)]
    assert bl.fit_slots(two_qb, SITE, {"DST": ps["dst"]}) is None                                   # two quarterbacks
    assert bl.fit_slots(list(ps.values()), SITE, dict(s0)) == s0                                    # everything locked: unchanged


def _entry_slots(db, monkeypatch, tmp_path, now, extra=()):
    """Run the late swap against a DraftKings edit file; returns ({idx: {slot: player id}}, the JSON report)."""
    ss, _ = ext_flags(db, monkeypatch, tmp_path)
    n = len(recorded(db))
    ent = tmp_path / "DKEntries.csv"
    hdr = ["Entry ID", "Contest Name", "Contest ID", "Entry Fee", "QB", "RB", "RB", "WR", "WR", "WR", "TE", "FLEX", "DST"]
    with open(ent, "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr)
        for k in range(n): w.writerow([f"51{k:08d}", "Contest", "1", "$3"] + [""] * 9)
    out, js = tmp_path / f"o{now[-5:].replace(':', '')}.csv", tmp_path / f"o{now[-5:].replace(':', '')}.json"
    rc = run_main("late_swap", ["--contest", "gpp", "--stack", "2"] + ss + list(extra) + ["--entries", str(ent), "--out", str(out), "--json", str(js), "--now", now], monkeypatch)
    assert rc == 0
    keys = ["QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE", "FLEX", "DST"]
    rows = list(csv.reader(open(out)))[1:]
    slots = {k + 1: dict(zip(keys, [c.rsplit("(", 1)[1].rstrip(")") for c in r[4:13]])) for k, r in enumerate(rows) if r[4]}
    return slots, json.load(open(js))


def test_late_swaps_never_move_a_locked_player(db, monkeypatch, tmp_path):
    """Before any kickoff the file is the uploaded entry. At 3:50 PM (early games final) a full swap and a scratched late
    player must both leave every started player in the slot he was entered in, and every written lineup must be legal."""
    b = board(db)
    games = {g["game_id"]: g for g in db.rows("games")}
    started = lambda i: (games.get(b[i].get("game_id")) or {}).get("gametime", "13:00") < "15:50"
    entered, _ = _entry_slots(db, monkeypatch, tmp_path, "2026-09-27T09:40")
    assert len(entered) == len(recorded(db))
    # the busiest late-game player is scratched, so the quick swap has real work to do on top of the full swap
    late_use = Counter(i for L in recorded(db) for i in L["player_ids"] if not started(i) and b[i]["position"] in ("RB", "WR", "TE"))
    scratched = b[late_use.most_common(1)[0][0]]["player_name"]
    for extra in (["--full"], ["--exclude", scratched], ["--full", "--exclude", scratched]):
        after, rep = _entry_slots(db, monkeypatch, tmp_path, "2026-09-27T15:50", extra)
        assert rep["unenterable"] == []
        changed = 0
        for idx, was in entered.items():
            now = after[idx]
            for slot, pid in was.items():
                if started(pid):
                    assert now[slot] == pid, f"lineup {idx}: {b[pid]['player_name']} left the {slot} slot after his game started"
            pos = {s: b[i]["position"] for s, i in now.items()}
            assert pos["QB"] == "QB" and pos["DST"] == "DST" and pos["TE"] == "TE" and pos["FLEX"] in ("RB", "WR", "TE")
            assert all(pos[s] == "RB" for s in ("RB1", "RB2")) and all(pos[s] == "WR" for s in ("WR1", "WR2", "WR3"))
            assert len(set(now.values())) == 9 and sum(float(b[i]["salary"]) for i in now.values()) <= SITE["cap"]
            changed += now != was
        if "--exclude" in extra:
            assert changed >= 1 and not any(b[i]["player_name"] == scratched for now in after.values() for i in now.values())


def test_built_lineups_put_a_late_player_in_the_flex_when_they_can(db, monkeypatch, tmp_path):
    """The uploaded slot order of the recorded lineups: whenever the spare position has a player with a later kickoff
    than the others, he is the one in the FLEX."""
    import build_lineups as bl
    b = board(db)
    hits = 0
    for L in recorded(db):
        ps = [b[i] for i in L["player_ids"]]
        s = bl.assign_slots(ps, SITE)
        same = [p for p in ps if p["position"] == s["FLEX"]["position"]]
        assert bl._kickoff(s["FLEX"]) == max(bl._kickoff(p) for p in same)
        hits += len({bl._kickoff(p) for p in same}) > 1
    assert hits >= 1                                                 # the fixture really exercises the rule

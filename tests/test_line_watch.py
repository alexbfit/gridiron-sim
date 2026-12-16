"""Q643 line watch: list players whose sim is far from the first props line; grade uses the sim in force at that time."""
import line_watch as lw


def row(pid, method, mean, t, pos="WR"):
    return {"site_player_id": pid, "player_name": pid, "position": pos, "team": "BUF", "salary": 5000,
            "method": method, "mean": mean, "updated_at": f"2026-12-{t}T12:00:00+00:00"}


def test_watch_and_grade():
    hist = [row("a", "sim", 15.0, 14), row("a", "props", 10.0, 16), row("a", "sim", 9.0, 17),     # sim at open 15 -> line up
            row("b", "sim", 6.0, 14), row("b", "props", 10.0, 16),                                    # sim at open 6 -> line down
            row("c", "sim", 10.5, 14), row("c", "props", 10.0, 16)]
    live = [row("a", "props", 12.0, 20), row("a", "sim", 16.0, 20), row("b", "props", 11.0, 20), row("b", "sim", 5.0, 20),
            row("c", "props", 13.0, 20), row("c", "sim", 10.6, 20)]
    v = lw.versions(hist, live)
    w = {r["player"]: r for r in lw.watch_rows(v, 3.0)}
    assert set(w) == {"a", "b"} and w["a"]["direction"] == "UP" and w["b"]["direction"] == "DOWN"
    assert w["a"]["moved_toward_sim"] is True and w["b"]["moved_toward_sim"] is False
    g = lw.grade_slate(v)
    assert g[3.0][:2] == (2, 1)                 # a hit (15 vs 10, moved up), b miss (6 vs 10, moved up)
    assert g[1.0][:2] == (2, 1)                 # c: sim 10.5 is under 1 pt off -> not counted
    assert lw.wilson(61, 100)[0] < 0.61 < lw.wilson(61, 100)[1]

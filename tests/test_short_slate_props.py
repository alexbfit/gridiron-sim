"""A short slate whose prop market is complete must get the props setup (12/22: the 3-game Christmas slate had 37 players with full
lines, over its bar of 35, but a flat 100-player floor sent it to the weaker fallback)."""
import ext_projections as xp


def info(db, tmp_path, monkeypatch, n_games, n_rows):
    rest = xp.Rest()
    real = rest.get

    def get(path, params=None, count=False):
        out = real(path, params, count)
        if path == "slates":
            return [dict(r, game_ids=[str(i) for i in range(n_games)]) for r in out]
        if path == "slate_projections":
            return [{"site_player_id": str(i), "mean": 10, "components": {"src": ["odds"]}, "updated_at": "2026-12-22T20:33:00Z"}
                    for i in range(n_rows)]
        return out
    rest.get = get
    monkeypatch.setattr(xp, "write_props", lambda board, props, *a: (len(props), 0))
    return xp.choose(rest, "DK-2026-03-main", "auto", str(tmp_path), root=tmp_path)


def test_short_slate_uses_props(db, tmp_path, monkeypatch):
    flags, i = info(db, tmp_path, monkeypatch, 3, 37)
    assert i["setup"] == "props" and "--ext-sim 1.0" in flags


def test_eight_game_main_uses_props_at_its_own_bar(db, tmp_path, monkeypatch):
    need = xp.min_book_props(8)
    assert need < xp.MIN_PROPS_FILE
    assert info(db, tmp_path, monkeypatch, 8, need)[1]["setup"] == "props"


def test_too_few_lines_still_falls_back(db, tmp_path, monkeypatch):
    assert info(db, tmp_path, monkeypatch, 3, 30)[1]["setup"] == "none"
    assert info(db, tmp_path, monkeypatch, 13, 120)[1]["setup"] == "none"

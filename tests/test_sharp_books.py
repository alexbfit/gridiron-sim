"""Sharp books (Pinnacle, Circa) are pulled at no extra cost and saved raw, but kept out of projection medians
until the sharp-blend test passes held out (SHARP_BOOKS_IN_MEDIAN=1 lets them in)."""
import props
import sharp_books
from sports import props_nba

OUT = [("A Player", "player_rush_yds", "Over", -110, 50.5, "draftkings"),
       ("A Player", "player_rush_yds", "Under", -110, 50.5, "draftkings"),
       ("A Player", "player_rush_yds", "Over", -110, 80.5, "pinnacle"),
       ("A Player", "player_rush_yds", "Under", -110, 80.5, "pinnacle")]


def test_props_books_are_ten_and_include_sharp():
    books = sharp_books.PROPS_BOOKS.split(",")
    assert len(books) <= 10            # more than 10 named books costs a second region
    assert {"pinnacle", "circasports"} <= set(books)


def test_nfl_median_skips_sharp_books(monkeypatch):
    monkeypatch.delenv("SHARP_BOOKS_IN_MEDIAN", raising=False)
    (lines, _), = props.collect(OUT).values()
    assert lines["player_rush_yds"] == 50.5
    monkeypatch.setenv("SHARP_BOOKS_IN_MEDIAN", "1")
    (lines, _), = props.collect(OUT).values()
    assert lines["player_rush_yds"] == 65.5


def test_nba_means_skip_sharp_books(monkeypatch):
    nba = [(p, m.replace("rush_yds", "points"), lab, pr, pt, b) for p, m, lab, pr, pt, b in OUT]
    monkeypatch.delenv("SHARP_BOOKS_IN_MEDIAN", raising=False)
    only_dk = props_nba.collect_outcomes(nba[:2])
    assert props_nba.collect_outcomes(nba) == only_dk
    monkeypatch.setenv("SHARP_BOOKS_IN_MEDIAN", "1")
    assert props_nba.collect_outcomes(nba) != only_dk

"""contest_terms (Q552): parse DK's payout table, compute the PA terms, flag >10% drift."""
import contest_terms as ct

PAGE = """<div class="prize-payouts"> <label>Prize Payouts</label> <table class="dk-grid"> <tr><th>Position Count</th><th>Description</th></tr>
<tr> <td>1st</td> <td>$50,000.00</td> </tr> <tr> <td>2nd</td> <td>$25,000.00</td> </tr> <tr> <td>3rd - 4th</td> <td>$10,000.00</td> </tr>
<tr> <td>5th - 12th</td> <td>$1,000.00</td> </tr> <tr> <td>13th - 40,000th</td> <td>$5.00</td> </tr></table>"""


def test_parse_and_terms():
    lad = ct.parse_ladder(PAGE)
    assert lad[0] == (1, 1, 50000.0) and lad[2] == (3, 4, 10000.0) and lad[-1] == (13, 40000, 5.0)
    t = ct.terms({"id": 1, "n": "PA", "a": 3, "m": 178359, "nt": 10, "po": 450000}, lad)
    assert t["first"] == 50000 and t["top10"] == 50000 + 25000 + 20000 + 6000 and t["paid"] == 40000
    assert abs(t["paid_share"] - 40000 / 178359) < 1e-4


def test_drift():
    ref = {"first": 50000, "top10": 114000, "max": 178359, "paid": 40000, "paid_share": .224, "pool": 450000}
    same = dict(ref)
    assert ct.drift(same, ref, .1) == []
    moved = dict(ref, first=40000, max=200000)
    f = ct.drift(moved, ref, .1)
    assert any(x.startswith("first") for x in f) and any(x.startswith("max") for x in f) and len(f) == 2

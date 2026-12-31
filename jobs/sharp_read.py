"""Info only: what the sharp books (Pinnacle, Circa) say about one game vs the rest of the market.

Reads the newest raw props pull for a slate (data/props_live/nfl/<slate>/*.json.gz, saved by props.py since PR 91) and
pulls the game's main lines (spreads, totals, team totals) per book from the Odds API (~3 credits). Prints, per player and
market, the sharp devigged line/probability next to the consensus of the other books, and the main lines by book.
Usage: python jobs/sharp_read.py --slate-key DK-2026-15-sdsflac --home LAC --away SF   (or --flex <DK salary csv>)
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import statistics as st
import sys
import urllib.parse
import urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
SHARP = {"pinnacle", "circasports"}
API = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl"


def p_of(price):
    price = float(price)
    return 100 / (price + 100) if price > 0 else -price / (-price + 100)


def devig_pairs(rows):
    """rows: [(label, price, point)] for one book/player/market -> (point, P(over)) devigged, or None."""
    o = [r for r in rows if r[0] == "Over"]; u = [r for r in rows if r[0] == "Under"]
    if o and u and o[0][2] == u[0][2]:
        po, pu = p_of(o[0][1]), p_of(u[0][1])
        return o[0][2], po / (po + pu)
    y = [r for r in rows if r[0] == "Yes"]
    n = [r for r in rows if r[0] == "No"]
    if y and n:
        py, pn = p_of(y[0][1]), p_of(n[0][1]); return None, py / (py + pn)
    if y:
        return None, p_of(y[0][1]) * 0.88
    return None


def props(slate):
    fs = sorted(glob.glob(f"data/props_live/nfl/{slate}/*.json.gz"))
    if not fs:
        print("no raw props pull saved for this slate"); return
    d = json.load(gzip.open(fs[-1], "rt"))
    print(f"SHARP props pull {d['pulled']} ({len(d['outcomes'])} outcomes)")
    g = defaultdict(list)
    for ev, game, player, market, label, price, point, book in d["outcomes"]:
        if price is None:
            continue
        g[(player, market, book)].append((label, price, point))
    by = defaultdict(dict)
    for (player, market, book), rows in g.items():
        r = devig_pairs(rows)
        if r:
            by[(player, market)][book] = r
    books = sorted({b for v in by.values() for b in v})
    print("SHARP books in pull: " + ", ".join(books))
    print(f"SHARP {'player':24} {'market':22} {'sharp line':>10} {'P(over)':>7} | {'rest line':>9} {'P(over)':>7} | n_sharp n_rest | lean")
    for (player, market), bk in sorted(by.items()):
        sh = [v for b, v in bk.items() if b in SHARP]; rs = [v for b, v in bk.items() if b not in SHARP]
        if not sh or not rs:
            continue
        def summ(vs):
            pts = [v[0] for v in vs if v[0] is not None]
            return (st.median(pts) if pts else None), st.mean(v[1] for v in vs)
        sl, sp = summ(sh); rl, rp = summ(rs)
        lean = ""
        if sl is not None and rl is not None:
            if sl > rl or (sl == rl and sp > rp + 0.03): lean = "SHARP HIGHER"
            elif sl < rl or (sl == rl and sp < rp - 0.03): lean = "sharp lower"
        elif sp > rp + 0.03: lean = "SHARP HIGHER"
        elif sp < rp - 0.03: lean = "sharp lower"
        f = lambda x: "-" if x is None else f"{x:g}"
        print(f"SHARP {player:24} {market:22} {f(sl):>10} {sp:7.3f} | {f(rl):>9} {rp:7.3f} | {len(sh)} {len(rs)} | {lean}")


def main_lines(home, away):
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        print("no ODDS_API_KEY"); return
    from props import NAME_TO_ABBR
    q = urllib.parse.urlencode({"apiKey": key})
    evs = json.load(urllib.request.urlopen(f"{API}/events?{q}", timeout=60))
    ev = next((e for e in evs if NAME_TO_ABBR.get(e["home_team"]) == home and NAME_TO_ABBR.get(e["away_team"]) == away), None)
    if not ev:
        print("SHARP main: event not found"); return
    q = urllib.parse.urlencode({"apiKey": key, "markets": "spreads,totals,team_totals,h2h", "oddsFormat": "american",
                                "bookmakers": "pinnacle,circasports,fanduel,draftkings,betmgm,williamhill_us,betonlineag,bovada,fanatics,betrivers"})
    r = urllib.request.urlopen(f"{API}/events/{ev['id']}/odds?{q}", timeout=60)
    d = json.load(r)
    print(f"SHARP main lines (credits left {r.headers.get('x-requests-remaining')})")
    for b in d.get("bookmakers", []):
        parts = []
        for m in b.get("markets", []):
            for o in m.get("outcomes", []):
                nm = NAME_TO_ABBR.get(o.get("name"), o.get("name"))
                desc = NAME_TO_ABBR.get(o.get("description", ""), o.get("description", ""))
                parts.append(f"{m['key']}:{desc + ' ' if desc else ''}{nm} {o.get('point', '')} {o.get('price')}")
        print(f"SHARP MAIN {b['key']:14} " + " | ".join(parts))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--slate-key", required=True); ap.add_argument("--home"); ap.add_argument("--away")
    ap.add_argument("--flex", help="DK salary CSV: read away/home from its Game Info")
    a = ap.parse_args()
    if a.flex and not (a.home and a.away):
        import csv
        gi = next(r["Game Info"] for r in csv.DictReader(open(a.flex, encoding="utf-8-sig")) if "@" in (r.get("Game Info") or ""))
        a.away, a.home = gi.split("@")[0], gi.split("@")[1].split()[0]
    try:
        props(a.slate_key)
    except Exception as e:  # noqa: BLE001
        print(f"SHARP props failed: {e}")
    try:
        main_lines(a.home, a.away)
    except Exception as e:  # noqa: BLE001
        print(f"SHARP main lines failed: {e}")

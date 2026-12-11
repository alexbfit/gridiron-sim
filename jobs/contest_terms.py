"""Contest-terms check (research queue Q552): has DraftKings changed the Play-Action room we play? Info-only.

Every PA decision (k3, the t3x4+8 20, the big-win objective) was judged on a prize ladder and field size. This reads the main
slate's $3 20-max Play-Action rooms from the public lobby and each room's payout table from the public contest-details page,
then compares the terms with the reference in data/contest_terms/pa_reference.json:
  first     1st prize           top10     sum of places 1-10        max       max entries
  paid      places paid         paid_share = paid / max             pool      total prizes (lobby)
A term that moves more than --tol (10%) from the reference is a flag. Results go to the run log (task_runs, task 'contest-terms');
--alert writes a short Markdown note for the workflow. Lobby and payout data are public, so the note can name the room.

  python contest_terms.py                     # print
  python contest_terms.py --alert alert.md    # workflow call
  python contest_terms.py --set-reference     # store this week's terms as the reference (do this only when the lab ladder changes)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys

from fetch_dk_salaries import ET, fetch, list_groups, lobby, pick_main

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "data", "contest_terms", "pa_reference.json")
DETAILS = "https://www.draftkings.com/contest/detailspop?contestId={cid}"
TERMS = ("first", "top10", "max", "paid", "paid_share", "pool")


def parse_ladder(page: str) -> list[tuple[int, int, float]]:
    """[(from_place, to_place, prize)] from the details page's 'Prize Payouts' table (cash prizes only)."""
    i = page.find("Prize Payouts")
    if i < 0:
        return []
    out = []
    for a, b in re.findall(r"<td>\s*([^<]+?)\s*</td>\s*<td>\s*([^<]+?)\s*</td>", page[i:]):
        a, b = html.unescape(a), html.unescape(b)
        m = re.match(r"([\d,]+)(?:st|nd|rd|th)(?:\s*-\s*([\d,]+)(?:st|nd|rd|th))?$", a)
        v = re.match(r"\$([\d,]+(?:\.\d+)?)$", b)
        if not m or not v:
            continue
        lo = int(m.group(1).replace(",", "")); hi = int((m.group(2) or m.group(1)).replace(",", ""))
        out.append((lo, hi, float(v.group(1).replace(",", ""))))
    return out


def terms(contest: dict, ladder: list[tuple[int, int, float]]) -> dict:
    prize = lambda k: next((p for lo, hi, p in ladder if lo <= k <= hi), 0.0)
    paid = max((hi for _, hi, _ in ladder), default=0)
    mx = int(contest.get("m") or 0)
    return {"id": contest.get("id"), "name": contest.get("n"), "fee": float(contest.get("a") or 0), "max": mx, "entries": int(contest.get("nt") or 0),
            "pool": float(contest.get("po") or 0), "first": prize(1), "top10": sum(prize(k) for k in range(1, 11)), "paid": paid,
            "paid_share": round(paid / mx, 4) if mx else None, "ladder_rows": len(ladder)}


def drift(t: dict, ref: dict, tol: float) -> list[str]:
    out = []
    for k in TERMS:
        a, b = t.get(k), ref.get(k)
        if a is None or not b:
            continue
        if abs(a - b) / abs(b) > tol:
            out.append(f"{k} {b:,.4g} -> {a:,.4g} ({(a - b) / b:+.0%})")
    return out


def pa_rooms(now: dt.datetime) -> list[dict]:
    d = lobby("NFL"); groups = [g for g in list_groups(data=d) if g["contest_type"] == 21 and g["start"]]
    main = pick_main(groups, now)
    if not main:
        return []
    cs = [c for c in d.get("Contests", []) if int(c.get("dg") or 0) == main["id"] and float(c.get("a") or 0) == 3 and int(c.get("mec") or 0) == 20]
    return sorted(cs, key=lambda c: -int(c.get("m") or 0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alert"); ap.add_argument("--tol", type=float, default=0.10)
    ap.add_argument("--set-reference", action="store_true"); ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(ET)
    rooms = pa_rooms(now)
    if not rooms:
        print("no main-slate $3 20-max room in the lobby"); return
    big = rooms[0]                                     # the big Play-Action room
    lad = parse_ladder(fetch(DETAILS.format(cid=big["id"])).decode("utf-8", "replace"))
    t = terms(big, lad)
    print(f"{t['name']} ({t['id']}): max {t['max']:,}, pool ${t['pool']:,.0f}, 1st ${t['first']:,.0f}, top 10 ${t['top10']:,.0f}, "
          f"paid {t['paid']:,} ({(t['paid_share'] or 0):.1%}), {t['ladder_rows']} ladder rows")
    if a.set_reference:
        os.makedirs(os.path.dirname(REF), exist_ok=True)
        json.dump({**t, "set_at": now.isoformat(timespec="minutes")}, open(REF, "w"), indent=1)
        print(f"reference -> {REF}"); return
    ref = json.load(open(REF)) if os.path.exists(REF) else {}
    flags = drift(t, ref, a.tol) if ref else ["no reference stored"]
    if not t["ladder_rows"]:
        flags.append("payout table not readable from the contest page")
    print("flags: " + ("; ".join(flags) or "none"))
    if not a.no_log:
        path = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "contest_terms.json")
        json.dump({"terms": t, "reference": ref, "flags": flags}, open(path, "w"))
        subprocess.run([sys.executable, os.path.join(HERE, "runlog.py"), "--task", "contest-terms", "--status", "warn" if flags else "ok",
                        "--source", "github", "--summary", "; ".join(flags) or "terms match the reference", "--details-file", path],
                       check=False, timeout=120)
    if a.alert and flags:
        open(a.alert, "w").write(f"**Contest terms, {now:%a %b %d %I:%M %p} ET:** {t['name']} ({t['id']}) moved more than "
                                 f"{a.tol:.0%} from the lab reference: " + "; ".join(flags) + ". The PA rules were judged on the old terms.\n")


if __name__ == "__main__":
    main()

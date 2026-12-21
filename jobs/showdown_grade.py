"""
Grade a Showdown build (jobs/showdown.py build.json) against what really happened, with no manual downloads.

  python jobs/showdown_grade.py --build out/showdown/build.json --contest 198502097 [--date 2026-12-07]

  1. Final DraftKings points per player from ESPN's public box score for the game (passing / rushing / receiving
     yards, TDs, receptions, 300/100-yard bonuses, INTs, fumbles lost; kicker FGs by distance from the scoring plays
     plus XPs; DST from points allowed, sacks, takeaways, return / defensive TDs). Two-point conversions are not in
     the box score and are left out (a 2-point miss at most per player).
  2. The contest from DraftKings' public contest API: entry count, fee and the payout table.
  3. The contest leaderboard from DraftKings' public scores API, when it answers without a login: the real
     field's scores, so each lineup gets a real rank and prize (ties share the tied places' prizes).
     When it does not answer, the report says so and gives points only.
Writes grade.md (also printed) and grade.json next to the build.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import norm_name  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Safari/537.36",
      "Accept": "application/json, text/plain, */*"}     # DK's API answers 403 to a bare "Mozilla/5.0"
ESPN_BOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates={d}"
ESPN_SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}"
DK_CONTEST = "https://api.draftkings.com/contests/v1/contests/{cid}?format=json"
DK_LEADERBOARD = "https://api.draftkings.com/scores/v1/leaderboards/{cid}?format=json&embed=leaderboard"
ABBR = {"WSH": "WAS", "LAR": "LA"}


def get_json(url, timeout=60):
    if "draftkings.com" in url:                          # DK 403s the browser UA from Actions since 12/15: same retry as salaries
        from fetch_dk_salaries import fetch
        return json.loads(fetch(url, timeout))
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.load(r)


# ------------------------------------------------------------------ actual points (ESPN box score)
def _num(v):
    try:
        return float(str(v).split("/")[0].replace(",", ""))
    except ValueError:
        return 0.0


def dk_points_from_summary(summ: dict) -> dict:
    """{norm_name or DST team nickname (lower): DK points} from an ESPN game summary."""
    stats: dict[str, dict] = {}
    team_of, nick = {}, {}
    for tb in summ.get("boxscore", {}).get("players", []):
        team = tb["team"].get("abbreviation"); nick[team] = (tb["team"].get("name") or "").lower()
        for cat in tb.get("statistics", []):
            keys = cat.get("keys") or []
            for ath in cat.get("athletes", []):
                n = norm_name(ath["athlete"]["displayName"]); team_of[n] = team
                d = stats.setdefault(n, {})
                for k, v in zip(keys, ath.get("stats", [])):
                    d[f"{cat['name']}.{k.split('/')[0]}"] = _num(v)     # "extraPointsMade/extraPointAttempts" -> made
    pts = {}
    for n, d in stats.items():
        g = lambda k: d.get(k, 0.0)
        pyd, ryd, cyd = g("passing.passingYards"), g("rushing.rushingYards"), g("receiving.receivingYards")
        p = (pyd * 0.04 + g("passing.passingTouchdowns") * 4 - g("passing.interceptions")
             + ryd * 0.1 + g("rushing.rushingTouchdowns") * 6
             + g("receiving.receptions") + cyd * 0.1 + g("receiving.receivingTouchdowns") * 6
             - g("fumbles.fumblesLost")
             + 6 * (g("kickReturns.kickReturnTouchdowns") + g("puntReturns.puntReturnTouchdowns")))
        p += 3 * (pyd >= 300) + 3 * (ryd >= 100) + 3 * (cyd >= 100)
        p += g("kicking.extraPointsMade")
        pts[n] = p
    # kickers: FG points by distance from the scoring plays
    for sp in summ.get("scoringPlays", []):
        m = re.search(r"^(.*?) (\d+) Yd Field Goal", sp.get("text", ""))
        if m:
            n, yd = norm_name(m.group(1)), int(m.group(2))
            pts[n] = pts.get(n, 0.0) + (3 if yd < 40 else 4 if yd < 50 else 5)
    # DST
    comp = summ.get("header", {}).get("competitions", [{}])[0]
    score = {c["team"]["abbreviation"]: int(c.get("score") or 0) for c in comp.get("competitors", [])}
    for team in score:
        opp = [t for t in score if t != team][0]
        pa = score[opp]
        p = 10 if pa == 0 else 7 if pa <= 6 else 4 if pa <= 13 else 1 if pa <= 20 else 0 if pa <= 27 else -1 if pa <= 34 else -4
        mine = [d for n, d in stats.items() if team_of.get(n) == team]
        # defense of `team`: its sacks / INTs / TDs, plus fumbles the opponent lost
        p += sum(d.get("defensive.sacks", 0) for d in mine)
        p += 2 * sum(d.get("interceptions.interceptions", 0) for d in mine)
        # ESPN counts a pick-six in both columns, so take the larger one, not the sum
        p += 6 * sum(max(d.get("defensive.defensiveTouchdowns", 0), d.get("interceptions.interceptionTouchdowns", 0))
                     + d.get("kickReturns.kickReturnTouchdowns", 0) + d.get("puntReturns.puntReturnTouchdowns", 0) for d in mine)
        p += 2 * sum(d.get("fumbles.fumblesLost", 0) for n, d in stats.items() if team_of.get(n) == opp)
        pts[nick.get(team, team.lower())] = p
    return pts


# ------------------------------------------------------------------ contest
def payout_table(detail: dict) -> list[tuple[int, int, float]]:
    out = []
    for p in detail.get("payoutSummary") or []:
        v = sum(float(x.get("value") or 0) for x in p.get("payoutDescriptions") or [] if x.get("currencyType", "Real Dollars") in ("Real Dollars", None))
        out.append((int(p["minPosition"]), int(p["maxPosition"]), v))
    return sorted(out)


def prize_at(table, lo, hi):
    """Mean prize over places lo..hi (a tie shares the tied places' prizes)."""
    tot = 0.0
    for place in range(lo, hi + 1):
        tot += next((v for a, b, v in table if a <= place <= b), 0.0)
    return tot / (hi - lo + 1)


def leaderboard_scores(cid) -> list[float] | None:
    try:
        d = get_json(DK_LEADERBOARD.format(cid=cid))
    except Exception as e:
        print(f"DK leaderboard: no public answer ({e})")
        return None
    rows = d.get("leaderBoard") or d.get("leaderboard") or []
    sc = sorted((float(r.get("fantasyPoints") or 0) for r in rows), reverse=True)
    print(f"DK leaderboard: {len(sc)} entries returned" + (f", top {sc[0]:.2f}" if sc else ""))
    return sc or None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--contest", required=True, help="DraftKings contest id")
    ap.add_argument("--date", default="")
    ap.add_argument("--played", action="append", default=[], help='"CPT|F1|F2|F3|F4|F5" a lineup actually entered, to compare')
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args(argv)
    a.played += [x.strip() for x in os.environ.get("PLAYED", "").split(";") if x.strip()]   # the workflow's input
    b = json.load(open(a.build))
    date = dt.date.fromisoformat(a.date or b["date"])
    lus = b["lineups"]
    teams = {ABBR.get(b["line"]["home"], b["line"]["home"])}
    board = get_json(ESPN_BOARD.format(d=date.strftime("%Y%m%d")))
    eid = None
    for ev in board.get("events", []):
        abbrs = {ABBR.get(c["team"]["abbreviation"], c["team"]["abbreviation"]) for c in ev["competitions"][0]["competitors"]}
        if teams <= abbrs:
            eid = ev["id"]; st = ev["competitions"][0]["status"]["type"]
            print(f"ESPN game {eid} {ev['name']}: {st.get('description')}")
            if not st.get("completed"):
                print("  WARNING: game not final; points are live")
    if not eid:
        raise SystemExit(f"no ESPN game on {date} with {teams}")
    summ = get_json(ESPN_SUMMARY.format(eid=eid))
    pts = dk_points_from_summary(summ)

    def p_of(name):
        k = norm_name(name)
        if k in pts:
            return pts[k]
        k2 = name.strip().lower()
        if k2 in pts:
            return pts[k2]
        return 0.0

    try:
        det = get_json(DK_CONTEST.format(cid=a.contest)).get("contestDetail") or {}
    except Exception as e:                       # grade points anyway; places / prizes need the contest
        print(f"DK contest API: no answer ({e})")
        det = {}
    table = payout_table(det)
    n_ent, fee = int(det.get("entries") or det.get("maximumEntries") or 0), float(det.get("entryFee") or 0)
    print(f"contest {a.contest}: {det.get('name')} · {n_ent:,} entries · ${fee:g} · {len(table)} payout tiers · "
          f"1st ${prize_at(table, 1, 1):,.0f}, min cash place {max((b_ for _, b_, v in table if v > 0), default=0):,}")
    field = leaderboard_scores(a.contest)

    def grade(cpt, flex):
        s = 1.5 * p_of(cpt) + sum(p_of(f) for f in flex)
        if not field:
            return s, None, None
        better = sum(1 for x in field if x > s + 1e-6)
        tied = sum(1 for x in field if abs(x - s) <= 1e-6)
        lo = better + 1; hi = better + max(tied, 1)
        return s, lo, prize_at(table, lo, hi) if table else None

    res = []
    for lu in lus:
        s, rk, pz = grade(lu["cpt"], lu["flex"])
        res.append(dict(rank_in_build=lu["rank"], cpt=lu["cpt"], flex=lu["flex"], points=round(s, 2), place=rk, prize=pz))
    played = []
    for spec in a.played:
        parts = [x.strip() for x in spec.split("|")]
        s, rk, pz = grade(parts[0], parts[1:])
        played.append(dict(cpt=parts[0], flex=parts[1:], points=round(s, 2), place=rk, prize=pz))
    best = sorted(res, key=lambda r: -r["points"])
    md = [f"# Grade: {det.get('name')} ({n_ent:,} entries, ${fee:g})\n",
          "Player DK points (ESPN box score): " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(pts.items(), key=lambda kv: -kv[1])[:24]) + "\n"]
    if field:
        md.append(f"Winning score {field[0]:.2f}; real field from DraftKings' leaderboard ({len(field):,} entries).\n")
    else:
        md.append("DraftKings' leaderboard did not answer without a login, so places and prizes are not available.\n")
    cashed = [r for r in res if r["prize"]]
    md.append(f"{len(res)} lineups: best {best[0]['points']:.2f}" + (f", best place {best[0]['place']:,}" if best[0]['place'] else "")
              + (f", {len(cashed)} cashed, total ${sum(r['prize'] for r in cashed):,.2f} on ${fee * len(res):,.0f}" if field else "") + "\n")
    md.append("| Build # | CPT | FLEX | Points | Place | Prize |")
    md.append("|---|---|---|---|---|---|")
    for r in best[: a.top]:
        md.append(f"| {r['rank_in_build']} | {r['cpt']} | {', '.join(r['flex'])} | {r['points']:.2f} | "
                  f"{r['place'] if r['place'] else '-'} | {('$%.2f' % r['prize']) if r['prize'] is not None else '-'} |")
    if played:
        md.append("\nEntered lineups:")
        for r in played:
            md.append(f"- CPT {r['cpt']} | {', '.join(r['flex'])}: {r['points']:.2f}"
                      + (f", place {r['place']:,}, ${r['prize']:.2f}" if r["place"] else ""))
    out_dir = os.path.dirname(os.path.abspath(a.build))
    open(os.path.join(out_dir, "grade.md"), "w").write("\n".join(md) + "\n")
    json.dump(dict(points=pts, contest=dict(id=a.contest, name=det.get("name"), entries=n_ent, fee=fee, payouts=table),
                   field_top=field[:100] if field else None, lineups=res, played=played),
              open(os.path.join(out_dir, "grade.json"), "w"), indent=1)
    print("\n".join(md))
    return res


if __name__ == "__main__":
    main()

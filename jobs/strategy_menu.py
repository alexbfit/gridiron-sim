"""Weekly strategy menu: four ways to fill the same main-slate entries from one ranked build (Alex, 2027-01-02).

Reads the build's ranked lineups (build_lineups.py --json gpp.json, --out DK_gpp50.csv) and fills the 20 Play-Action and 12 Flea
Flicker entries under each strategy. Nothing is re-ranked: strategies only differ in how many copies and how many entries per QB.

  1 allin    the live plan: #1-#3 four times each, then #4-#11 once (Flea: #1-#3 twice, then #4-#9)
  2 split    the same, but no QB in more than half of the entries (10 of 20, 6 of 12)
  3 diff     every entry a different lineup: #1-#20 (Flea: #1-#12)
  4 spread   every entry different and no QB in more than 4 of 20 (Flea: 3 of 12)

  python strategy_menu.py --json gpp.json --csv DK_gpp50.csv --out-dir menu            # the list, plus upload files for all four
  python strategy_menu.py --json gpp.json --csv DK_gpp50.csv --out-dir menu --pick 2   # only the picked one
Writes menu.json (ranks are 1-based positions in the ranked build, one per entry, in upload order) and DK_<room>_<strategy>.csv."""
import argparse
import csv
import json
import os
from collections import Counter

ROOMS = {"pa": 20, "flea": 12}
STRATEGIES = {
    1: {"key": "allin", "name": "All-in", "pa": ([4, 4, 4], 20), "flea": ([2, 2, 2], 12)},
    2: {"key": "split", "name": "Half and half", "pa": ([4, 4, 4], 10), "flea": ([2, 2, 2], 6)},
    3: {"key": "diff", "name": "20 different", "pa": ([], 20), "flea": ([], 12)},
    4: {"key": "spread", "name": "Spread out", "pa": ([], 4), "flea": ([], 3)},
}


def fill(qbs, n, copies, cap):
    """Ranks (1-based) for n entries. qbs = the QB of each ranked lineup. Walk the ranking; the k-th lineup used gets copies[k] entries
    (then 1 each), trimmed so no QB holds more than cap entries. Returns (ranks, cap used): the cap is raised by one at a time
    when the ranked lineups can't fill n entries under it."""
    if not qbs:
        raise ValueError("no lineups")
    while True:
        used, out, k = Counter(), [], 0
        for rank, qb in enumerate(qbs, 1):
            w = min(copies[k] if k < len(copies) else 1, cap - used[qb], n - len(out))
            if w <= 0:
                continue
            used[qb] += w
            out += [rank] * w
            k += 1
        if len(out) == n:
            return out, cap
        if cap >= n:
            raise ValueError(f"only {len(out)} of {n} entries can be filled from {len(qbs)} lineups")
        cap += 1


def menu(lineups, picks=None):
    qb = [next(p["name"] for p in L["players"] if p["pos"] == "QB") for L in lineups]
    res = []
    for num, s in STRATEGIES.items():
        if picks and num not in picks:
            continue
        item = {"number": num, "key": s["key"], "name": s["name"]}
        for room, n in ROOMS.items():
            ranks, cap = fill(qb, n, *s[room])
            players = Counter(p["name"] for r in ranks for p in lineups[r - 1]["players"] if p["pos"] not in ("QB", "DST"))
            item[room] = {"ranks": ranks, "different": len(set(ranks)), "qbs": dict(Counter(qb[r - 1] for r in ranks).most_common()),
                          "top_players": dict(players.most_common(6)), "cap_used": cap, "cap_raised": cap != s[room][1]}
        res.append(item)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", required=True, help="build_lineups.py --json output")
    ap.add_argument("--csv", required=True, help="build_lineups.py --out upload file of the same build")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--pick", type=int, choices=list(STRATEGIES), help="only this strategy")
    a = ap.parse_args()
    with open(a.json) as f:
        lineups = json.load(f)["lineups"]
    with open(a.csv, newline="") as f:
        head, *rows = list(csv.reader(f))
    same = len(rows) == len(lineups) and all(
        sum(str(i) in c for c in r for i in L["ids"]) == len(L["ids"]) for r, L in zip(rows, lineups))
    if not same:
        raise SystemExit("the csv and json are not the same build")
    res = menu(lineups, [a.pick] if a.pick else None)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "menu.json"), "w") as f:
        json.dump(res, f, indent=1)
    for s in res:
        for room in ROOMS:
            m = s[room]
            with open(os.path.join(a.out_dir, f"DK_{room}_{s['number']}_{s['key']}.csv"), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(head)
                w.writerows(rows[r - 1] for r in m["ranks"])
            print(f"{s['number']} {s['name']} [{room}]: {m['different']} different | QBs " +
                  ", ".join(f"{k} {v}" for k, v in m["qbs"].items()) + " | " + ", ".join(f"{k} {v}" for k, v in m["top_players"].items()) +
                  (f" | WARNING: QB cap raised to {m['cap_used']}" if m["cap_raised"] else "") + f" | ranks {m['ranks']}")


if __name__ == "__main__":
    main()

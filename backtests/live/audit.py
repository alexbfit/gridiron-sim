"""Q457 live audit (run before clock.py add): did the entered lineups follow the plan?

  python backtests/live/audit.py --ranked ranked.csv --standings contest-standings-A.zip [--standings B.zip ...]
         [--flags "<the build's flag string>"] [--me ablakes524] [--plan t3x4+8]

--ranked: the build's ranking at lock, one lineup per row in rank order, in DK upload layout (QB,RB,RB,WR,WR,WR,TE,FLEX,DST;
cells "Name (ID)" or plain names; a header row is skipped). Checks, each printed PASS/FAIL (exit 1 on any FAIL):
 1. flags: the build's flag string carries the canonical Sunday flags (default --min-uniq 3 --max-te 1, Q426).
 2. per room: Alex's entries (multiset) = the plan's 20 from the ranking (t3x4+8 = #1-#3 x4 + #4-#11). Off-plan entries are listed
    with their nearest ranked lineup (players shared), so late swaps show up as 8/9 or 7/9 matches.
 3. across rooms: every room holds the same multiset of lineups."""
import argparse, collections, csv, io, os, re, sys, zipfile
POS = {"QB", "RB", "WR", "TE", "FLEX", "DST", "CPT", "UTIL", "G", "F", "C", "PG", "SG", "SF", "PF"}
CANON = "--min-uniq 3 --max-te 1"


def norm(s):
    s = re.sub(r"\(\d+\)", "", s or "").strip().lower()
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def parse_lineup_str(s):
    toks, cur, out = s.split(), None, []
    for t in toks:
        if t in POS:
            if cur: out.append(" ".join(cur))
            cur = []
        elif cur is not None:
            cur.append(t)
    if cur: out.append(" ".join(cur))
    return frozenset(norm(x) for x in out if x)


def read_ranked(path):
    rows = list(csv.reader(open(path, encoding="utf-8-sig")))
    out = []
    for r in rows:
        cells = [c for c in r if c.strip()]
        if not cells or all(c.strip().upper() in POS for c in cells): continue
        out.append(frozenset(norm(c) for c in cells[:9]))
    return out


def read_entries(path, me):
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path); text = z.read([n for n in z.namelist() if n.endswith(".csv")][0]).decode("utf-8-sig")
    else:
        import gzip
        text = (gzip.open if path.endswith(".gz") else open)(path, "rt", encoding="utf-8-sig").read()
    out = []
    for r in csv.reader(io.StringIO(text)):
        if len(r) >= 6 and r[0].strip().isdigit() and r[2].split(" (")[0].strip().lower() == me.lower():
            out.append(parse_lineup_str(r[5]))
    return out


def plan(ranked, kind):
    if kind == "t3x4+8": return ranked[:3] * 4 + ranked[3:11]
    if kind == "distinct": return ranked[:20]
    raise SystemExit(f"unknown plan {kind}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ranked", required=True); ap.add_argument("--standings", action="append", required=True)
    ap.add_argument("--flags", default=None); ap.add_argument("--canon", default=CANON)
    ap.add_argument("--me", default=os.environ.get("DK_USERNAME", "ablakes524")); ap.add_argument("--plan", default="t3x4+8")
    a = ap.parse_args(); fails = 0
    if a.flags is not None:
        miss = [f for f in re.findall(r"--[a-z-]+ \S+", a.canon) if f not in " ".join(a.flags.split())]
        print(("FAIL" if miss else "PASS") + f" flags: canonical {a.canon!r}" + (f" missing {miss}" if miss else "")); fails += bool(miss)
    else:
        print("SKIP flags: no --flags given")
    ranked = read_ranked(a.ranked); want = collections.Counter(plan(ranked, a.plan)); rooms = {}
    for s in a.standings:
        got = collections.Counter(read_entries(s, a.me)); rooms[s] = got
        if not got:
            print(f"FAIL {os.path.basename(s)}: no entries for {a.me}"); fails += 1; continue
        extra, short = got - want, want - got
        ok = not extra and not short
        print(("PASS" if ok else "FAIL") + f" {os.path.basename(s)}: {sum(got.values())} entries vs plan {sum(want.values())} ({a.plan})")
        for lu, k in extra.items():
            best = max(range(len(ranked)), key=lambda i: len(lu & ranked[i])) if ranked else None
            print(f"   off-plan x{k}: nearest ranked #{best + 1} shares {len(lu & ranked[best])}/9" if best is not None else "   off-plan")
        for lu, k in short.items():
            print(f"   plan lineup #{ranked.index(lu) + 1} missing x{k}")
        fails += not ok
    vals = list(rooms.values())
    if len(vals) > 1:
        same = all(v == vals[0] for v in vals[1:])
        print(("PASS" if same else "FAIL") + f" same lineups in all {len(vals)} rooms"); fails += not same
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

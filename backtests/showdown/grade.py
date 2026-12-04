import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
paths.enter('showdown/2026-12-03')
import csv, re, json, collections, sys, itertools
import numpy as np
F = sys.argv[1] if len(sys.argv) > 1 else paths.field('showdown/2026-12-03_KC-LAR_standings_198416490.csv.gz')
rows = list(csv.reader(paths.opentext(F)))
hdr, rows = rows[0], rows[1:]
ents = [(int(r[0]), r[2], float(r[4]), r[5]) for r in rows if r[0] and r[5]]
own = {}
for r in rows:
    if len(r) > 10 and r[7]: own[(r[7], r[8])] = (float(r[9].rstrip('%')), float(r[10]))
N = len(ents); scores = np.sort(np.array([e[2] for e in ents]))
print("entries", N, "| with empty lineup rows skipped:", len(rows) - N)
def parse(s):
    parts = re.split(r'\s*(CPT|FLEX)\s+', ' ' + s)[1:]
    cpt = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] == 'CPT']; fl = [parts[i + 1].strip() for i in range(0, len(parts), 2) if parts[i] == 'FLEX']
    return (cpt[0] if cpt else None, tuple(sorted(fl)))
pts = {}
for (n, slot), (o, f) in own.items(): pts[n] = f if slot == 'FLEX' else f / 1.5
print("\nplayer results (FLEX points | flex own | cpt own):")
names = sorted(pts, key=lambda n: -pts[n])
for n in names: print(f"  {n:24} {pts[n]:6.2f}  flex {own.get((n,'FLEX'),(0,0))[0]:5.2f}%  cpt {own.get((n,'CPT'),(0,0))[0]:5.2f}%")
json.dump(dict(pts=pts, own={f"{a}|{b}": v for (a, b), v in own.items()}), open('actual.json', 'w'))
cnt = collections.Counter(parse(e[3]) for e in ents)
def score(c, fl): return 1.5 * pts.get(c, 0) + sum(pts.get(x, 0) for x in fl)
def place(p): return int(N - np.searchsorted(scores, p, side='right') + 1)
print("\nfield: 1st", scores[-1], "| 3rd", scores[-3], "| top 0.1%", np.percentile(scores, 99.9).round(1), "| top 1%", np.percentile(scores, 99).round(1), "| top 10%", np.percentile(scores, 90).round(1), "| median", np.median(scores).round(1))
print("distinct lineups", len(cnt), "| most duplicated:")
for (c, fl), k in cnt.most_common(5): print(f"   x{k}  CPT {c} | {', '.join(fl)}  -> {score(c, fl):.1f}")
print("top of the standings:")
seen = []
for e in ents[:40]:
    k = parse(e[3])
    if k not in seen: seen.append(k); print(f"   rank {e[0]:>3} {e[2]:.1f}  x{cnt[k]}  CPT {k[0]} | {', '.join(k[1])}")
print("\nAlex's entries:")
for e in ents:
    if 'ablakes524' in e[1].lower(): k = parse(e[3]); print(f"   rank {e[0]} of {N}  {e[2]:.2f}  x{cnt[k]} copies  CPT {k[0]} | {', '.join(k[1])}  ({e[1]})")
OURS = {"Lineup 1 (given 5 PM, Tucker fix)": ('Blake Corum', ['Patrick Mahomes', 'Travis Kelce', 'Konata Mumpfield', 'Josh Downs', 'Justin Tucker']),
        "Lineup 2 (Kelce captain)": ('Travis Kelce', ['Patrick Mahomes', 'Kyren Williams', 'Rashee Rice', 'Konata Mumpfield', 'Justin Tucker']),
        "Stafford lineup I suggested (CJ Daniels)": ('Blake Corum', ['Patrick Mahomes', 'Matthew Stafford', 'Rashee Rice', 'Josh Downs', 'CJ Daniels']),
        "Alex's Stafford lineup (Cyrus Allen)": ('Blake Corum', ['Patrick Mahomes', 'Matthew Stafford', 'Rashee Rice', 'Josh Downs', 'Cyrus Allen']),
        "Tournament champion (Mumpfield cpt)": ('Konata Mumpfield', ['Patrick Mahomes', 'Blake Corum', 'Matthew Stafford', 'Josh Downs', 'Brandon McManus']),
        "Kelce-cpt alternate (first offered)": ('Travis Kelce', ['Patrick Mahomes', 'Blake Corum', 'Rashee Rice', 'Josh Downs', 'Justin Tucker']),
        "Original with Butker": ('Blake Corum', ['Patrick Mahomes', 'Travis Kelce', 'Konata Mumpfield', 'Josh Downs', 'Harrison Butker'])}
print("\nour lineups:")
for k, (c, fl) in OURS.items():
    miss = [x for x in [c] + fl if x not in pts]; s = score(c, fl)
    print(f"   {k:42} {s:6.2f}  would place {place(s):>6} of {N} (top {place(s)/N:.1%})  real copies in field: {cnt[(c, tuple(sorted(fl)))]}" + (f"  [no points row: {miss}]" if miss else ""))

"""Q313: validate the classic replay against real results. For each 2026 week with Play-Action standings and the played 20
(weekly/played_top20.txt), find the real entries whose 9 players match a played lineup, then compare the lab's points
(pool actuals, and DK's own points via apply_real_points) and the lab's rank against the real field with DK's real Points/Rank."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness"))
import numpy as np, pandas as pd, collections
import hx
from lib import load_week, apply_real_points
played = {int(l.split("|")[0]): [x.split() for x in l.strip().split("|")[1].split(";")] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "played_top20.txt")) if "|" in l}
for W in sorted(set(played) & set(hx.STANDINGS)):
    try: base, pools, P, M, S, draws = load_week(W)
    except Exception as e: print(W, "no pool", e); continue
    names = lambda ids: frozenset(P[i]["name"].strip() for i in ids if i in P)
    want = {names(ids): k for k, ids in enumerate(played[W])}
    d = pd.read_csv(hx.STANDINGS[W], dtype=str, low_memory=False, usecols=["Rank", "EntryName", "Points", "Lineup"]); d = d[d.Lineup.notna() & d.Points.notna()]
    fpts = np.sort(d.Points.astype(float).values)[::-1]
    hits = []
    for rk, en, pt, ln in zip(d.Rank, d.EntryName, d.Points, d.Lineup):
        s = frozenset(hx.lineup_names(ln))
        if s in want: hits.append((want[s], en.split(" (")[0], int(rk), float(pt)))
    users = collections.Counter(h[1] for h in hits)
    act0 = {i: P[i]["act"] for i in P}
    apply_real_points(W, P)
    rows = []
    for k, u, rk, pt in hits:
        ids = played[W][k]; lab0 = sum((act0.get(i) or 0) for i in ids); lab1 = sum((P[i]["act"] or 0) for i in ids)
        labrk = int((fpts > lab1 + 0.005).sum()) + 1; rows.append((pt, lab0, lab1, rk, labrk))
    r = np.array(rows) if rows else np.zeros((0, 5))
    if len(r):
        print(f"wk {W:2}: played {len(played[W])}, matched entries {len(r)} by {dict(users.most_common(3))} | pts diff (pool act) mean {np.mean(r[:,1]-r[:,0]):+.2f} max |{np.max(np.abs(r[:,1]-r[:,0])):.2f}| "
              f"| pts diff (DK pts) max |{np.max(np.abs(r[:,2]-r[:,0])):.2f}| | rank diff median {np.median(r[:,4]-r[:,3]):+.0f} max |{np.max(np.abs(r[:,4]-r[:,3])):.0f}| | best real rank {int(r[:,3].min())}", flush=True)
    else:
        print(f"wk {W:2}: played {len(played[W])}, no matching entries (played set may not be the entered set)", flush=True)

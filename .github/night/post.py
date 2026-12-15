"""Postgame double-DST check for PIT@JAX (one-off)."""
import csv, itertools, json, sys
import numpy as np
sys.path.insert(0, "jobs")
import build_lineups as bl, showdown_grade as g
from common import get_client, norm_name

KEY, SAL, BIG, FINAL = sys.argv[1:5]
slate, board, _, _, M = bl.load_board(get_client(), KEY, full=True)
byname = {r["player_name"]: r for r in board}
def col(n):
    r = byname.get(n); return None if r is None else M.get(r["site_player_id"])
j, p = col("Jaguars"), col("Steelers")
if j is None:  # DST names may differ on the board
    dst = [r for r in board if r["position"] == "DST"]; print("DST rows:", [(r["player_name"], r["team"]) for r in dst])
    j = M.get(next(r for r in dst if r["team"] == "JAX")["site_player_id"]); p = M.get(next(r for r in dst if r["team"] == "PIT")["site_player_id"])
print(f"sim DST means JAX {j.mean():.2f} PIT {p.mean():.2f}; corr(JAX DST, PIT DST) = {np.corrcoef(j, p)[0,1]:+.3f}")
both = (j + p); print(f"sim P(both DSTs >= 10) = {np.mean((j>=10)&(p>=10)):.3f}; P(sum >= 20) = {np.mean(both>=20):.3f}")

b = g.get_json(g.ESPN_BOARD.format(d="20261214"))
ev = next(e for e in b["events"] if "Jaguars" in e["name"])
print("ESPN", ev["name"], ev["competitions"][0]["status"]["type"]["description"],
      [(c["team"]["abbreviation"], c["score"]) for c in ev["competitions"][0]["competitors"]])
pts = g.dk_points_from_summary(g.get_json(g.ESPN_SUMMARY.format(eid=ev["id"])))
print("DK pts:", ", ".join(f"{k} {v:.1f}" for k, v in sorted(pts.items(), key=lambda kv: -kv[1])[:20]))
def pt(n):
    return pts.get(norm_name(n), pts.get(n.strip().lower(), 0.0))

rows = [r for r in csv.DictReader(open(SAL, encoding="utf-8-sig")) if r["Roster Position"] == "FLEX"]
sal = {r["Name"]: int(r["Salary"]) for r in rows}
pos = {r["Name"]: r["Position"] for r in rows}
def nm(cell): return cell.rsplit(" (", 1)[0].strip()
def score(lu): return 1.5 * pt(lu[0]) + sum(pt(x) for x in lu[1:])

big = [[nm(c) for c in r] for r in list(csv.reader(open(BIG)))[1:]]
dd = [i for i, lu in enumerate(big) if sum(pos.get(x) == "DST" for x in lu) == 2]
print(f"pool ranked: {len(big)} lineups; double-DST lineups in it: {len(dd)}; first at rank {dd[0]+1 if dd else None}")
for i in dd[:5]: print(f"  rank {i+1}: {big[i]} actual {score(big[i]):.1f}")
sc = sorted(((score(lu), i) for i, lu in enumerate(big)), reverse=True)
print("best actual in ranked pool:", [(round(s,1), i+1, big[i]) for s, i in sc[:5]])
if dd: print("best double-DST actual in pool:", max((score(big[i]), i+1, big[i]) for i in dd))
fin = [[nm(c) for c in r[4:10]] for r in list(csv.reader(open(FINAL)))[1:21]]
fs = sorted(score(lu) for lu in fin)
print(f"our final 20 actual: best {fs[-1]:.1f}, median {fs[10]:.1f}")

# true optimal (salary 50K, CPT 1.5x salary)
names = [n for n in sal if pt(n) > 0]
best = (0, None); bestdd = (0, None)
for c in names:
    rest = [n for n in names if n != c]
    for f in itertools.combinations(rest, 5):
        s_ = 1.5 * sal[c] + sum(sal[x] for x in f)
        if s_ > 50000: continue
        v = 1.5 * pt(c) + sum(pt(x) for x in f)
        if v > best[0]: best = (v, [c, *f])
        if sum(pos[x] == "DST" for x in (c, *f)) == 2 and v > bestdd[0]: bestdd = (v, [c, *f])
print(f"optimal lineup {best[0]:.1f}: {best[1]}")
print(f"optimal double-DST lineup {bestdd[0]:.1f}: {bestdd[1]}")

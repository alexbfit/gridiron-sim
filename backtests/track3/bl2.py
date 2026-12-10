"""BL1: where do the real top-0.1% Milly lineups' booms sit relative to their QB stack? 2026 wk 3-13 (+2024-25 SS labs).
Boom = $4-7K WR/RB/TE with actual >= max(2x SS proj, 15) (SS proj as the neutral mean). Location: QB's team, QB's opponent, other game.
Compare with the rest of the field's lineups."""
import os, sys, glob, gzip, csv, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"]]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows = []
for d, r in sorted(big.items()):
    try: z = ssload.field(r)
    except Exception: continue
    pl = z["pl"]; P = z["P"]; pts = z["pts"]; N = len(pts)
    if N < 5000: continue
    t01 = np.sort(pts)[::-1][int(N * .001) - 1]
    pos = np.array([p["pos"] for p in pl]); team = np.array([p["team"] for p in pl]); opp = np.array([p.get("opp", "") for p in pl])
    sal = np.array([float(p.get("sal") or 0) for p in pl]); pr = np.array([float(p["proj"]) if p["proj"] == p["proj"] else 0 for p in pl]); a = np.array([float(p["actual"]) if p["actual"] == p["actual"] else 0 for p in pl])
    boom = np.isin(pos, ["WR", "RB", "TE"]) & (sal >= 4000) & (sal <= 7000) & (pr >= 3) & (a >= np.maximum(2 * pr, 15))
    s = np.random.default_rng(0).choice(N, min(N, 40000), replace=False); s = np.union1d(s, np.where(pts >= t01)[0])
    for k in s:
        row = P[k]; q = [u for u in row if pos[u] == "QB"]
        if not q: continue
        qt, qo = team[q[0]], opp[q[0]]; b = [u for u in row if boom[u]]
        oth = [u for u in row if pos[u] in ("WR", "RB", "TE") and team[u] not in (qt, qo)]
        from collections import Counter
        gc = Counter(frozenset((team[u], opp[u])) for u in oth); pair = max(gc.values()) >= 2 if gc else False
        bp = Counter(frozenset((team[u], opp[u])) for u in oth if boom[u]); bpair = max(bp.values()) >= 2 if bp else False
        rows.append(dict(date=d, top=pts[k] >= t01, pair=pair, bpair=bpair, nb_oth=sum(boom[u] for u in oth)))
D = pd.DataFrame(rows); D["yr"] = D.date.str[:4]
print(D.groupby(["yr", "top"])[["pair", "bpair", "nb_oth"]].mean().round(3).to_string())
D.to_pickle("/home/user/stk/bl2.pkl")

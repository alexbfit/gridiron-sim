"""Q391: Sun-Mon classic late swap at the MNF lock.
Entry set = k3 t3x4+8 from the seed-7 400-cand pool. At MNF lock, Sunday players are locked
(actual points known); MNF slots can be swapped to any MNF player keeping a legal DK roster and salary <= 50K.
Arms: none / mean / k3 (of remaining MNF part) / pT (P(total >= T), T = fit-season mean top-1% cut)."""
import pickle, glob, sys, numpy as np, pandas as pd, itertools
import os
LAB = os.environ.get("LABD", "/home/user/labx"); SEED = os.environ.get("SEED", "7")
g = pd.read_csv("/tmp/games.csv"); g = g[(g.season >= 2024) & (g.weekday == "Monday")]
fix = lambda t: {"LA": "LAR"}.get(t, t)
mon = {}
for r in g.itertuples():
    mon.setdefault(r.gameday, set()).update([fix(r.away_team), fix(r.home_team)])

def legal(pos):
    c = {p: pos.count(p) for p in ("QB", "RB", "WR", "TE", "DST")}
    return c["QB"] == 1 and c["DST"] == 1 and 2 <= c["RB"] <= 3 and 3 <= c["WR"] <= 4 and 1 <= c["TE"] <= 2 and c["RB"] + c["WR"] + c["TE"] == 7

def k3(t): return t.mean() + 3 * t.std()

rows = []
for f in sorted(glob.glob(f"{LAB}/lab_*.pkl")):
    L = pickle.load(open(f, "rb")); cid = L["cid"]
    pf = f"{LAB}/genlab_{cid}_{SEED}_400_avg.pkl"
    try: C = pickle.load(open(pf, "rb"))["cands"]
    except FileNotFoundError: continue
    P = L["P"]; d = pd.Timestamp(L["date"]) + pd.Timedelta(days=1)
    mt = mon.get(d.strftime("%Y-%m-%d"))
    if not mt: print("no MNF", L["date"]); continue
    ismon = {i: P[i]["team"] in mt for i in P}
    if not any(ismon.values()): print("MNF teams not in pool", L["date"], mt); continue
    D = {i: np.asarray(L["X"][i]["avg"], float) for i in P}
    act = {i: P[i]["act_fix"] for i in P}
    pts = np.sort(L["pts"])[::-1]; n = len(pts)
    yr = int(L["date"][:4])
    tot = lambda ids: sum(D[i] for i in ids)
    sc = sorted({tuple(sorted(c)) for c in C}, key=lambda c: -k3(tot(c)))
    entries = [sc[0]] * 4 + [sc[1]] * 4 + [sc[2]] * 4 + sc[3:11]
    monP = [i for i in P if ismon[i]]
    rows.append(dict(cid=cid, yr=yr, date=L["date"], n=n, top1=L["top1"], top01=L["top01"], first=L["first"], E=entries, P=P, D=D, act=act, monP=monP, ismon=ismon, pts=pts))
    print(L["date"], "MNF", sorted(mt), "nmon", len(monP), file=sys.stderr)

pickle.dump(rows, open(f"/home/user/q391_rows_{SEED}.pkl", "wb"))

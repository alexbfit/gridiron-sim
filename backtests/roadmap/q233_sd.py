"""Q233 (researcher): next-man-up re-test. Promoted = RB2/TE2 (or WR2-3) by prior-3-week usage on a team whose RB1/TE1/WR1 is tagged Out/Doubtful.
Built from q232 (tags). Old doc: Questionable / limited-practice players, field vs outcome. nflverse injury reports 2024-25 (/home/user/ext/injuries_<yr>.csv).
(1) 192 Showdown games 2024 (props_synthk2): act - our proj by tag. (2) 53 real 2024 Showdown contests: SS proj residual and real field own
(from the real lineups) vs a log-own ~ log-proj fit. (3) T3-75 classic lab, 32 Sundays 2024-25: SS proj residual and real Milly own residual."""
import os, sys, csv, re, glob, pickle, datetime, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np, sdload
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", s.lower()))
TF = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "LV": "LV", "OAK": "LV"}
INJ = {}
for y in (2024, 2025):
    for r in csv.DictReader(open(f"/home/user/ext/injuries_{y}.csv")):
        if r["game_type"] != "REG": continue
        st = r["report_status"]; pr = r["practice_status"].strip()
        tag = {"Questionable": "Q", "Doubtful": "D", "Out": "O"}.get(st, "LP" if pr.startswith("Limited") else ("DNP" if pr.startswith("Did Not") else ""))
        if tag: INJ[(y, int(r["week"]), TF.get(r["team"], r["team"]), nm(r["full_name"]))] = tag
def tag(y, w, team, name): return INJ.get((y, w, TF.get(team, team), nm(name)), "clean")
def wk(d):
    d = datetime.date.fromisoformat(str(d)[:10]); y = d.year if d.month > 3 else d.year - 1
    st = {2024: datetime.date(2024, 9, 5), 2025: datetime.date(2025, 9, 4)}[y]; return y, (d - st).days // 7 + 1
def show(title, rows, keys):
    print(f"\n== {title}"); g = collections.defaultdict(list)
    for r in rows: g[r["tag"]].append(r)
    for t in ("clean", "Q", "LP", "DNP", "D"):
        v = g.get(t)
        if not v: continue
        s = f"{t:5} n {len(v):5}"
        for k in keys:
            x = np.array([r[k] for r in v if r.get(k) is not None and np.isfinite(r[k])])
            if len(x): s += f" | {k} {x.mean():+.2f} (se {x.std(ddof=1)/np.sqrt(max(len(x),2)):.2f})"
        s += f" | zero-pt {np.mean([r['act'] <= 0 for r in v]):.2f}"
        print(s)

import pandas as pd
U = {}
for y in (2024, 2025):
    d = pd.read_csv(f"/home/user/ext/spw{y}.csv.gz", low_memory=False); d = d[d.season_type == "REG"]
    d["use"] = d.targets.fillna(0) + np.where(d.position == "RB", d.carries.fillna(0), 0)
    for (tm, pos), g in d[d.position.isin(["RB", "WR", "TE"])].groupby(["team", "position"]):
        for w in range(1, 19):
            prior = g[(g.week < w) & (g.week >= w - 3)]
            if prior.week.nunique() < 2: continue
            r = prior.groupby("player_display_name").use.sum().sort_values(ascending=False)
            U[(y, w, TF.get(tm, tm), pos)] = list(r.index)
def promoted(y, w, team, pos, name):
    o = U.get((y, w, TF.get(team, team), pos))
    if not o or nm(name) not in [nm(x) for x in o]: return "other"
    rk = [nm(x) for x in o].index(nm(name)); st = o[0]
    if rk == 0: return "starter"
    out = INJ.get((y, w, TF.get(team, team), nm(st))) in ("O", "D")
    if out and (rk == 1 or (pos == "WR" and rk == 2)): return "promoted"
    return "depth"
def show2(title, rows, keys):
    print(f"\n== {title}"); g = collections.defaultdict(list)
    for r in rows: g[(r["pos"], r["tag"])].append(r)
    for pos in ("RB", "WR", "TE"):
        for t in ("starter", "depth", "promoted"):
            v = g.get((pos, t))
            if not v: continue
            s = f"{pos} {t:9} n {len(v):5}"
            for k in keys:
                x = np.array([r[k] for r in v if r.get(k) is not None and np.isfinite(r[k])])
                if len(x) > 1: s += f" | {k} {x.mean():+.2f} (se {x.std(ddof=1)/np.sqrt(len(x)):.2f})"
            print(s)
rows = []
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb"))
for k, v in G.items():
    w = int(k.split("_")[1])
    for p in v["pl"]:
        if p["pos"] not in ("RB", "WR", "TE") or p["proj"] < 2: continue
        rows.append(dict(pos=p["pos"], tag=promoted(2024, w, p["team"], p["pos"], p["name"]), res_ours=p["act"] - p["proj"]))
show2("Showdown 2024 synthk2 (192 games): act - our props proj", rows, ("res_ours",))
rows = []
for z in sdload.load():
    if not z.get("g"): continue
    y, w = wk(z["date"]); ss = z["ss"]; lu = np.asarray(z["lu"]); cnt = collections.Counter(lu.ravel().tolist())
    by = collections.defaultdict(lambda: dict(own=0.0, proj=None, act=None, pos=None))
    for i, r in enumerate(ss):
        b = by[(r["name"], r["team"])]; b["own"] += cnt.get(i, 0) / len(lu)
        if r["pos"]: b["pos"] = r["pos"]
        if r["proj"] and r["roster_pos"] != "CPT": b["proj"] = float(r["proj"]) if b["proj"] is None else min(b["proj"], float(r["proj"]))
        if i in z["act_ss"] and b["act"] is None: b["act"] = float(z["act_ss"][i])
    pts = [(k_, b) for k_, b in by.items() if b["proj"] and b["proj"] >= 2 and b["act"] is not None]
    if len(pts) < 6: continue
    A = np.polyfit(np.log([b["proj"] for _, b in pts]), np.log([b["own"] + .005 for _, b in pts]), 1)
    for (n_, t_), b in pts:
        if b["pos"] not in ("RB", "WR", "TE"): continue
        rows.append(dict(pos=b["pos"], tag=promoted(y, w, t_, b["pos"], n_), res_ss=b["act"] - b["proj"], own_res=float(np.log(b["own"] + .005) - np.polyval(A, np.log(b["proj"])))))
show2("53 real 2024 Showdown contests: act - SS proj, field own residual", rows, ("res_ss", "own_res"))
for yr in (2024, 2025):
    rows = []
    for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
        lab = pickle.load(open(f, "rb")); y, w = wk(lab["date"])
        if y != yr: continue
        P = lab["P"]
        for pos in ("RB", "WR", "TE"):
            ii = [i for i in P if P[i]["pos"] == pos and P[i]["proj"] and P[i]["proj"] >= 3 and P[i]["own"] == P[i]["own"]]
            if len(ii) < 8: continue
            A = np.polyfit(np.log([P[i]["proj"] for i in ii]), np.log([P[i]["own"] + .1 for i in ii]), 1)
            for i in ii:
                a = P[i].get("act_fix"); a = P[i]["act"] if a is None else a
                rows.append(dict(pos=pos, tag=promoted(y, w, P[i]["team"], pos, P[i]["name"]), res_ss=(a or 0) - P[i]["proj"], own_res=float(np.log(P[i]["own"] + .1) - np.polyval(A, np.log(P[i]["proj"])))))
    show2(f"Classic Milly lab {yr}: act - SS proj, real own residual", rows, ("res_ss", "own_res"))

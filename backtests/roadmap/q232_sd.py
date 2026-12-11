"""Q232 (researcher): Questionable / limited-practice players, field vs outcome. nflverse injury reports 2024-25 (/home/user/ext/injuries_<yr>.csv).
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
# (1) synthk2 2024 Showdown
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb")); rows = []
for k, v in G.items():
    w = int(k.split("_")[1])
    for p in v["pl"]:
        if p["pos"] in ("K", "DST") or p["proj"] < 3: continue
        rows.append(dict(tag=tag(2024, w, p["team"], p["name"]), act=p["act"], res_ours=p["act"] - p["proj"], rel_ours=(p["act"] - p["proj"]) / p["proj"]))
show("Showdown 2024 synthk2 (192 games), proj >= 3, no K/DST: act - our props proj", rows, ("res_ours", "rel_ours"))
# (2) 53 real Showdown contests
rows = []
for z in sdload.load():
    if not z.get("g"): continue
    y, w = wk(z["date"]); ss = z["ss"]; lu = np.asarray(z["lu"]); cnt = collections.Counter(lu[:, 1:].ravel().tolist()); ccnt = collections.Counter(lu[:, 0].tolist())
    # aggregate CPT+FLEX rows by player
    by = collections.defaultdict(lambda: dict(own=0.0, proj=None, act=None))
    for i, r in enumerate(ss):
        key = (r["name"], r["team"]); b = by[key]; b["own"] += (cnt.get(i, 0) + ccnt.get(i, 0)) / len(lu)
        if r["proj"] and r["roster_pos"] != "CPT": b["proj"] = float(r["proj"]) if b["proj"] is None else min(b["proj"], float(r["proj"]))
        if i in z["act_ss"] and b["act"] is None: b["act"] = float(z["act_ss"][i])
    pts = [(k_, b) for k_, b in by.items() if b["proj"] and b["proj"] >= 3 and b["act"] is not None]
    if len(pts) < 6: continue
    lp = np.log([b["proj"] for _, b in pts]); lo = np.log([b["own"] + .005 for _, b in pts]); A = np.polyfit(lp, lo, 1)
    for (n_, t_), b in pts:
        rows.append(dict(tag=tag(y, w, t_, n_), act=b["act"], res_ss=b["act"] - b["proj"], own_res=float(np.log(b["own"] + .005) - np.polyval(A, np.log(b["proj"])))))
show("53 real 2024 Showdown contests, SS proj >= 3: act - SS proj, log field own residual vs proj fit (real lineups)", rows, ("res_ss", "own_res"))
# (3) classic lab 2024-25
for yr in (2024, 2025):
    rows = []
    for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
        lab = pickle.load(open(f, "rb")); y, w = wk(lab["date"])
        if y != yr: continue
        P = lab["P"]; pts = [i for i in P if P[i]["pos"] != "DST" and P[i]["proj"] and P[i]["proj"] >= 5 and P[i]["own"] == P[i]["own"]]
        for pos in ("QB", "RB", "WR", "TE"):
            ii = [i for i in pts if P[i]["pos"] == pos]
            if len(ii) < 8: continue
            A = np.polyfit(np.log([P[i]["proj"] for i in ii]), np.log([P[i]["own"] + .1 for i in ii]), 1)
            for i in ii:
                a = P[i].get("act_fix"); a = P[i]["act"] if a is None else a
                rows.append(dict(tag=tag(y, w, P[i]["team"], P[i]["name"]), act=a or 0, res_ss=(a or 0) - P[i]["proj"], own_res=float(np.log(P[i]["own"] + .1) - np.polyval(A, np.log(P[i]["proj"])))))
    show(f"Classic Milly lab {yr} (SS proj >= 5): act - SS proj, log real own residual vs per-position proj fit", rows, ("res_ss", "own_res"))

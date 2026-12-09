"""Injury tags (nflverse injuries) and next-man-up promotion (prior-3-week usage), shared by Q236."""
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

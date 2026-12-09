"""Q411 part 1: are Questionable-tagged skill players over/under-projected on 2024-26 real slates?
Labs: t375 (32 Milly main Sundays, props/ss/avg means) + labx Sun-Mon (37, ss means). Tags: nflverse injuries report_status (final pre-game report)."""
import pickle, glob, re, numpy as np, pandas as pd, collections
g = pd.read_csv("/tmp/games.csv"); g = g[(g.season >= 2024) & (g.game_type == "REG")]
wk = {(r.gameday): (r.season, r.week) for r in g.itertuples() if r.weekday == "Sunday"}
inj = pd.concat([pd.read_csv(f"/tmp/inj/inj_{y}.csv") for y in (2024, 2025, 2026)])
inj = inj[inj.game_type == "REG"]
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", str(s).lower()))
fixt = lambda t: {"LA": "LAR"}.get(t, t)
tag = {(r.season, r.week, fixt(r.team), norm(r.full_name)): r.report_status for r in inj.itertuples() if isinstance(r.report_status, str)}
labs = [(f, "t375") for f in glob.glob("/mnt/project-files/research/t375/labs/lab_*.pkl")] + [(f, "sunmon") for f in glob.glob("/home/user/labx/lab_*.pkl")]
rows = []
for f, src in labs:
    L = pickle.load(open(f, "rb")); sw = wk.get(L["date"])
    if not sw: print("no week", L["date"]); continue
    for i, p in L["P"].items():
        if p["pos"] in ("DST",): continue
        st = tag.get((sw[0], sw[1], p["team"], norm(p["name"])), "")
        X = L["X"][i]
        rows.append(dict(src=src, yr=sw[0], wk=sw[1], name=p["name"], pos=p["pos"], st=st, act=p.get("act_fix", p["act"]), ss=float(np.mean(X["ss"])), pr=float(np.mean(X["props"])), hp=p["has_props"], sal=p["salary"], own=p["own"]))
d = pd.DataFrame(rows); d.to_pickle("/home/user/q411_players.pkl")
print(d.st.value_counts())
d = d[d.ss >= 3]
for yr in (2024, 2025, 2026):
    for st in ("", "Questionable", "Doubtful", "Out"):
        x = d[(d.yr == yr) & (d.st == st)]
        if len(x) < 5: continue
        h = x[x.hp]
        print(yr, "%-12s n %4d  act/ss %.3f  zero %.2f | props n %4d act/props %.3f  act/ss %.3f" % (st or "none", len(x), x.act.sum() / x.ss.sum(), (x.act == 0).mean(), len(h), h.act.sum() / max(h.pr.sum(), 1), h.act.sum() / max(h.ss.sum(), 1)))

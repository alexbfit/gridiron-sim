"""Q475: real field ownership of MNF (and SNF) players on the Sun-Mon $3 20-max boards vs what projection + salary + position imply (fit on Sunday-day players of the same slate:
log own ~ pos dummies + log props mean + log salary + value), 2024-25 separately. Ratio = mean(real own) / mean(model own) per group; players with props mean >= 5."""
import os, glob, gzip, csv, json, pickle, datetime as dt, numpy as np, pandas as pd
from q279 import d
D = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str}); PD = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"
g = pd.read_csv("/home/user/ext_dl/games.csv"); g = g[g.season.isin([2024, 2025]) & (g.game_type == "REG")].copy()
for c in ("home_team", "away_team"): g[c] = g[c].replace("LA", "LAR")
rows = []
for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    lab = pickle.load(open(f, "rb"))
    if not (lab.get("q400") and "Sun-Mon" in lab["kind"]): continue
    sun = str(lab["date"])[:10]; mon = (dt.date.fromisoformat(sun) + dt.timedelta(days=1)).isoformat()
    tag = {}
    for _, r in g[g.gameday.isin([sun, mon])].iterrows():
        k = "MNF" if r.gameday == mon else ("SNF" if str(r.gametime) >= "20:00" else "day"); tag[r.home_team] = tag[r.away_team] = k
    cid = str(lab["cid"]); sd = os.path.basename(D[D.contest_id == cid].slate_dir.iloc[0]); pf = f"{PD}/{sd}.csv.gz"
    pl = {r["pid"]: (r["name"], r["team"]) for r in csv.DictReader(gzip.open(pf, "rt"))}
    ex = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{cid}.json.gz"))["player_exposures"]
    own = {pl[k.split("|")[0]]: v for k, v in ex.items() if k.endswith("|All") and k.split("|")[0] in pl}
    for i, p in lab["P"].items():
        pm = float(np.mean(lab["X"][i][os.environ.get("PK", "ss")])); o = own.get((p["name"], p["team"]), 0.0)
        if pm < 5 or p["pos"] == "DST": continue
        rows.append(dict(yr=sun[:4], date=sun, pos=p["pos"], pm=pm, sal=p["salary"], own=o, g=tag.get(p["team"], "day")))
X = pd.DataFrame(rows); X["lo"] = np.log(X.own.clip(lower=.002)); X["lp"] = np.log(X.pm); X["ls"] = np.log(X.sal); X["val"] = X.pm / X.sal * 1000
out = []
for dte, h in X.groupby("date"):
    tr = h[h.g == "day"]; F = lambda q: np.column_stack([np.ones(len(q)), q.lp, q.ls, q.val] + [(q.pos == c).astype(float) for c in ("QB", "RB", "WR")])
    b, *_ = np.linalg.lstsq(F(tr), tr.lo, rcond=None); res = tr.lo - F(tr) @ b; h = h.assign(mo=np.exp(F(h) @ b + res.var() / 2)); out.append(h)
X = pd.concat(out); X.to_pickle("/home/user/q182/q475.pkl")
print(X.groupby(["yr", "g"]).apply(lambda q: pd.Series(dict(n=len(q), real=q.own.mean(), model=q.mo.mean(), ratio=q.own.sum() / q.mo.sum()))).round(3).to_string())
print("by slate, MNF ratio:", X[X.g == "MNF"].groupby("date").apply(lambda q: round(q.own.sum() / q.mo.sum(), 2)).describe().round(2).to_dict())

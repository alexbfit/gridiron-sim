"""Selection-lab data for 2026 wk 4-14 main (Alex 12/16: catch the real top-10 cores our pool holds).
board(w) -> pts (desc), pay ladder (desc), top10 = list of name lists (real top-10 lineups, ties included up to rank 10)."""
import os, re, glob, gzip, json, zipfile, io, numpy as np, pandas as pd
F = "/home/user/gridiron-sim/backtests/fields"; PL = "/home/user/gridiron-sim/backtests/fields/sabersim/nfl/players"
LB = {4: 196151358, 5: 196403753, 7: 196905288, 8: 197220774, 9: 197411850}
DATE = {w: str((pd.Timestamp("2026-09-13") + pd.Timedelta(days=7 * (w - 1))).date()) for w in range(1, 19)}
POS = re.compile(r"\b(QB|RB|WR|TE|FLEX|DST)\s+")
def parse(s):
    parts = POS.split(" " + str(s)); out = []
    for k in range(1, len(parts) - 1, 2): out.append(parts[k + 1].strip())
    return [x for x in out if x]
def _ladder9():
    L = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[9]}.json.gz"))["lineups"]; return np.sort([float(r.get("payout") or 0) for r in L])[::-1]
def board(w):
    if w in LB:
        z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[w]}.json.gz")); L = z["lineups"]
        S = pd.concat([pd.read_csv(f) for f in glob.glob(f"{PL}/{DATE[w]}_dk_*Main*.csv.gz") if "Sun-Mon" not in f]); nm = dict(zip(S.pid, S.name))
        pts = np.array([float(r["points"] or 0) for r in L]); pay = np.sort([float(r.get("payout") or 0) for r in L])[::-1]
        o = np.argsort(-pts); cut = pts[o[9]]; top = [[nm.get(p, "?") for p in L[j]["pids"] if p] for j in o if pts[j] >= cut - 1e-6]
        return np.sort(pts)[::-1], pay, top
    if w == 14:
        z = zipfile.ZipFile("/mnt/project-files/research/live/wk14/contest-standings-198601993_mainPA_final.zip"); d = pd.read_csv(z.open(z.namelist()[0]), usecols=["Rank", "Points", "Lineup"], dtype=str); d["Points"] = pd.to_numeric(d.Points, errors="coerce")
    else:
        d = pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Rank", "Points", "Lineup"], dtype=str); d["Points"] = pd.to_numeric(d.Points, errors="coerce")
    d = d.dropna(subset=["Points"]); pts = np.sort(d.Points.values.astype(float))[::-1]; p9 = _ladder9()
    pay = p9[np.minimum((np.arange(len(pts)) * len(p9) / len(pts)).astype(int), len(p9) - 1)]
    cut = pts[9]; top = [parse(s) for s in d[d.Points >= cut - 1e-6].Lineup]
    return pts, np.sort(pay)[::-1], top
if __name__ == "__main__":
    for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14):
        pts, pay, top = board(w); print(w, len(pts), pts[0], pts[9], pay[0], len(top), top[0])

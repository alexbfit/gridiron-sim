import numpy as np, pandas as pd, json, gzip
F = "/home/user/gridiron-sim/backtests/fields"
LB = {4: 196151358, 5: 196403753, 6: 196888339, 7: 196905288, 8: 197220774, 9: 197411850}
def board(w):
    if w in LB: v = [r["points"] for r in json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[w]}.json.gz"))["lineups"]]
    else: v = pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Points"]).Points.dropna().values
    return np.sort(np.asarray(v, float))[::-1]

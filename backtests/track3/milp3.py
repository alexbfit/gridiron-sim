"""MILP under the builder stacking rules, copied from weekly/r53.py (QB + 2 own WR/TE, a bring-back, no QB + own RB, no DST vs own players, max 4 per team via salary/positions as r53)."""
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

def setup(P, M, stack=2, back=1):
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR") and P[i]["salary"] and P[i]["proj"] >= 0.5]
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids]); opp = np.array([P[i]["opp"] for i in ids])
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, 1, 1]
    for q in np.nonzero(pos == "QB")[0]:
        R.append(-float(stack) * (np.arange(n) == q) + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-float(back) * (np.arange(n) == q) + ((team == opp[q]) & (pos != "DST"))); rl.append(0); rh.append(np.inf)
        R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * (np.arange(n) == q)); rl.append(-np.inf); rh.append(3)
    for d in np.nonzero(pos == "DST")[0]:
        R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 9.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(9)
    return dict(ids=ids, X=X, n=n, pos=pos, sal=sal, team=team, opp=opp, R=np.array(R), rl=np.array(rl, float), rh=np.array(rh, float))

def solve(S, obj, extra=None):
    R, rl, rh = S["R"], S["rl"], S["rh"]
    if extra:
        for row, lo, hi in extra: R = np.vstack([R, row]); rl = np.append(rl, lo); rh = np.append(rh, hi)
    r = milp(-obj, constraints=LinearConstraint(R, rl, rh), integrality=np.ones(S["n"]), bounds=Bounds(0, 1))
    return None if r.x is None else tuple(sorted(np.nonzero(r.x > .5)[0]))

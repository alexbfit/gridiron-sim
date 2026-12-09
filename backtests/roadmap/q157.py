"""Q157: pairwise residual correlation by role pair on real 2024-25 outcomes vs the lab copula (t375_build.cor, = R76 roles).
Refreshed T3-75 labs (act_fix: QB/DST shift corrected, T3-78). Residual per player = (act_fix - SS proj) / sd of its own SS-ladder draws,
then the rank-normal score of that residual within its draws (copula scale: Phi^-1 of the actual's percentile in the player's draws).
Pairs within a game, players with proj >= 4 (DST any). Pearson of the copula scores by category, 2024 vs 2025, vs the lab's value;
and the sim's own pairwise corr of the same scores in draw space (should equal the lab value) as a check."""
import os, sys, glob, pickle, itertools, collections, numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, "/home/user/t3")
src = open("/home/user/t3/t375_build.py").read(); exec(src[src.index("def cor"):src.index("U = np.array")])
def cat(a, b):
    pa, pb = sorted([a["pos"], b["pos"]])
    if "DST" in (pa, pb):
        d, o = (a, b) if a["pos"] == "DST" else (b, a)
        if o["pos"] == "DST": return "DST-DST"
        return f"DST-own {o['pos']}" if o["team"] == d["team"] else f"DST-opp {o['pos']}"
    if a["team"] == b["team"]: return f"same {pa}-{pb}"
    return f"opp {pa}-{pb}"
acc = collections.defaultdict(list)
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; yr = lab["date"][:4] if lab["date"][5:7] >= "08" else str(int(lab["date"][:4]) - 1)
    keep = [k for k in P if P[k]["proj"] >= 4 or P[k]["pos"] == "DST"]
    zsc = {}
    for k in keep:
        x = np.asarray(lab["X"][k]["ss"], float); u = (np.searchsorted(np.sort(x), P[k]["act_fix"]) + .5) / (len(x) + 1); zsc[k] = stats.norm.ppf(u)
    for a, b in itertools.combinations(keep, 2):
        if P[a]["game"] != P[b]["game"]: continue
        pa = dict(P[a], rk=0); pb = dict(P[b], rk=0); c = cat(pa, pb)
        acc[(yr, c)].append((zsc[a], zsc[b], cor(pa, pb)))
rows = []
for (yr, c), v in acc.items():
    v = np.array(v); rows.append(dict(yr=yr, cat=c, n=len(v), real=np.corrcoef(v[:, 0], v[:, 1])[0, 1], lab=v[:, 2].mean()))
T = pd.DataFrame(rows).pivot(index="cat", columns="yr", values=["n", "real", "lab"]); T.columns = [f"{a}_{b}" for a, b in T.columns]
T["lab"] = T["lab_2024"]; T = T.drop(columns=["lab_2024", "lab_2025"]); T["gap24"] = T.real_2024 - T.lab; T["gap25"] = T.real_2025 - T.lab
T["se"] = 1 / np.sqrt(T[["n_2024", "n_2025"]].min(1)); pd.set_option("display.width", 200)
print(T.sort_values("n_2024", ascending=False).round(3).to_string())

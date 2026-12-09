"""Q174 + Q175: archive winner profiles for the QB-game floor rule. 31 real Sunday Millys (T3-75 labs, 2024-25).
Q175: rank of the QB's game by Vegas total (nfldata total_line; 1 = highest) for the 1st-place lineup, the top 0.1%, the whole field,
and our live 150 (k3 + 35% on genlab seeds 7/11/13). Q174: kickoff window of the QB's game (early 1pm vs late 4pm) for the same groups.
2024 = fit, 2025 = hold."""
import os, sys, glob, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); sys.path.insert(0, B + "/roadmap")
import ssload; from rmlib import select  # noqa
G = pd.read_csv("/home/user/ext/games.csv"); G = G[G.season.isin([2024, 2025]) & (G.game_type == "REG")]
fix = {"LAR": "LA", "JAX": "JAX", "WSH": "WAS", "LVR": "LV", "OAK": "LV"}; tm = lambda t: fix.get(t, t)
rows = {r["contest_id"]: r for r in ssload.index()}; out = []
for f in sorted(glob.glob("/home/user/t375/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); date = lab["date"]; P = lab["P"]
    g = G[G.gameday == date].copy()
    if g.empty: continue
    g["rk"] = g.total_line.rank(ascending=False, method="min"); g["late"] = g.gametime >= "15:00"
    info = {}
    for r in g.itertuples():
        for t in (r.away_team, r.home_team): info[t] = (int(r.rk), bool(r.late))
    z = ssload.field(rows[str(lab["cid"])]); pl = z["pl"]; Pz = z["P"]; pts = np.asarray(z["pts"])
    qcol = Pz[:, 0]
    qi = np.array([info.get(tm(pl[int(q)]["team"]), (np.nan, np.nan)) for q in qcol], float); P_ = pts[: len(qcol)]
    o = np.argsort(-P_); top = o[: max(1, int(.001 * len(P_)))]
    out.append(dict(yr=date[:4] if date[5:7] >= "08" else str(int(date[:4]) - 1), grp="1st", rk=qi[o[0], 0], late=qi[o[0], 1]))
    for k in top: out.append(dict(yr=out[-1]["yr"], grp="top0.1%", rk=qi[k, 0], late=qi[k, 1]))
    s = np.random.default_rng(1).choice(len(qi), min(len(qi), 3000), replace=False)
    for k in s: out.append(dict(yr=out[-1]["yr"], grp="field", rk=qi[k, 0], late=qi[k, 1]))
    keys = list(P); X = {k: np.asarray(lab["X"][k]["ss"], np.float32) for k in keys}
    for pg in glob.glob(f"/home/user/t375/pools/genlab_{lab['cid']}_*_400_avg.pkl"):
        if int(pg.split("_")[-3]) not in (7, 11, 13): continue
        L = [tuple(c) for c in pickle.load(open(pg, "rb"))["cands"]]; T = np.stack([sum(X[i] for i in c) for c in L], 1); kept = select(L, T.mean(0) + 3 * T.std(0), 150)
        for j in kept:
            q = next(i for i in L[j] if P[i]["pos"] == "QB"); v = info.get(tm(P[q]["team"]), (np.nan, np.nan)); out.append(dict(yr=out[-1]["yr"], grp="ours150", rk=v[0], late=v[1]))
    print(date, flush=True)
D = pd.DataFrame(out); D.to_pickle(f"{B}/roadmap/q175.pkl")
D["rkb"] = pd.cut(D.rk, [0, 1, 2, 3, 5, 20], labels=["1", "2", "3", "4-5", "6+"])
for yr, d in D.groupby("yr"):
    print(f"\n== {yr}: QB game rank by total (share)"); print(pd.crosstab(d.grp, d.rkb, normalize="index").round(3).to_string())
    print(f"late-window QB share: " + ", ".join(f"{k} {v:.3f}" for k, v in d.groupby("grp").late.mean().items()))

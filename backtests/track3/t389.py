"""T3-89 (Q201): why is our 150 late-window heavy? Per lab: kickoff window per game (nflverse games.csv; late = 16:00+ ET).
Compare late share of (a) QBs in our live kept 150 (seed 7..19), (b) sim QB mean points (SS), (c) real QB points (act_fix), (d) sim
P(game is the top-scoring game), (e) the real field's QB use (from Milly board? not available here -> use SS proj_own), for QBs with proj >= 10."""
import os, sys, pickle, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
gm = pd.read_csv("/home/user/dl/games.csv"); gm = gm[gm.season.isin([2024, 2025])]
ALIAS = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "LV": "LV", "OAK": "LV"}
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; R = []
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; g = gm[gm.gameday == lab["date"]]
    late = {}
    for r in g.itertuples():
        for t in (r.home_team, r.away_team): late[ALIAS.get(t, t)] = int(r.gametime[:2]) >= 16
    tm = lambda t: late.get(ALIAS.get(t, t))
    qbs = [i for i in P if P[i]["pos"] == "QB" and P[i]["proj"] >= 10 and tm(P[i]["team"]) is not None]
    if not qbs: print("no map", lab["date"]); continue
    Lq = np.array([tm(P[i]["team"]) for i in qbs], float)
    mean = np.array([np.mean(lab["X"][i]["ss"]) for i in qbs]); act = np.array([P[i].get("act_fix", np.nan) for i in qbs]); own = np.array([np.nan_to_num(P[i]["own"]) for i in qbs])
    p90 = np.array([np.percentile(lab["X"][i]["ss"], 90) for i in qbs])
    row = dict(date=lab["date"], late_qbs=Lq.mean(), sim_mean=(Lq * mean).sum() / mean.sum(), sim_p90=(Lq * p90).sum() / p90.sum(),
               own=(Lq * own).sum() / max(own.sum(), 1e-9), real=np.nansum(Lq * act) / np.nansum(act))
    sh = []
    for s in (7, 11, 13, 17, 19):
        gp = f"{G}/genlab_{lab['cid']}_{s}_400_avg.pkl"
        if not os.path.exists(gp): continue
        L = [tuple(c) for c in pickle.load(open(gp, "rb"))["cands"]]; T = tot(L, {i: lab["X"][i]["ss"] for i in P}); kept = select(L, T.mean(0) + 3 * T.std(0), 150)
        q = [next(i for i in L[j] if P[i]["pos"] == "QB") for j in kept]; sh.append(np.mean([bool(tm(P[i]["team"])) for i in q]))
        if s == 7: row["pool"] = np.mean([bool(tm(P[next(i for i in c if P[i]["pos"] == "QB")]["team"])) for c in L])
    row["ours150"] = np.mean(sh); R.append(row)
d = pd.DataFrame(R); d["yr"] = d.date.str[:4]; pd.set_option("display.width", 200)
print(d.groupby("yr")[["late_qbs", "own", "sim_mean", "sim_p90", "real", "pool", "ours150"]].mean().round(3))
print("corr ours150 - own vs sim_p90 - sim_mean:", np.corrcoef(d.ours150 - d.own, d.sim_p90 - d.sim_mean)[0, 1].round(2))

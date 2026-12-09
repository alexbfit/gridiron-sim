"""T3-90 (Q201 arm): cap late-window-QB lineups in selection at the field's late QB share (SS proj own) x m, m 1.0 / 1.2, vs live.
Real Milly fields, 5 seeds, 2024 | 2025, n150/50/20 (20 = every other of 50)."""
import os, sys, pickle, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select, C  # noqa
gm = pd.read_csv("/home/user/dl/games.csv"); gm = gm[gm.season.isin([2024, 2025])]; ALIAS = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "OAK": "LV"}
LD = os.path.join(os.path.dirname(C), "sabersim"); G = os.path.dirname(os.path.abspath(__file__)) + "/gen/lab"; out = {}
def csel(cands, score, N, flag, maxn, cap=.35):
    capn = np.ceil(cap * N); used, kept, nl = {}, [], 0
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if flag[j] and nl >= maxn: continue
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j); nl += flag[j]
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
for f in sorted(glob.glob(f"{LD}/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; g = gm[gm.gameday == lab["date"]]; late = {}
    for r in g.itertuples():
        for t in (r.home_team, r.away_team): late[ALIAS.get(t, t)] = int(r.gametime[:2]) >= 16
    qbs = [i for i in P if P[i]["pos"] == "QB" and P[i]["proj"] >= 10]; own = {i: np.nan_to_num(P[i]["own"]) for i in qbs}
    sh = sum(own[i] for i in qbs if late.get(ALIAS.get(P[i]["team"], P[i]["team"]))) / max(sum(own.values()), 1e-9)
    Mss = {i: lab["X"][i]["ss"] for i in P}
    for s in (7, 11, 13, 17, 19):
        gp = f"{G}/genlab_{lab['cid']}_{s}_400_avg.pkl"
        if not os.path.exists(gp): continue
        L = [tuple(c) for c in pickle.load(open(gp, "rb"))["cands"]]; A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = tot(L, Mss); k3 = T.mean(0) + 3 * T.std(0)
        fl = np.array([int(bool(late.get(ALIAS.get(P[q]["team"], P[q]["team"])))) for q in (next(i for i in c if P[i]["pos"] == "QB") for c in L)])
        for N in (150, 50):
            sel = {"live": select(L, k3, N), "m1.0": csel(L, k3, N, fl, np.ceil(sh * N)), "m1.2": csel(L, k3, N, fl, np.ceil(1.2 * sh * N))}
            for V, kept in sel.items():
                sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
for N in (150, 50, 20):
    for V in ("m1.0", "m1.2"):
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for (d, s, n_, v) in out if n_ == N and v == "live" and d.startswith(yr)})
            dd = np.array([out[(d, s, N, V)][0] - out[(d, s, N, "live")][0] for d, s in ks]); t1 = sum(out[(d, s, N, V)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            r.append(f"{yr} {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top1% {t1:+d}")
        print(f"n {N} {V:5} " + " | ".join(r) + f" (n {len(ks)})")

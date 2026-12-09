"""Q411 part 2 (selection level): re-rank existing pools (seeds 7/11, t375 Milly 2024-25) by k3 on 'props' draws with
Questionable skill players at full vs x0.93 (live-like discount). Grade t3x4+8 / top-50 / top-150 against the real Milly board."""
import pickle, glob, re, numpy as np, pandas as pd
d = pd.read_pickle("/home/user/q411_players.pkl"); d = d[d.src == "t375"]
Q = {(r.yr, r.wk, r.name) for r in d.itertuples() if r.st == "Questionable"}
g = pd.read_csv("/tmp/games.csv"); wk = {r.gameday: (r.season, r.week) for r in g.itertuples() if r.season >= 2024 and r.game_type == "REG" and r.weekday == "Sunday"}
res = []
for f in sorted(glob.glob("/mnt/project-files/research/t375/labs/lab_*.pkl")):
    L = pickle.load(open(f, "rb")); sw = wk[L["date"]]; P = L["P"]
    qs = {i for i, p in P.items() if (sw[0], sw[1], p["name"]) in Q}
    pts = np.sort(L["pts"])[::-1]
    for seed in (7, 11):
        pf = f"/mnt/project-files/research/t375/pools/genlab_{L['cid']}_{seed}_400_avg.pkl"
        try: C = pickle.load(open(pf, "rb"))["cands"]
        except FileNotFoundError: continue
        C = list({tuple(sorted(c)) for c in C})
        A = np.array([P[i]["act"] for i in range(max(P) + 1)] if False else [0])
        for arm, s in (("full", 1.0), ("q93", 0.93)):
            tot = [sum(np.asarray(L["X"][i]["props"], float) * (s if i in qs else 1.0) for i in c) for c in C]
            k3 = np.array([t.mean() + 3 * t.std() for t in tot]); o = np.argsort(-k3)
            act = np.array([sum(P[i]["act"] for i in C[j]) for j in o])
            e20 = np.r_[np.repeat(act[:3], 4), act[3:11]]
            for nm, v in (("t3x4+8", e20), ("n50", act[:50]), ("n150", act[:150])):
                res.append(dict(yr=sw[0], cid=L["cid"], seed=seed, arm=arm, set=nm, top1=(v >= L["top1"]).sum(), top01=(v >= L["top01"]).sum(), best=(pts > v.max()).sum() + 1, top5=np.sort(v)[-5:].mean(), nq=len(qs), qin=sum(any(i in qs for i in C[j]) for j in o[:20])))
r = pd.DataFrame(res); r.to_pickle("/home/user/q411b.pkl")
for yr in (2024, 2025):
    x = r[r.yr == yr]
    p = x.pivot_table(index=["cid", "seed", "set"], columns="arm", values=["top1", "top01", "top5", "qin"]).groupby(level="set").mean()
    print(yr, "slates", x.cid.nunique()); print(p.round(3))

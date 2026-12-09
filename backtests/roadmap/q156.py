"""Q156: is the sim's P(top 0.1%) calibrated on REAL field lineups? T3-75 lab (31 real Millys 2024-25, SaberSim-ladder copula,
2,000 draws on SS means). Per slate: 30K real entries sampled; each scored on every draw; per-draw top-0.1% bar = the field's own
99.9th percentile. Sim p = share of draws a lineup clears it. Real hit = real points >= real top-0.1% bar. Reliability by p bucket,
and the hit/p ratio by QB stack size (# own WR/TE), bring-back, salary left, and top-game share, pooled; 2024 vs 2025 separately."""
import os, sys, glob, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
LABS = "/home/user/t375"; rows = {r["contest_id"]: r for r in ssload.index()}; recs = []
for f in sorted(glob.glob(f"{LABS}/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    z = ssload.field(rows[cid]); rng = np.random.default_rng(int(cid) % 2**31)
    R = z["P"]; pts = z["pts"]; sel = rng.choice(len(R), min(len(R), 30000), replace=False); R, rp = R[sel], np.asarray(pts)[sel] if len(pts) == len(z["P"]) else None
    if rp is None: print("skip pts mismatch", cid); continue
    ok = np.array([all(int(i) in pos_ for i in r) for r in R]); R, rp = R[ok], rp[ok]; J = np.array([[pos_[int(i)] for i in r] for r in R])
    S = sum(X[J[:, c]] for c in range(9))  # (n, D)
    bar = np.quantile(S, .999, axis=0); p = (S >= bar[None, :]).mean(1)
    team = np.array([P[k]["team"] for k in keys]); opp = np.array([P[k]["opp"] for k in keys]); pos = np.array([P[k]["pos"] for k in keys]); sal = np.array([P[k]["salary"] for k in keys])
    qb = J[:, 0]; mates = ((team[J] == team[qb][:, None]) & np.isin(pos[J], ["WR", "TE"])).sum(1); back = ((team[J] == opp[qb][:, None]) & np.isin(pos[J], ["RB", "WR", "TE"])).sum(1)
    games = np.array([P[k]["game"] for k in keys]); g = games[J]; topg = np.array([pd.Series(r).value_counts().iloc[0] for r in g])
    recs.append(pd.DataFrame(dict(cid=cid, yr=lab["date"][:4], p=p, hit=(rp >= lab["top01"]), mates=np.minimum(mates, 3), back=np.minimum(back, 2), left=50000 - sal[J].sum(1), topg=np.minimum(topg, 6))))
    print(lab["date"], cid, len(R), "mean p", round(p.mean(), 4), "real hit", round(recs[-1].hit.mean(), 4), flush=True)
D = pd.concat(recs, ignore_index=True); D.to_pickle(f"{B}/roadmap/q156.pkl")
D["pb"] = pd.cut(D.p, [-1, 0, .0005, .001, .002, .005, .01, 1], labels=["0", "<.05%", ".05-.1%", ".1-.2%", ".2-.5%", ".5-1%", "1%+"])
D["lb"] = pd.cut(D.left, [-1, 0, 300, 800, 2000, 50000], labels=["0", "<=300", "<=800", "<=2K", ">2K"])
pd.set_option("display.width", 200)
for yr in ("2024", "2025"):
    d = D[D.yr == yr]; print(f"\n== {yr}: {d.cid.nunique()} slates, {len(d)} entries; mean sim p {d.p.mean():.4%} vs real hit {d.hit.mean():.4%}")
    print("reliability:"); print(d.groupby("pb", observed=True).agg(n=("p", "size"), sim=("p", "mean"), real=("hit", "mean")).assign(ratio=lambda t: t.real / t.sim).round(5).to_string())
    for k in ("mates", "back", "lb", "topg"):
        print(f"by {k}:"); print(d.groupby(k, observed=True).agg(n=("p", "size"), sim=("p", "mean"), real=("hit", "mean")).assign(ratio=lambda t: t.real / t.sim).round(5).to_string())

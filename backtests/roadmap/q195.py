"""Q195: calibrate the SS-ladder draws' overconfidence (Q156: slope ~0.5), then re-test payout-EV ranking (Q183).
Calibration = extra independent per-player noise: X_k = X + k * sd_i * N(0,1), k in 0 / .5 / 1 / 1.5. Fit k on 2024 (real hit rate
of the field's top sim bucket vs its sim p, 10K real entries per slate); then on 2025 boards: arms live k3 (raw draws), k3_cal,
ev_cal (Q183 EV with the calibrated draws vs the fitted field). Contests as in Q183; n 20 and min(max, 150)."""
import os, sys, glob, json, gzip, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/roadmap"); sys.path.insert(0, B + "/sabersim")
import ssload; from rm43 import sample; from rmlib import select  # noqa
LABS = "/home/user/t375"; LB = "/home/user/lb"; FIT = (1.5, 0.0, 0.5, 0.98, 0.03); KS = (0, .5, 1.0, 1.5)
rows_ss = {r["contest_id"]: r for r in ssload.index()}
idx = pd.read_csv(f"{LB}/contests_index.csv"); have = {int(f.split("_")[1].split(".")[0]) for f in os.listdir(f"{LB}/leaderboards/nfl") if f.endswith(".json.gz") and "missing" not in f}
idx = idx[idx.contest_id.isin(have) & (idx.game_type == "Classic") & idx.slate_name.str.contains("Main")]
def board(cid):
    L = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]
    pts = np.array([l["points"] or 0 for l in L], float); pay = np.array([l["payout"] or 0 for l in L], float); o = np.argsort(-pts)
    return pts[o], np.maximum.accumulate(pay[o][::-1])[::-1]
def exceed(Fd, t, k=50):
    F = len(Fd); u = Fd[k - 1]; beta = max(Fd[:k - 1].mean() - u, 1e-3)
    return np.where(t > u, (k / F) * np.exp(-(t - u) / beta), np.searchsorted(-Fd, -t, "left") / F)
labs = sorted(glob.glob(f"{LABS}/labs/lab_*.pkl"))
# --- 1. calibration curve per k (both years reported, k picked on 2024)
cal = []
for f in labs:
    lab = pickle.load(open(f, "rb")); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); sd = X.std(1, keepdims=True)
    z = ssload.field(rows_ss[str(lab["cid"])]); rng = np.random.default_rng(1); R = z["P"]; pts = np.asarray(z["pts"])
    s = rng.choice(len(R), min(len(R), 10000), replace=False); R, rp = R[s], pts[s]
    ok = np.array([all(int(i) in pos_ for i in r) for r in R]); J = np.vectorize(lambda u: pos_[int(u)])(R[ok]); hit = rp[ok] >= lab["top01"]
    for k in KS:
        Xk = X + k * sd * np.random.default_rng(7).standard_normal(X.shape).astype(np.float32)
        S = sum(Xk[J[:, c]] for c in range(9)); p = (S >= np.quantile(S, .999, axis=0)[None, :]).mean(1)
        cal.append(dict(yr=lab["date"][:4] if lab["date"][5:7] >= "08" else str(int(lab["date"][:4]) - 1), k=k, hi_sim=p[p > .002].mean(), hi_real=hit[p > .002].mean(), n_hi=int((p > .002).sum()),
                        zero_real=hit[p == 0].mean(), base=hit.mean(), ratio=(p[hit].mean() / p[~hit].mean())))
C = pd.DataFrame(cal); g = C.groupby(["yr", "k"]).mean(numeric_only=True); g["hi_cal"] = g.hi_real / g.hi_sim; print(g.round(5).to_string(), flush=True)
k24 = g.loc["2024"].assign(err=lambda t: (t.hi_cal - 1).abs()).err.idxmin(); print("k picked on 2024:", k24, flush=True)
# --- 2. ranking test with the picked k
out = []
for f in labs:
    lab = pickle.load(open(f, "rb")); date = lab["date"]; P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    cs = idx[idx.date == date]
    if cs.empty: continue
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); Xc = X + k24 * X.std(1, keepdims=True) * np.random.default_rng(7).standard_normal(X.shape).astype(np.float32)
    pl = [dict(pos=P[k]["pos"], proj_own_mme=(P[k]["own"] if P[k]["own"] == P[k]["own"] else 0), team=P[k]["team"], opp=P[k]["opp"], sal=P[k]["salary"], proj=P[k]["proj"]) for k in keys]
    try: Lf = sample(pl, 20000, *FIT, np.random.default_rng(int(lab["cid"]) % 2**31))
    except ValueError: continue
    Fs = -np.sort(-sum(Xc[Lf[:, c]] for c in range(9)), 0); boards = {int(c.contest_id): board(c.contest_id) for c in cs.itertuples()}
    for g_ in sorted(glob.glob(f"{LABS}/pools/genlab_{lab['cid']}_*_400_avg.pkl")):
        s = int(g_.split("_")[-3])
        if s not in (7, 11, 13): continue
        L = [tuple(c) for c in pickle.load(open(g_, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(P[i]["act"] for i in c) for c in L])
        T = sum(X[Lj[:, c]] for c in range(9)).T; Tc = sum(Xc[Lj[:, c]] for c in range(9)).T
        k3 = T.mean(0) + 3 * T.std(0); k3c = Tc.mean(0) + 3 * Tc.std(0); Ex = np.stack([exceed(Fs[:, d], Tc[d]) for d in range(Tc.shape[0])])
        for c in cs.itertuples():
            cid = int(c.contest_id); pts, pay = boards[cid]; N = len(pts); ev = pay[np.minimum((Ex * N).astype(int), N - 1)].mean(0)
            for n in sorted({min(int(c.max_per_user), 150), 20}):
                if n > c.max_per_user: continue
                for arm, key in (("live", k3), ("k3_cal", k3c), ("ev_cal", ev + 1e-9 * k3c)):
                    kept = select(L, key, n); a = A[kept]; r = np.searchsorted(-pts, -a, "left"); w = pay[np.minimum(r, N - 1)]
                    out.append(dict(date=date, seed=s, cid=cid, name=c.name, fee=c.entry_fee, n=n, arm=arm, cost=n * c.entry_fee, win=float(w.sum()), cash=float((w > 0).mean()), top1=float((r < .01 * N).mean())))
    print(date, flush=True)
d = pd.DataFrame(out); d.to_pickle(f"{B}/roadmap/q195.pkl"); d["yr"] = d.date.str[:4]
d["type"] = d.name.str.extract(r"(Millionaire|Play-Action|mini-MAX)")[0].fillna("other"); d.loc[d.fee >= 100, "type"] = "high$ Milly"
for (t, n, arm), g2 in d[d.arm != "live"].groupby(["type", "n", "arm"]):
    line = []
    for yr in ("2024", "2025"):
        a = g2[g2.yr == yr].set_index(["date", "seed", "cid"]); b = d[(d.arm == "live") & (d.type == t) & (d.n == n) & (d.yr == yr)].set_index(["date", "seed", "cid"])
        if a.empty: continue
        dd = a.win - b.win.reindex(a.index)
        line.append(f"{yr} roi {a.win.sum()/a.cost.sum()-1:+.2f} vs {b.win.sum()/b.cost.sum()-1:+.2f} w{(dd>0).sum()}/l{(dd<0).sum()} cash {a.cash.mean()-b.cash.mean():+.3f} top1% {a.top1.mean()-b.top1.mean():+.3f}")
    print(f"{t:12} n {n:3} {arm:7} " + " | ".join(line))

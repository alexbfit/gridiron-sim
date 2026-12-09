"""Q183 (game theory): rank lineups by expected PRIZE under each contest's real payout curve vs k3 + 35%.
T3-75 lab (31 Sunday mains 2024-25, SS-ladder draws, genlab pools seeds 7/11/13). For every real classic Main GPP that date
(full SaberSim board: points + payout per rank): sim EV_j = mean over draws of payout[rank], rank = 1 + N * P(field lineup > ours),
field = RM43 fitted sampler (20K, exponential tail above its top 50). Arms (35% cap, n = min(max entries, 150) and n 20):
live k3; ev_own (this contest's curve); ev_milly (that date's Milly curve, to see if the shape matters). Graded on the real board.
2024 = fit year (nothing is tuned here), 2025 = hold."""
import os, sys, glob, json, gzip, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/roadmap"); from rm43 import sample  # noqa
def select(cands, score, N, cap=.35):   # live 35% usage cap (= t3lib.select)
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
LABS = "/home/user/t375"; LB = "/home/user/lb"; FIT = (1.5, 0.0, 0.5, 0.98, 0.03); OUT = f"{B}/roadmap/q183.pkl"
idx = pd.read_csv(f"{LB}/contests_index.csv"); have = {int(f.split("_")[1].split(".")[0]) for f in os.listdir(f"{LB}/leaderboards/nfl") if f.endswith(".json.gz") and "missing" not in f}
idx = idx[idx.contest_id.isin(have) & (idx.game_type == "Classic") & idx.slate_name.str.contains("Main")]
def board(cid):
    L = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]
    pts = np.array([l["points"] or 0 for l in L], float); pay = np.array([l["payout"] or 0 for l in L], float); o = np.argsort(-pts)
    pts, pay = pts[o], pay[o]; pay = np.maximum.accumulate(pay[::-1])[::-1]  # ties: payout non-increasing in rank
    return pts, pay
def exceed(Fsorted_desc, t, k=50):
    """Fsorted_desc: (F,) one draw's field scores desc; t: our scores. P(field > t) with an exponential tail above the k-th."""
    F = len(Fsorted_desc); u = Fsorted_desc[k - 1]; beta = max(Fsorted_desc[:k - 1].mean() - u, 1e-3)
    emp = np.searchsorted(-Fsorted_desc, -t, "left") / F; tail = (k / F) * np.exp(-(t - u) / beta)
    return np.where(t > u, tail, emp)
out = pickle.load(open(OUT, "rb")) if os.path.exists(OUT) else []
done = {(r["date"], r["seed"]) for r in out}
for f in sorted(glob.glob(f"{LABS}/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); date = lab["date"]; P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}
    pools = sorted(g for g in glob.glob(f"{LABS}/pools/genlab_{lab['cid']}_*_400_avg.pkl") if int(g.split("_")[-3]) in (7, 11, 13))
    cs = idx[idx.date == date]
    if cs.empty or not pools or all((date, int(g.split("_")[-3])) in done for g in pools): continue
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys]); D = X.shape[1]
    pl = [dict(pos=P[k]["pos"], proj_own_mme=(P[k]["own"] if P[k]["own"] == P[k]["own"] else 0), team=P[k]["team"], opp=P[k]["opp"], sal=P[k]["salary"], proj=P[k]["proj"]) for k in keys]
    try: Lf = sample(pl, 20000, *FIT, np.random.default_rng(int(lab["cid"]) % 2**31))
    except ValueError: print(date, "skip (no own)"); continue
    Fs = -np.sort(-sum(X[Lf[:, c]] for c in range(9)), 0)  # (F, D) desc per draw
    boards = {int(c.contest_id): board(c.contest_id) for c in cs.itertuples()}
    milly = cs[cs.name.str.contains("Millionaire") & (cs.entry_fee < 100)]; milly_id = int(milly.sort_values("entries").contest_id.iloc[-1]) if len(milly) else None
    for g in pools:
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T  # (D, 400)
        k3 = T.mean(0) + 3 * T.std(0); Ex = np.stack([exceed(Fs[:, d], T[d]) for d in range(D)])  # (D, 400)
        def ev(cid):
            pts, pay = boards[cid]; N = len(pts); r = np.minimum((Ex * N).astype(int), N - 1); return pay[r].mean(0)
        for c in cs.itertuples():
            cid = int(c.contest_id); pts, pay = boards[cid]; N = len(pts)
            sc = {"live": k3, "ev_own": ev(cid) + 1e-9 * k3}
            if milly_id and milly_id != cid: sc["ev_milly"] = ev(milly_id) + 1e-9 * k3
            for n in sorted({min(int(c.max_per_user), 150), 20}):
                if n > c.max_per_user: continue
                for arm, key in sc.items():
                    kept = select(L, key, n); a = A[kept]; r = np.searchsorted(-pts, -a, "left"); w = pay[np.minimum(r, N - 1)]
                    out.append(dict(date=date, yr=date[:4], seed=s, cid=cid, name=c.name, N=N, fee=c.entry_fee, n=n, arm=arm, cost=n * c.entry_fee,
                                    win=float(w.sum()), cash=float((w > 0).mean()), top1=float((r < .01 * N).mean()), best=int(r.min()) + 1))
    pickle.dump(out, open(OUT, "wb")); print(date, "contests", len(cs), flush=True)
d = pd.DataFrame(out); d["type"] = d.name.str.extract(r"(Millionaire|Play-Action|mini-MAX)")[0].fillna("other")
d.loc[d.fee >= 100, "type"] = "high$ Milly"
print("\npaired vs live: sum prize difference / cost, w/l by contest-seed, by type x n x year")
for (t, n, arm), g in d[d.arm != "live"].groupby(["type", "n", "arm"]):
    line = []
    for yr in ("2024", "2025"):
        a = g[g.yr == yr]; b = d[(d.arm == "live") & (d.type == t) & (d.n == n) & (d.yr == yr)].set_index(["date", "seed", "cid"])
        if a.empty: continue
        a = a.set_index(["date", "seed", "cid"]); dd = a.win - b.win.reindex(a.index); roi_l = b.win.sum() / b.cost.sum() - 1; roi_a = a.win.sum() / a.cost.sum() - 1
        line.append(f"{yr} roi {roi_a:+.2f} vs live {roi_l:+.2f} w{(dd>0).sum()}/l{(dd<0).sum()} cash {a.cash.mean()-b.cash.mean():+.3f} top1% {a.top1.mean()-b.top1.mean():+.3f}")
    print(f"{t:12} n {n:3} {arm:8} " + " | ".join(line))

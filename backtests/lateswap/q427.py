"""Q427 (top-end late swap at the 4 PM lock). Real 2024-25 Sunday main slates (t375 labs), biggest $3 20-max room (PA) as the board.
Entries: t3x4+8 of the top 20 by rank arm (k3 / p999 on draw set d0, selc 35% cap, as roadmap q498). At 4 PM the early (1 PM)
games are final: early points are the real actuals. Target tau = ratio x pool max mean, ratio = median(real 10th / max mean) of the OTHER year.
Swap arms (late players only, same salary cap, DK position rules; optimise on d0 draws):
  none      no change
  dead_same entries with P(beat tau) < EPS get the single best late re-config (all copies alike)
  dead_div  same entries, joint greedy: each pick maximises P(any of our 20 beats tau) (copies get different configs)
  all_div   dead_div + copies 2-4 of every copied lineup re-optimised by the same joint greedy (copy 1 kept)
Grade: real actual totals on the real board (prize, best gap to the real 10th, top-100/1000 counts, top 10 hits) and
P(any entry beats real 10th / 1st) with early = actual and late from independent draw sets d1, d2."""
import os, sys, glob, gzip, json, pickle, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
LB = "/home/user/sslb"; T375 = "/mnt/project-files/research/t375"; EPS = float(os.environ.get("EPS", .002))
d = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
have = {f.split("_")[1].split(".")[0] for f in os.listdir(f"{LB}/leaderboards/nfl") if f.endswith(".json.gz")}
d = d[d.contest_id.isin(have) & (d.game_type == "Classic")]
G = pd.read_csv("/tmp/games.csv"); N = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(t, t)
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def board(cid):
    L = json.load(gzip.open(f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"))["lineups"]
    return np.sort([float(l["points"] or 0) for l in L])[::-1], np.sort([float(l.get("payout") or 0) for l in L])[::-1]
def prize(ours, pts, pay):
    allp = np.sort(np.concatenate([pts, ours]))[::-1]; pay = np.concatenate([pay, np.zeros(len(ours) + 5)]); cp = np.concatenate([[0], np.cumsum(pay)])
    above = np.searchsorted(-allp, -ours - .005, side="left"); tie = np.searchsorted(-allp, -ours + .005, side="right") - above
    return (cp[above + tie] - cp[above]) / tie
def selc(cands, score, n, cap=.35):
    capn = np.ceil(cap * n); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= n: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
def valid(pos):
    c = {p: pos.count(p) for p in ("QB", "RB", "WR", "TE", "DST")}
    return c["QB"] == 1 and c["DST"] == 1 and c["RB"] >= 2 and c["WR"] >= 3 and c["TE"] >= 1 and c["RB"] + c["WR"] + c["TE"] == 7
def prep(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{T375}/draws/draws_{cid}.npz"): return None
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return None
    P = lab["P"]; keys = list(P); z = np.load(f"{T375}/draws/draws_{cid}.npz"); assert list(z["ids"]) == keys
    day = str(lab["date"])[:10]; gd = G[G.gameday == day]; late_g = {frozenset((N(r.home_team), N(r.away_team))) for r in gd.itertuples() if r.gametime >= "16:00"}
    late = np.array([frozenset(N(t) for t in P[k]["game"].split("_")) in late_g for k in keys])
    ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    D = [x * (ppm / np.maximum(x.mean(1), 1e-6))[:, None] for x in (X0, z["ss2"].T.astype(np.float32), z["ss3"].T.astype(np.float32))]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    return dict(cid=cid, yr=str(lab["date"])[:4], date=day, P=P, keys=keys, late=late, D=D, act=act, pts=bds[0][0], pay=bds[0][1],
                pos=[P[k]["pos"] for k in keys], sal=np.array([P[k]["salary"] for k in keys], float))
def configs(S, E, s, tau, X):
    """late re-configs for an entry with early set E (indices) and late set S: arrays of combos + their draw sums."""
    k = len(S); late_ids = np.where(s["late"])[0]
    if k == 0: return None
    size = {1: 40, 2: 40, 3: 30, 4: 22, 5: 16}.get(k, 13)
    p99 = np.quantile(X[late_ids], .99, axis=1); C = list(late_ids[np.argsort(-p99)[:size]]); C = list(dict.fromkeys(C + list(S)))
    epos = [s["pos"][i] for i in E]; esal = s["sal"][E].sum(); out = []
    for cb in itertools.combinations(C, k):
        if esal + s["sal"][list(cb)].sum() > 50000: continue
        if valid(epos + [s["pos"][i] for i in cb]): out.append(cb)
    cb = np.array(out); return cb, X[cb].sum(1)       # (n, k), (n, draws)
def job(args):
    f, seed, ratio = args; s = prep(f)
    if s is None: return []
    g = f"{T375}/pools/genlab_{s['cid']}_{seed}_400_avg.pkl"
    if not os.path.exists(g): return []
    pos_ = {k: j for j, k in enumerate(s["keys"])}; L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
    X0 = s["D"][0]; T = X0[Lj].sum(1); m = T.mean(1); mx = m.max(); tau = ratio[s["yr"]] * mx; tenth, first = s["pts"][9], s["pts"][0]
    SC = {"k3": m + 3 * T.std(1), "p999": np.quantile(T, .999, axis=1)}; rows = []
    for arm, sc in SC.items():
        k50 = selc(L, sc, 50)
        if len(k50) < 20: continue
        ent = [list(Lj[j]) for j in np.array(k50[:20])[T38]]
        E = [[i for i in e if not s["late"][i]] for e in ent]; S = [[i for i in e if s["late"][i]] for e in ent]
        Ea = np.array([s["act"][e].sum() for e in E]); lateX = np.stack([X0[sl].sum(0) if sl else np.zeros(X0.shape[1]) for sl in S])
        hit = (Ea[:, None] + lateX) > tau; dead = hit.mean(1) < EPS
        cache = {}
        def cfg(i):
            key = (tuple(E[i]), len(S[i]))
            if key not in cache: cache[key] = configs(S[i], E[i], s, tau, X0)
            return cache[key]
        plans = {"none": [list(S[i]) for i in range(20)]}
        # dead_same
        ps = [list(S[i]) for i in range(20)]
        for i in np.where(dead)[0]:
            c = cfg(i)
            if c is None or not len(c[0]): continue
            ps[i] = list(c[0][np.argmax(((Ea[i] + c[1]) > tau).mean(1))])
        plans["dead_same"] = ps
        for name, swap in (("dead_div", dead), ("all_div", dead | ((np.arange(20) >= 3) & (np.arange(20) < 12)))):
            ps = [list(S[i]) for i in range(20)]; cov = np.zeros(X0.shape[1], bool)
            for i in range(20):
                if not swap[i]: cov |= hit[i]
            for i in np.where(swap)[0]:
                c = cfg(i)
                if c is None or not len(c[0]): cov |= hit[i]; continue
                h = (Ea[i] + c[1]) > tau; gain = (h & ~cov).sum(1) + 1e-3 * h.mean(1)
                b = int(np.argmax(gain)); ps[i] = list(c[0][b]); cov |= h[b]
            plans[name] = ps
        for pn, ps in plans.items():
            nE = [E[i] + ps[i] for i in range(20)]; a = np.array([s["act"][e].sum() for e in nE]); pr = prize(a, s["pts"], s["pay"])
            rk = np.searchsorted(-s["pts"], -a - .005, side="right")
            r = dict(yr=s["yr"], date=s["date"], cid=s["cid"], n=len(s["pts"]), seed=seed, arm=arm, plan=pn, ndead=int(dead.sum()), nswap=int(sum(ps[i] != S[i] for i in range(20))),
                     uniq=len({tuple(sorted(e)) for e in nE}), best=float(a.max()), gap10=float(a.max() - tenth), prize=float(pr.sum()), top10=int((rk < 10).sum()),
                     top100=int((rk < 100).sum()), top1000=int((rk < 1000).sum()), mp=float(1 - rk.mean() / len(s["pts"])))
            for dn in (1, 2):
                Xd = s["D"][dn]; tot = np.stack([Ea[i] + (Xd[ps[i]].sum(0) if ps[i] else np.zeros(Xd.shape[1])) for i in range(20)])
                r[f"pa10_d{dn}"] = float((tot > tenth).any(0).mean()); r[f"pa1_d{dn}"] = float((tot > first).any(0).mean()); r[f"pe10_d{dn}"] = float((tot > tenth).mean())
            rows.append(r)
    print(s["cid"], seed, flush=True); return rows
if __name__ == "__main__":
    files = sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))
    if not os.path.exists("/home/user/q427_ratio.pkl"):
        rr = []
        for f in files:
            s = prep(f)
            if s is None: continue
            g = f"{T375}/pools/genlab_{s['cid']}_7_400_avg.pkl"
            if not os.path.exists(g): continue
            pos_ = {k: j for j, k in enumerate(s["keys"])}; Lj = np.array([[pos_[i] for i in c] for c in pickle.load(open(g, "rb"))["cands"]])
            rr.append((s["yr"], s["pts"][9] / s["D"][0][Lj].sum(1).mean(1).max(), s["late"].mean()))
        pickle.dump(rr, open("/home/user/q427_ratio.pkl", "wb"))
    rr = pickle.load(open("/home/user/q427_ratio.pkl", "rb")); med = {y: np.median([r[1] for r in rr if r[0] == y]) for y in ("2024", "2025")}
    ratio = {"2024": med["2025"], "2025": med["2024"]}; print("ratio (10th / pool max mean) by year", med, "late share", np.mean([r[2] for r in rr]), flush=True)
    jobs = [(f, sd, ratio) for f in files for sd in (7, 11)]; rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, jobs): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/q427.pkl")); print("rows", len(rows))

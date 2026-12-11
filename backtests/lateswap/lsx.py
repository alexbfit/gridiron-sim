"""LSX (12/11): late swap conditioned on the real early (1 PM) scores, Alex idea 4 (coordinator list 12/11).
Real 2024-25 Sunday mains (t375 labs, 29-31 slates), pool seeds 7/11, entries = t3x4+8 of k3 (selc 35% cap), live rule.
At 4 PM the early games are final (real actuals). Late players re-optimised (salary/DK positions kept) on ONE draw set (opt set),
graded on real actuals (biggest $3 20-max PA board + the Milly board) and on the two other draw sets.
Targets: tau10 = ratio10 x pool max mean, tau1 = ratio1 x pool max mean (ratios from the OTHER year: real 10th / top-1% cut).
Arms:
  none       no swap
  cond_all   every entry: late config maximising P(early_actual + late > tau10)   (leaders protect, busts chase)
  alive      only entries ranked top 5 by P(beat tau10 | early): same objective; rest unchanged
  bust       only entries in the bottom half by early actual points: same objective (ceiling chase); rest unchanged
  split      alive top 5 -> maximise P(> tau1) (protect a top-1% finish); bottom half -> P(> tau10) (ceiling); middle unchanged
  meanfix    every entry: late config maximising the conditional mean (control: does re-opt itself cost points?)"""
import os, sys, glob, gzip, json, pickle, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
LB = "/home/user/sslb"; T375 = "/mnt/project-files/research/t375"
d = pd.read_csv(f"{LB}/contests_index.csv", dtype={"contest_id": str})
G = pd.read_csv("/tmp/games.csv"); N = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(t, t)
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def board(cid):
    f = f"{LB}/leaderboards/nfl/contest_{cid}.json.gz"
    if not os.path.exists(f): return None
    b = gzip.open(f).read()
    if b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
    L = json.loads(b)["lineups"]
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
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if b is not None and len(b[0]) >= 100], key=lambda b: -len(b[0]))
    mil = board(cid)
    if mil is None: return None
    P = lab["P"]; keys = list(P); z = np.load(f"{T375}/draws/draws_{cid}.npz"); assert list(z["ids"]) == keys
    day = str(lab["date"])[:10]; gd = G[G.gameday == day]; late_g = {frozenset((N(r.home_team), N(r.away_team))) for r in gd.itertuples() if r.gametime >= "16:00"}
    late = np.array([frozenset(N(t) for t in P[k]["game"].split("_")) in late_g for k in keys])
    ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    X0 = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])
    D = [x * (ppm / np.maximum(x.mean(1), 1e-6))[:, None] for x in (X0, z["ss2"].T.astype(np.float32), z["ss3"].T.astype(np.float32))]
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    return dict(cid=cid, yr=str(lab["date"])[:4], date=day, P=P, keys=keys, late=late, D=D, act=act,
                pa=bds[0] if bds else None, mil=mil, pos=[P[k]["pos"] for k in keys], sal=np.array([P[k]["salary"] for k in keys], float))
def configs(S, E, s, X):
    k = len(S); late_ids = np.where(s["late"])[0]
    if k == 0: return None
    size = {1: 45, 2: 40, 3: 30, 4: 22, 5: 16}.get(k, 13)
    mu = X[late_ids].mean(1); p99 = np.quantile(X[late_ids], .99, axis=1)
    C = list(late_ids[np.argsort(-p99)[:size]]) + list(late_ids[np.argsort(-mu)[:size // 2]]); C = list(dict.fromkeys(C + list(S)))
    epos = [s["pos"][i] for i in E]; esal = s["sal"][E].sum(); out = []
    for cb in itertools.combinations(C, k):
        if esal + s["sal"][list(cb)].sum() > 50000: continue
        if valid(epos + [s["pos"][i] for i in cb]): out.append(cb)
    if not out: return None
    cb = np.array(out); return cb, X[cb].sum(1)
def grade(a, bd):
    pts, pay = bd; n = len(pts); rk = np.searchsorted(-pts, -a - .005, side="right")
    return dict(best=float(a.max()), gap10=float(a.max() - pts[9]), prize=float(prize(a, pts, pay).sum()), top10=int((rk < 10).sum()),
                t01=int((rk < max(1, n // 1000)).sum()), t1=int((rk < n // 100).sum()), mp=float(1 - rk.mean() / n))
def job(args):
    f, seed, ratio = args; s = prep(f)
    if s is None: return []
    g = f"{T375}/pools/genlab_{s['cid']}_{seed}_400_avg.pkl"
    if not os.path.exists(g): return []
    pos_ = {k: j for j, k in enumerate(s["keys"])}; L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
    rows = []
    # entries are built once on d0 (as live: one 10k-ish matrix pre-lock)
    T = s["D"][0][Lj].sum(1); m = T.mean(1); mx = m.max(); k50 = selc(L, m + 3 * T.std(1), 50)
    if len(k50) < 20: return []
    ent = [list(Lj[j]) for j in np.array(k50[:20])[T38]]
    E = [[i for i in e if not s["late"][i]] for e in ent]; S = [[i for i in e if s["late"][i]] for e in ent]
    Ea = np.array([s["act"][e].sum() for e in E]); tau10 = ratio[s["yr"]][0] * mx; tau1 = ratio[s["yr"]][1] * mx
    for o in (0, 1, 2):          # optimiser draw set; the other two grade the model view
        X = s["D"][o]; cache = {}
        def cfg(i):
            key = (tuple(E[i]), len(S[i]))
            if key not in cache: cache[key] = configs(S[i], E[i], s, X)
            return cache[key]
        lateX = np.stack([X[sl].sum(0) if sl else np.zeros(X.shape[1], np.float32) for sl in S])
        pal = ((Ea[:, None] + lateX) > tau10).mean(1)
        alive = np.zeros(20, bool); alive[np.argsort(-pal, kind="stable")[:5]] = True; alive &= pal > 0
        bust = Ea <= np.median(Ea)
        def best(i, obj, tau=None):
            c = cfg(i)
            if c is None: return list(S[i])
            v = (Ea[i] + c[1]) > tau if obj == "p" else c[1]
            sc = v.mean(1) + (1e-6 * c[1].mean(1) if obj == "p" else 0)
            return list(c[0][int(np.argmax(sc))])
        plans = {"none": [list(x) for x in S]}
        plans["cond_all"] = [best(i, "p", tau10) for i in range(20)]
        plans["alive"] = [best(i, "p", tau10) if alive[i] else list(S[i]) for i in range(20)]
        plans["bust"] = [best(i, "p", tau10) if bust[i] else list(S[i]) for i in range(20)]
        plans["split"] = [best(i, "p", tau1) if alive[i] else (best(i, "p", tau10) if bust[i] else list(S[i])) for i in range(20)]
        plans["meanfix"] = [best(i, "m") for i in range(20)]
        for pn, ps in plans.items():
            nE = [E[i] + ps[i] for i in range(20)]; a = np.array([s["act"][e].sum() for e in nE])
            r = dict(yr=s["yr"], date=s["date"], cid=s["cid"], seed=seed, opt=o, plan=pn, nswap=int(sum(sorted(ps[i]) != sorted(S[i]) for i in range(20))),
                     nalive=int(alive.sum()), ea_sd=float(Ea.std()), latesh=float(np.mean([len(x) for x in S]) / 9))
            r.update({f"m_{k}": v for k, v in grade(a, s["mil"]).items()})
            if s["pa"] is not None: r.update({f"p_{k}": v for k, v in grade(a, s["pa"]).items()})
            for dn in {0, 1, 2} - {o}:
                Xd = s["D"][dn]; tot = np.stack([Ea[i] + (Xd[ps[i]].sum(0) if ps[i] else np.zeros(Xd.shape[1], np.float32)) for i in range(20)])
                r[f"pa10_d{dn}"] = float((tot > s["mil"][0][9]).any(0).mean()); r[f"pt01_d{dn}"] = float((tot > s["mil"][0][len(s['mil'][0]) // 1000]).any(0).mean())
            r["pa10_oos"] = np.mean([r[k] for k in r if k.startswith("pa10_d")]); r["pt01_oos"] = np.mean([r[k] for k in r if k.startswith("pt01_d")])
            rows.append(r)
    print(s["cid"], seed, flush=True); return rows
if __name__ == "__main__":
    files = sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))
    rp = "/home/user/lsx/ratio.pkl"
    if not os.path.exists(rp):
        rr = []
        for f in files:
            s = prep(f)
            if s is None: continue
            g = f"{T375}/pools/genlab_{s['cid']}_7_400_avg.pkl"
            if not os.path.exists(g): continue
            pos_ = {k: j for j, k in enumerate(s["keys"])}; Lj = np.array([[pos_[i] for i in c] for c in pickle.load(open(g, "rb"))["cands"]])
            mx = s["D"][0][Lj].sum(1).mean(1).max(); pts = s["mil"][0]
            rr.append((s["yr"], pts[9] / mx, pts[len(pts) // 100] / mx, s["late"].mean()))
        pickle.dump(rr, open(rp, "wb"))
    rr = pickle.load(open(rp, "rb")); med = {y: (np.median([r[1] for r in rr if r[0] == y]), np.median([r[2] for r in rr if r[0] == y])) for y in ("2024", "2025")}
    ratio = {"2024": med["2025"], "2025": med["2024"]}; print("ratios", med, "late share", np.mean([r[3] for r in rr]), flush=True)
    jobs = [(f, sd, ratio) for f in files for sd in (7, 11)]; rows = []
    with Pool(int(os.environ.get("NP", 4))) as p:
        for r in p.imap_unordered(job, jobs): rows += r
    pd.DataFrame(rows).to_pickle(os.environ.get("OUT", "/home/user/lsx/lsx.pkl")); print("rows", len(rows))

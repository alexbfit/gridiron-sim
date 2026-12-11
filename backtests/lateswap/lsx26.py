"""LSX 2026 arm: wk 3-13 live props pipeline (f100 means, live 400 pools per as-of 10k sim seed s7/s11/s13).
Pool seed s is built on sim seed s; entries t3x4+8 of k3 (35% cap) on matrix s; late swap optimised on matrix s (as live: one matrix);
model view graded on the other two sim seeds. Real boards: the week's Milly field (field_<cid>.pkl pts) + biggest $3 20-max PA.
tau ratios: median over the OTHER 2026 weeks (leave-one-week-out)."""
import os, sys, gzip, json, pickle, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/lsx"); from lsx import board, grade, selc, valid, T38
import itertools
G = pd.read_csv("/tmp/games.csv"); N = lambda t: {"LA": "LAR", "JAC": "JAX", "WSH": "WAS"}.get(t, t)
WK = pd.read_csv("/home/user/lsx/wk26.csv", dtype={"milly": str, "pa": str}); RS = "/home/user/rs"; G26 = "/home/user/g26"
SEEDS = (("s7", ""), ("s11", "_s11"), ("s13", "_s13"))
def load(W):
    pool = {str(k): v for k, v in pickle.load(open(f"{G26}/pool_{W}_7.pkl", "rb"))["players"].items()}
    mats = []
    for sd, suf in SEEDS:
        z = json.loads(gzip.decompress(open(f"{RS}/live10k_asof{suf}_c/sim_DK-2026-{W:02d}-main.json.gz", "rb").read()))
        mats.append({str(p): np.asarray(s, np.float32) for p, s in zip(z["players"], z["scores"])})
    keys = [k for k in pool if all(k in m for m in mats)]
    D = []
    for m in mats:
        X = np.stack([m[k] for k in keys]); mu = X.mean(1)
        pr = np.array([float(pool[k]["props"]) if pool[k].get("props") not in (None, "", 0) and pool[k].get("props") == pool[k].get("props") else np.nan for k in keys])
        tgt = np.where(np.isnan(pr), mu, pr); D.append(X * (tgt / np.maximum(mu, .1))[:, None])
    row = WK[WK.W == W].iloc[0]; day = row.day; gd = G[(G.gameday == day)]
    late_g = {frozenset((N(r.home_team), N(r.away_team))) for r in gd.itertuples() if r.gametime >= "16:00"}
    late = np.array([frozenset(N(t) for t in pool[k]["game"].split("_")[2:]) in late_g for k in keys])
    mf = pickle.load(open(f"{G26}/field_{row.milly}.pkl", "rb")); mpts = np.sort(np.asarray(mf["pts"], float))[::-1]
    mb = board(row.milly); mil = mb if mb is not None else (mpts, np.zeros(len(mpts)))
    pa = board(row.pa) if isinstance(row.pa, str) else None
    act = np.array([float(pool[k].get("act") or 0) for k in keys])
    return dict(W=W, keys=keys, D=D, late=late, act=act, mil=mil, pa=pa, pos=[pool[k]["pos"] for k in keys],
                sal=np.array([pool[k]["salary"] for k in keys], float), date=day)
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
def run(s, ratio):
    rows = []; pos_ = {k: j for j, k in enumerate(s["keys"])}
    for si, (sd, _) in enumerate(SEEDS):
        g = f"{G26}/lab26_{sd}/gen/lab/genlab_{s['W']}_7_400_f100_live.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"] if all(i in pos_ for i in c)]; Lj = np.array([[pos_[i] for i in c] for c in L])
        X = s["D"][si]; T = X[Lj].sum(1); m = T.mean(1); mx = m.max(); k50 = selc(L, m + 3 * T.std(1), 50)
        if len(k50) < 20: continue
        ent = [list(Lj[j]) for j in np.array(k50[:20])[T38]]
        E = [[i for i in e if not s["late"][i]] for e in ent]; S = [[i for i in e if s["late"][i]] for e in ent]
        Ea = np.array([s["act"][e].sum() for e in E]); tau10 = ratio[0] * mx; tau1 = ratio[1] * mx
        cache = {}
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
            sc = (((Ea[i] + c[1]) > tau).mean(1) + 1e-6 * c[1].mean(1)) if obj == "p" else c[1].mean(1)
            return list(c[0][int(np.argmax(sc))])
        plans = {"none": [list(x) for x in S], "cond_all": [best(i, "p", tau10) for i in range(20)]}
        plans["alive"] = [best(i, "p", tau10) if alive[i] else list(S[i]) for i in range(20)]
        plans["bust"] = [best(i, "p", tau10) if bust[i] else list(S[i]) for i in range(20)]
        plans["split"] = [best(i, "p", tau1) if alive[i] else (best(i, "p", tau10) if bust[i] else list(S[i])) for i in range(20)]
        plans["meanfix"] = [best(i, "m") for i in range(20)]
        for pn, ps in plans.items():
            nE = [E[i] + ps[i] for i in range(20)]; a = np.array([s["act"][e].sum() for e in nE])
            r = dict(yr="2026", date=s["date"], cid=str(s["W"]), seed=sd, opt=si, plan=pn, nswap=int(sum(sorted(ps[i]) != sorted(S[i]) for i in range(20))),
                     nalive=int(alive.sum()), latesh=float(np.mean([len(x) for x in S]) / 9))
            r.update({f"m_{k}": v for k, v in grade(a, s["mil"]).items()})
            if s["pa"] is not None: r.update({f"p_{k}": v for k, v in grade(a, s["pa"]).items()})
            pts = s["mil"][0]
            for dn in {0, 1, 2} - {si}:
                Xd = s["D"][dn]; tot = np.stack([Ea[i] + (Xd[ps[i]].sum(0) if ps[i] else np.zeros(Xd.shape[1], np.float32)) for i in range(20)])
                r[f"pa10_d{dn}"] = float((tot > pts[9]).any(0).mean()); r[f"pt01_d{dn}"] = float((tot > pts[len(pts) // 1000]).any(0).mean())
            r["pa10_oos"] = np.mean([r[k] for k in r if k.startswith("pa10_d")]); r["pt01_oos"] = np.mean([r[k] for k in r if k.startswith("pt01_d")])
            rows.append(r)
    return rows
if __name__ == "__main__":
    S = {}; rr = {}
    for W in WK.W:
        s = load(W); S[W] = s; pos_ = {k: j for j, k in enumerate(s["keys"])}
        L = [c for c in pickle.load(open(f"{G26}/lab26_s7/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"] if all(i in pos_ for i in c)]
        Lj = np.array([[pos_[i] for i in c] for c in L]); mx = s["D"][0][Lj].sum(1).mean(1).max(); pts = s["mil"][0]
        rr[W] = (pts[9] / mx, pts[len(pts) // 100] / mx); print(W, "late share", round(s["late"].mean(), 3), "ratios", rr[W], "pa", s["pa"] is not None, flush=True)
    rows = []
    for W, s in S.items():
        ratio = tuple(np.median([rr[w][j] for w in rr if w != W]) for j in (0, 1)); rows += run(s, ratio); print("done", W, flush=True)
    pd.DataFrame(rows).to_pickle("/home/user/lsx/lsx26.pkl"); print("rows", len(rows))

"""GS1 (Alex 12/11 "yes, at full power", coordinator idea 1+5): game-script picker. Split the sim draws into scenarios and enter the best
lineups for each scenario, entries sized by scenario frequency, instead of the top 20 by k3.
Scenario labels per draw: G = game with the highest z-scored total DK points (shootout), GT = that game x which side of it ran hotter,
T = team with the highest z-scored team DK total. Within a scenario rank lineups by conditional mean (cm) or conditional mean + 1 sd (c1).
Allocation: 20 entries by largest remainder of scenario share (distinct lineups). eqT = one lineup each for the 20 most frequent T scenarios.
Reference: base = live t3x4+8 on k3 (kept-50, 35% cap); d20 = distinct top 20 of kept-50.
Pools: single (each of 3 seeds) and union of the 3. 2024-25: 32 Millys, genlab avg 400 seeds 11/13/17, 'avg' 2k draws. 2026: wk 3-13 f100
live 400 at sims s7/s11/s13 (10k draws each; union ranked on each sim's own draws). Metrics as DD1: real Milly top-0.1% / top-1% counts,
$ on the 277K PA ladder by field fraction. Fit = 2024 (choose variant), hold = 2025 and 2026."""
import os, sys, glob, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
zt = np.load("/home/user/lb/pa/contest_171511360.npz"); o = np.argsort(-zt["pts"]); TPAY = zt["pay"][o].astype(float); TN = len(TPAY)
def money(x, fp): fr = 1 - np.searchsorted(fp, x, side="right") / len(fp); return TPAY[np.minimum((fr * TN).astype(int), TN - 1)]
def score(e, av, fp):
    N = len(fp); t01, t1 = fp[::-1][max(int(N * .001) - 1, 0)], fp[::-1][int(N * .01) - 1]; x = av[e]; m = money(x, fp)
    return dict(top01=int((x >= t01).sum()), top1=int((x >= t1).sum()), usd=float(m.sum()), maxusd=float(m.max()))
def zsum(M, Pl, key):
    g = {}
    for i, x in M.items(): g.setdefault(Pl[i][key], []).append(x)
    names = sorted(g); S = np.stack([np.sum(g[n], 0) for n in names]); Z = (S - S.mean(1, keepdims=True)) / np.maximum(S.std(1, keepdims=True), 1e-9)
    return names, Z
def alloc(lab, n=20):
    s, c = np.unique(lab, return_counts=True); q = c / c.sum() * n; k = np.floor(q).astype(int); r = n - k.sum()
    for j in np.argsort(-(q - k))[:r]: k[j] += 1
    return [(s[j], k[j]) for j in np.argsort(-c) if k[j] > 0]
def pick(T, lab, plan, mode):
    out = []
    for s, k in plan:
        m = lab == s; sc = T[m].mean(0) + (T[m].std(0) if mode == "c1" else 0)
        for j in np.argsort(-sc):
            if j not in out: out.append(int(j)); k -= 1
            if k == 0: break
    return out
def arms(L, M, Pl):
    T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50)
    out = {"base": [kk[0]] * 4 + [kk[1]] * 4 + [kk[2]] * 4 + list(kk[3:11]), "d20": list(kk[:20])}
    gn, GZ = zsum(M, Pl, "game"); tn, TZ = zsum(M, Pl, "team")
    gl = GZ.argmax(0); team_g = {t: Pl[next(i for i in M if Pl[i]["team"] == t)]["game"] for t in tn}
    # side within the top game: which of its two teams had the higher z
    tz = {t: TZ[j] for j, t in enumerate(tn)}; side = np.zeros(len(gl), int)
    for gi, g in enumerate(gn):
        ts = sorted(t for t in tn if team_g[t] == g)
        if len(ts) == 2: w = gl == gi; side[w] = (tz[ts[1]][w] > tz[ts[0]][w]).astype(int)
    labs = {"G": gl, "GT": gl * 2 + side, "T": TZ.argmax(0)}
    for nm, lab in labs.items():
        for mode in ("cm", "c1"): out[f"{nm}_{mode}"] = pick(T, lab, alloc(lab), mode)
    b12 = out["base"][:12]
    for nm in ("G", "GT"):
        lab = labs[nm]; pl8 = alloc(lab, 8); e = list(b12); 
        for sc_, k in pl8:
            m = lab == sc_; cs = T[m].mean(0)
            for j in np.argsort(-cs):
                if j not in e: e.append(int(j)); k -= 1
                if k == 0: break
        out[f"b12{nm}"] = e
    s, c = np.unique(labs["T"], return_counts=True); top = s[np.argsort(-c)][:20]
    for mode in ("cm", "c1"): out[f"eqT_{mode}"] = pick(T, labs["T"], [(x, 1) for x in top], mode)
    return out
rows = []; GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"
def run(tag, L, M, Pl, av_fn, fp, meta):
    av = np.array([av_fn(c) for c in L])
    for a, e in arms(L, M, Pl).items(): rows.append(dict(**meta, pool=tag, arm=a, **score(np.asarray(e), av, fp)))
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); Pl = l["P"]; fp = np.sort(np.asarray(l["pts"]))
    M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}; afn = lambda c: sum(Pl[i]["act"] or 0 for i in c)
    ps = [f"{GL}/genlab_{cid}_{s}_400_avg.pkl" for s in (11, 13, 17)]
    if not all(os.path.exists(p) for p in ps): continue
    C = [[tuple(sorted(c)) for c in pickle.load(open(p, "rb"))["cands"]] for p in ps]; meta = dict(yr=str(l["date"])[:4], sl=cid)
    for s, L in zip((11, 13, 17), C): run("single", L, M, Pl, afn, fp, dict(meta, sd=s))
    run("union", list(dict.fromkeys(C[0] + C[1] + C[2])), M, Pl, afn, fp, dict(meta, sd=0))
    print(cid, flush=True)
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); fp = np.sort(z["pts"]); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
    pools = {sd: [tuple(sorted(c)) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]] for sd in ("s7", "s11", "s13")}
    U = list(dict.fromkeys(pools["s7"] + pools["s11"] + pools["s13"]))
    for sd in pools:
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: np.asarray(l["X"][i]["f100"], float) for i in l["X"]}; Pl = l["P"]
        afn = lambda c: sum(ra.get(i, Pl[i]["act"] or 0) for i in c); meta = dict(yr="2026", sl=str(W), sd=sd)
        run("single", [c for c in pools[sd] if all(i in M for i in c)], M, Pl, afn, fp, meta)
        run("union", [c for c in U if all(i in M for i in c)], M, Pl, afn, fp, meta)
    print(W, flush=True)
D = pd.DataFrame(rows); D.to_pickle("/home/user/dd/gs1b.pkl")
G = D.groupby(["pool", "arm", "yr"])[["top01", "top1", "usd"]].mean().unstack().round(3); print(G.to_string())
for pool in ("single", "union"):
    P = D[D.pool == pool].groupby(["yr", "sl", "arm"]).usd.mean().unstack(); Q = D[D.pool == pool].groupby(["yr", "sl", "arm"]).top01.mean().unstack()
    for a in P.columns:
        if a == "base": continue
        for yr in ("2024", "2025", "2026"):
            d = (P[a] - P["base"]).loc[yr]; q = (Q[a] - Q["base"]).loc[yr]
            print(pool, a, yr, f"$ {d.mean():+.1f} (t {d.mean() / max(d.std(ddof=1), 1e-9) * np.sqrt(len(d)):.1f}, w/o best {d.drop(d.idxmax()).mean():+.1f}) top01 {q.mean():+.3f}")

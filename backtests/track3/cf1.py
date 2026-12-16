"""CF1 (Q650): fill-ins around real winning cores. 2026 wk 3-13 real main Millys, top 10 lineups. Core = QB + his same-team WR/TE.
Our pools: lab26 f100 live 400 at sims s7/s11/s13 (pool = union of the 3). For each top-10 lineup whose core appears in our pool:
each winner fill-in (non-core, non-DST skill player) is ranked within same position and salary band (+-$500) among slate players by
our mean, our P(value boom) (share of draws >= max(15, 4 x sal/1000)), and SS proj own; plus: was it in any pool lineup WITH that core,
and in any pool lineup at all. Percentile 1 = best in band."""
import os, sys, gzip, csv, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
rows, cores = [], []
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dkid.get((p["name"], p["team"])) for p in z["pl"]]
    own = {ids[k]: p["proj_own_mme"] for k, p in enumerate(z["pl"]) if ids[k]}
    labs = [pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")) for sd in ("s7", "s11", "s13")]; P = labs[0]["P"]
    pool = set()
    for sd in ("s7", "s11", "s13"): pool |= {tuple(sorted(c)) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]}
    inpool = {i for c in pool for i in c}
    st = {}
    for i, v in P.items():
        if v["pos"] not in ("RB", "WR", "TE") or i not in labs[0]["X"]: continue
        X = [np.asarray(l["X"][i]["f100"], float) for l in labs]; t = max(15, 4 * v["salary"] / 1000)
        st[i] = dict(pos=v["pos"], sal=v["salary"], team=v["team"], mean=float(np.mean([x.mean() for x in X])), pb=float(np.mean([(x >= t).mean() for x in X])), own=float(own.get(i) or 0))
    order = np.argsort(-np.asarray(z["pts"]))[:10]
    for rk, k in enumerate(order):
        L = [ids[int(u)] for u in z["P"][k]]
        if None in L or any(i not in P for i in L): continue
        qb = [i for i in L if P[i]["pos"] == "QB"][0]; tm = P[qb]["team"]
        core = frozenset([qb] + [i for i in L if P[i]["pos"] in ("WR", "TE") and P[i]["team"] == tm])
        withc = [c for c in pool if core <= set(c)]; held = len(withc) > 0
        fill = set(L) - core; ov = max((len(fill & set(c)) for c in withc), default=-1)
        cores.append(dict(W=W, rank=rk + 1, core_n=len(core), held=held, n_with=len(withc), nfill=len(fill), max_ov=ov, exact=frozenset(L) in {frozenset(c) for c in pool}))
        if not held: continue
        pw = {i for c in withc for i in c}
        for f in L:
            if f in core or f not in st: continue
            s = st[f]; band = [j for j, v in st.items() if v["pos"] == s["pos"] and abs(v["sal"] - s["sal"]) <= 500]
            def pct(key, hi=True): vals = np.array([st[j][key] for j in band]); return float(((vals > s[key]) if hi else (vals < s[key])).mean())
            rows.append(dict(W=W, rank=rk + 1, pos=s["pos"], sal=s["sal"], act=float(z["pl"][ids.index(f)]["actual"]) if f in ids else np.nan, nband=len(band),
                             mean_pct=pct("mean"), pb_pct=pct("pb"), own_pct=pct("own"), mean=s["mean"], pb=s["pb"], own=s["own"],
                             with_core=f in pw, in_pool=f in inpool, cheap=s["sal"] <= 7000))
    print(W, flush=True)
C = pd.DataFrame(cores); R = pd.DataFrame(rows); R.to_pickle("/home/user/dd/cf1.pkl"); C.to_pickle("/home/user/dd/cf1_cores.pkl")
print("top-10 lineups", len(C), "core held", int(C.held.sum()), "avg pool lineups with core", round(C[C.held].n_with.mean(), 1))
H = C[C.held]; print("fill-ins per winner", H.nfill.mean().round(2), "best pool overlap given core", H.max_ov.mean().round(2), "dist", H.max_ov.value_counts().sort_index().to_dict(), "exact winner in pool", int(C.exact.sum()))
print("winner fill-ins on held cores", len(R)); print(R.groupby("cheap")[["mean_pct", "pb_pct", "own_pct", "with_core", "in_pool"]].mean().round(3).to_string())
print(R.groupby("pos")[["mean_pct", "pb_pct", "own_pct", "with_core", "in_pool"]].mean().round(3).to_string())
print("pct = share of same-band players rated ABOVE the winner's fill-in (0 = our top pick, .5 = middle)")

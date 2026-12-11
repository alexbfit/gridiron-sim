"""DD1 (Alex 12/11): put part of the 20 PA entries into the least-duplicated strong lineups. Split, not re-rank.
Base = live t3x4+8 from the k3 order (kept-50, 35% cap): slots [a x4, b x4, c x4, d..k]. Arm n_std+n_low: keep the first n_std base
slots, then fill 20 - n_std with distinct lineups from the k3 top K (100 / 200) not already entered, lowest estimated copies first.
Copies estimate = sum of log projected ownership (classic field ~independent picks, so expected copies ~ N * prod own).
Alex's clarification (12/11 16:21Z): ceiling first, then dupes within the high-ceiling set, then sweep the mix ratio. k3 (mean + 3 sd) is the
ceiling score, so low<ns>_<K> = ceiling top K, lowest copies first; ns sweeps 18/15/10/5/0 standard slots. Blend arms bl<l>: the whole t3x4+8
built on z(k3) - l * z(log-own copies estimate), l .25/.5/1.
Controls: same split filled by the next k3 lineups ("nx") or random top-K ("rnd", 5 draws); oracle filled by REAL Milly copies ("orc").
Pools: 2024-25 genlab avg 400 seeds 11/13/17 (32 Millys); 2026 wk 3-13 f100 live 400 at sims s7/s11/s13 (real Millys).
Metrics: entries >= real Milly top-0.1% / top-1%, and $ on a template PA ladder (the 277K $700K PA, paid by field-rank fraction)."""
import os, sys, glob, gzip, csv, pickle, numpy as np, pandas as pd
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
zt = np.load("/home/user/lb/pa/contest_171511360.npz"); o = np.argsort(-zt["pts"]); TPAY = zt["pay"][o].astype(float); TN = len(TPAY)
def money(x, fp):   # fp sorted ascending real Milly points
    fr = 1 - np.searchsorted(fp, x, side="right") / len(fp); k = np.minimum((fr * TN).astype(int), TN - 1); return TPAY[k]
def base_seq(kk): return [kk[0]] * 4 + [kk[1]] * 4 + [kk[2]] * 4 + list(kk[3:11])
def arms(L, T, logown, rcop, rng):
    k3 = T.mean(0) + 3 * T.std(0); kk = select(L, k3, 50); seq = base_seq(kk); order = np.argsort(-k3); out = {"base": seq}
    for ns in (18, 15, 10, 5, 0):
        std = seq[:ns]; need = 20 - ns
        for K in (50, 100, 200):
            cand = [j for j in order[:K] if j not in std]
            out[f"low{ns}_{K}"] = std + sorted(cand, key=lambda j: logown[j])[:need]
            out[f"orc{ns}_{K}"] = std + sorted(cand, key=lambda j: (rcop[j], -k3[j]))[:need]
            for r in range(3): out[f"rnd{ns}_{K}_{r}"] = std + list(rng.choice(cand, need, replace=False))
        out[f"nx{ns}"] = std + [j for j in kk if j not in std][:need]
    zk = (k3 - k3.mean()) / k3.std(); zl = (logown - logown.mean()) / max(logown.std(), 1e-9)
    for lam in (.25, .5, 1.0): out[f"bl{lam}"] = base_seq(select(L, zk - lam * zl, 50))
    return out
def score(e, av, fp, cop, logown):
    N = len(fp); t01, t1 = fp[::-1][max(int(N * .001) - 1, 0)], fp[::-1][int(N * .01) - 1]; x = av[e]
    return dict(top01=int((x >= t01).sum()), top1=int((x >= t1).sum()), usd=float(money(x, fp).sum()), maxusd=float(money(x, fp).max()),
                rcop=float(np.mean([cop[j] for j in e])), lown=float(np.mean([logown[j] for j in e])))
rows = []; GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"; rng = np.random.default_rng(0)
def lo(P, c): return float(sum(np.log(max(float(P[i].get("own") or 0) if P[i].get("own") == P[i].get("own") else 0, .1) / 100) for i in c))
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); Pl = l["P"]; fp = np.sort(np.asarray(l["pts"]))
    z = ssload.field({r["contest_id"]: r for r in ssload.index()}[cid]); C = Counter(frozenset(int(u) for u in row) for row in z["P"])
    M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}
    for s in (11, 13, 17):
        p = f"{GL}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(p): continue
        L = [tuple(sorted(c)) for c in pickle.load(open(p, "rb"))["cands"]]; T = tot(L, M); av = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
        lg = np.array([lo(Pl, c) for c in L]); rc = np.array([C[frozenset(int(i) for i in c)] for c in L])
        for a, e in arms(L, T, lg, rc, rng).items(): rows.append(dict(yr=str(l["date"])[:4], sl=cid, sd=s, arm=a, **score(e, av, fp, rc, lg)))
    print(cid, flush=True)
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); fp = np.sort(z["pts"]); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ids = [dkid.get((p["name"], p["team"])) for p in z["pl"]]
    ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
    C = Counter(frozenset(ids[u] for u in row) for row in z["P"])
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: l["X"][i]["f100"] for i in l["X"]}; Pl = l["P"]
        L = [tuple(sorted(c)) for c in pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"]]
        T = tot(L, M); av = np.array([sum(ra.get(i, Pl[i]["act"] or 0) for i in c) for c in L])
        lg = np.array([lo(Pl, c) for c in L]); rc = np.array([C[frozenset(str(i) for i in c)] for c in L])
        for a, e in arms(L, T, lg, rc, rng).items(): rows.append(dict(yr="2026", sl=str(W), sd=sd, arm=a, **score(e, av, fp, rc, lg)))
    print(W, flush=True)
D = pd.DataFrame(rows); D["fam"] = D.arm.str.replace(r"_\d$", "", regex=True); D.to_pickle("/home/user/dd/dd1.pkl")
G = D.groupby(["yr", "sl", "sd", "fam"])[["top01", "top1", "usd", "maxusd", "rcop", "lown"]].mean().reset_index()
S = G.groupby(["fam", "yr"])[["top01", "top1", "usd", "rcop"]].mean().unstack().round(3); print(S.to_string())

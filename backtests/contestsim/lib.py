"""Contest-sim field calibration lab (12/18). 2026 wk3-13 real Milly fields scored in every as-of draw (q706 lab)."""
import os, sys, glob, json, gzip, pickle, numpy as np
RS = "/home/user/rs/backtests/packed/resim"; F26 = "/home/user/f26"; GL = "/home/user/lab"
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
KTH = {"first": 1, "t10": 10, "q999": .001, "q99": .01, "q90": .10}
_F = None

def fields():
    global _F
    if _F is None: _F = [pickle.load(open(f, "rb")) for f in sorted(glob.glob(f"{F26}/field_*.pkl"))]
    return _F

def kept(order, L, cap_n=50, cap=.35, mu=3):
    capn = int(np.ceil(cap * cap_n)); used, R, sets = {}, [], []
    for j in order:
        s = set(L[j])
        if any(used.get(i, 0) >= capn for i in L[j]) or any(len(s - t) < mu for t in sets): continue
        R.append(j); sets.append(s)
        for i in L[j]: used[i] = used.get(i, 0) + 1
        if len(R) == cap_n: break
    return R

def load(W, sd):
    suf = "" if sd == 7 else f"_s{sd}"
    pool = {str(k): v for k, v in pickle.load(open(f"{F26}/pool/pool_{W}_7.pkl", "rb"))["players"].items()}
    keyset = {(v["name"], v["team"]) for v in pool.values()}
    best, fl = -1, None
    for z in fields():
        ov = len(keyset & {(p["name"], p["team"]) for p in z["pl"]})
        if ov > best or (ov == best and z["entries"] > fl["entries"]): best, fl = ov, z
    z = json.loads(gzip.decompress(open(f"{RS}/live10k_asof{suf}_c/sim_DK-2026-{W:02d}-main.json.gz", "rb").read()))
    X = {}
    for p, s in zip(z["players"], z["scores"]):
        p = str(p)
        if p not in pool: continue
        x = np.asarray(s, np.float32); m = float(x.mean()); pr = pool[p].get("props")
        if pr not in (None, "", 0) and pr == pr and m > .1: x = x * np.float32(float(pr) / m)
        X[p] = x
    D = len(next(iter(X.values())))
    col = lambda i: X[i] if i in X else np.full(D, float(pool[i].get("proj") or 0), np.float32)
    byk = {(v["name"], v["team"]): k for k, v in pool.items()}
    Xf = np.zeros((len(fl["pl"]), D), np.float32)
    for j, p in enumerate(fl["pl"]):
        k = byk.get((p["name"], p["team"]))
        if k is not None: Xf[j] = col(k)
        else: Xf[j] = float(p.get("proj") or 0) if p.get("proj") == p.get("proj") else 0.0
    return dict(W=W, sd=sd, pool=pool, fl=fl, X=X, D=D, col=col, byk=byk, Xf=Xf)

def lines(Xp, P, n_entries, nkeep=50000, chunk=250):
    """Per-draw score lines of a field. Xp: players x D, P: rows x 9 (dups included). Lines: 1st, 10th, top .1%, 1%, 10%
    for a contest of len(P) rows (ranks scaled to the rows)."""
    n = len(P); D = Xp.shape[1]
    mf = Xp.mean(1)[P].sum(1); sf = np.sqrt(Xp.var(1)[P].sum(1))
    ks = {a: (int(k) if k >= 1 else max(int(round(k * n)), 1)) for a, k in KTH.items()}
    out = {a: np.empty(D, np.float32) for a in ks}
    top = np.argsort(-(mf + 2.5 * sf))[:nkeep]; Pk = P[top]
    kk = sorted({v - 1 for a, v in ks.items() if a != "q90"})
    # q90 line needs a wide slice; take a random 20k sample of rows instead
    rs = np.random.default_rng(0).choice(n, min(n, 20000), replace=False); Ps = P[rs]; k90 = max(int(.10 * len(Ps)) - 1, 0)
    for a in range(0, D, chunk):
        Xc = Xp[:, a:a + chunk]
        S = Xc[Pk].sum(1); S = -np.partition(-S, kk, axis=0)
        for nm, v in ks.items():
            if nm != "q90": out[nm][a:a + chunk] = S[v - 1]
        S2 = Xc[Ps].sum(1); out["q90"][a:a + chunk] = -np.partition(-S2, k90, axis=0)[k90]
    st = dict(mean=float(mf.mean()), m90=float(np.quantile(mf, .9)), m99=float(np.quantile(mf, .99)), sd=float(sf.mean()),
              uniq=float(len(np.unique(np.sort(P, 1), axis=0)) / n))
    return out, st

def entered(d, sd):
    g = pickle.load(open(f"{GL}/lab26_s{sd}/gen/lab/genlab_{d['W']}_7_400_f100_live.pkl", "rb"))
    L = [tuple(map(str, c)) for c in g["cands"]]
    T = np.stack([sum(d["col"](i) for i in c) for c in L])
    k3 = T.mean(1) + 3 * T.std(1); K = kept(np.argsort(-k3), L)
    idx = [K[i] for i in T38]
    fl, pool = d["fl"], d["pool"]
    plact = {(p["name"], p["team"]): (p.get("actual") if p.get("actual") == p.get("actual") and p.get("actual") is not None else 0) for p in fl["pl"]}
    ra = {k: plact.get((v["name"], v["team"]), v.get("act") or 0) for k, v in pool.items()}
    R = np.array([sum(ra[i] for i in L[j]) for j in idx])
    return T[idx], R, [L[j] for j in idx], T[K], np.array([sum(ra[i] for i in L[j]) for j in K])

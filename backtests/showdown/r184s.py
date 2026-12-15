"""Round 184s (Q626 part 2, hold-out): r184's 2-kicker slice arms on the leak-fixed synthetic set props_synthk2_sc30k_<yr> (3 x 10k draw
sets), fields sampled from the R121 model at 1K, 5K, 12K x 2 seeds (as r183); real actuals. Arms at n20 and n150: base (near97 u1, live),
base_u2, k2lo (u2 + last 2/15 picks = best near97 lineups with both kickers, only when the closing total <= 42), k2all (slice in every game).
Totals: nflverse games.csv matched by season, week and the two teams. Checkpoints /home/user/r184s_ck/<yr>/<game>.pkl. argv: season. REPORT=1 prints the summary."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import replay, price_fit
from select_lab import pick
from near28 import near_multi


def key(l): return set(int(x) for x in l[1:]) | {(-1, int(l[0]))}


def slice2k(base_ix, o, L, kc, n, m, u=2):
    keep = list(base_ix[:n - m]); sets = [key(L[j]) for j in keep]
    for j in o[kc[o] == 2]:
        if len(keep) == n: break
        s = key(L[j])
        if j in keep or any(len(s - t) < u for t in sets): continue
        keep.append(int(j)); sets.append(s)
    return keep


def total(g, pls):
    wk = int(g.split("_")[1]); tm = {"LAR": "LA"}; ts = {tm.get(p["team"], p["team"]) for p in pls}
    r = GM[(GM.season == SEASON) & (GM.week == wk) & GM.home_team.isin(ts) & GM.away_team.isin(ts)]
    return float(r.total_line.iloc[0]) if len(r) else np.nan


def greedy(H, n, L, u=0):
    cov = np.zeros(H.shape[0], bool); out, sets = [], []; alive = np.ones(H.shape[1], bool)
    for _ in range(n):
        g = (H & ~cov[:, None]).sum(0) - np.arange(H.shape[1]) * 1e-6; g = g.astype(float); g[~alive] = -np.inf
        while True:
            j = int(np.argmax(g))
            if not np.isfinite(g[j]): return out
            s = set(int(x) for x in L[j, 1:]) | {(-1, int(L[j, 0]))}
            if u and any(len(s - t) < u for t in sets): g[j] = -np.inf; alive[j] = False; continue
            break
        out.append(j); sets.append(s); alive[j] = False; cov |= H[:, j]
    return out


GM = pd.read_csv("/home/user/dl/games.csv"); NFS0 = 0
SEASON = int(sys.argv[1]); NFS = (1000, 5000, 12000)
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_sc30k_{SEASON}.pkl"), "rb"))
SH, NSH = int(os.environ.get("SH", 0)), int(os.environ.get("NSH", 1))
CK = f"/home/user/r184s_ck/{SEASON}"; os.makedirs(CK, exist_ok=True)
ARMS = [(n, a) for n in (20, 150) for a in ("base", "base_u2", "k2lo", "k2all")]
for gi, (g, v) in enumerate(sorted(G.items())):
    if os.environ.get("REPORT") == "1": break
    if gi % NSH != SH or os.path.exists(f"{CK}/{g}.pkl"): continue
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    isk = np.array([p["pos"] == "K" for p in pl]); kc = isk[L].sum(1); tot = total(g, pls); lowt = tot <= 42
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    fields = {}
    for NF in NFS:
        for fs in range(2):
            cnt = np.bincount(np.random.default_rng(1000 * fs + 11 + zlib.crc32(g.encode()) % 991).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fields[(NF, fs)] = np.sort(np.repeat(A, cnt))[::-1]
    rows = []
    for ds in range(3):
        X = v["X"][ds * 10000:(ds + 1) * 10000]; nr, _ = near_multi(X, L, fracs=(.97,)); o = np.lexsort((-z["mean"], -nr[.97].astype(float)))
        pk = {}
        for n, m in ((20, 2), (150, 15)):
            pk[(n, "base")] = pick(o, z, None, n, min_uniq=1); b2 = pick(o, z, None, n, min_uniq=2); pk[(n, "base_u2")] = b2
            k2 = slice2k(b2, o, L, kc, n, m); pk[(n, "k2all")] = k2; pk[(n, "k2lo")] = k2 if lowt else b2
        for (n, arm), ix in pk.items():
            Ap = A[np.asarray(ix)]
            for (NF, fs), fA in fields.items():
                above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
                rows.append(dict(g=g, total=tot, lowt=lowt, ds=ds, NF=NF, fs=fs, n=n, arm=arm, g10=float(Ap.max() - fA[9]), bp=float((fA < Ap.max()).mean()),
                                 top1=int((above < .01 * NF).sum()), solo3=int(((above < 3) & (tie == 0)).any()), first=int((above == 0).any())))
    pickle.dump(rows, open(f"{CK}/{g}.pkl.tmp", "wb")); os.replace(f"{CK}/{g}.pkl.tmp", f"{CK}/{g}.pkl")
    print(g, flush=True)
if os.environ.get("REPORT") != "1":
    sys.exit(0)
R = []
for f in sorted(os.listdir(CK)):
    if f.endswith(".pkl"): R += pickle.load(open(f"{CK}/{f}", "rb"))
D = pd.DataFrame(R); print(f"{SEASON}: {D.g.nunique()} of {len(G)} games")
print("low-total games", D[D.lowt].g.nunique(), "missing totals", D.total.isna().sum())
for n in (20, 150):
  for sub in ("all", "low"):
    for NF in NFS:
        d = D[(D.n == n) & (D.NF == NF) & (D.lowt | (sub == "all"))]
        for arm in [a for m, a in ARMS if m == n]:
            x = d[d.arm == arm]; line = f"{SEASON} {sub} n{n:3} NF{NF:6} {arm:8} g10 {x.g10.mean():+6.2f} bp {x.bp.mean():.3f} top1 {x.top1.mean():.3f} solo3 {x.solo3.mean():.4f} 1st {x.first.mean():.4f}"
            if arm != "base":
                for m in ("top1", "first", "bp"):
                    p = d.pivot_table(index=["g", "ds", "fs"], columns="arm", values=m); dd = (p[arm] - p["base"]).groupby("g").mean()
                    line += f" | d{m} {dd.mean():+.4f} t {dd.mean() / (dd.std() / len(dd) ** .5 + 1e-12):+.1f}"
            print(line)
        b = d[d.arm == "base"].pivot_table(index=["g", "fs"], columns="ds", values="g10")
        print(f"{SEASON} n{n:2} NF{NF:6} re-draw control base g10 mean |set0-set1| {np.abs(b[0] - b[1]).mean():.2f}")

"""Round 181 (Q522, Showdown side): do the near90/97/99 and cap5 verdicts hold at 10k draws? props_synthk2_sc30k_<yr> (same build as _sc,
30k draws = 3 independent 10k sets; each set's first 2k is the 2k arm). Per set and size: 150 near{90,97,99} u1, uncapped and cap5 at
65K (pf x NF <= 5), and near97 top 3. Field sampled from the R121 model at 5K and 65K (2 field seeds); real actuals.
Metrics per set: solo top-3, 1st (incl ties), has optimum, picks in field top 1%. Also the 150-overlap between draw sets (stability)."""
import os, sys, pickle, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import replay, price_fit
from select_lab import pick
from near28 import near_multi
SEASON = int(sys.argv[1]); NFS = (5000, 65000); acc = {}; ov = {}
G = pickle.load(open(os.path.join(paths.cache("showdown"), f"props_synthk2_sc30k_{SEASON}.pkl"), "rb"))
SH, NSH = int(os.environ.get("SH", 0)), int(os.environ.get("NSH", 1))
CK = f"/home/user/r181_ck/{SEASON}"; os.makedirs(CK, exist_ok=True)   # per-game checkpoints (resume after a container restart)
for gi, (g, v) in enumerate(sorted(G.items())):
    if gi % NSH != SH or os.path.exists(f"{CK}/{g}.pkl"): continue
    acc_g, ov_g = {}, {}
    pls = v["pl"]; so = price_fit.price(pls, zlib.crc32(g.encode()))
    pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=p["proj"]) for k, p in enumerate(pls)]
    L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
    mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
    z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1); Amax = A.max()
    lg = (z["mean"] - z["mean"].max()) / 4.0 - (50000 - sal) / 1000 * 1.0; pf = np.exp(lg - lg.max()); pf /= pf.sum()
    fields = {}
    for NF in NFS:
        for fs in range(2):
            cnt = np.bincount(np.random.default_rng(1000 * fs + 11 + zlib.crc32(g.encode()) % 991).choice(len(pf), size=NF, p=pf), minlength=len(pf)); fields[(NF, fs)] = np.sort(np.repeat(A, cnt))[::-1]
    picks = {}
    for ds in range(3):
        for size in (2000, 10000):
            X = v["X"][ds * 10000: ds * 10000 + size]; nr, _ = near_multi(X, L, fracs=(.90, .97, .99))
            for f in (.90, .97, .99):
                o = np.lexsort((-z["mean"], -nr[f].astype(float))); nm = f"n{int(f * 100)}"
                picks[(ds, size, f"150 {nm}")] = pick(o, z, None, 150, min_uniq=1)
                picks[(ds, size, f"150 {nm} cap5@65K")] = pick(o, z, None, 150, min_uniq=1, mask=pf * 65000 <= 5)
                if f == .97: picks[(ds, size, "3 n97")] = pick(o, z, None, 3, min_uniq=1)
    for (ds, size, arm), p in picks.items():
        Ap = A[np.asarray(p)]
        for (NF, fs), fA in fields.items():
            if "cap5" in arm and NF != 65000: continue
            above = np.searchsorted(-fA, -Ap - 0.005, side="right"); tie = np.searchsorted(-fA, -Ap + 0.005, side="right") - above
            a = acc_g.setdefault((size, arm, NF), np.zeros(6)); a += [int(((above < 3) & (tie == 0)).any()), int((above == 0).any()), int((Ap >= Amax - .005).any()), (above < .01 * NF).sum(), 1, 0]
        if ds > 0:
            q = set(picks[(0, size, arm)]); ov_g.setdefault((size, arm), []).append(len(q & set(p)) / len(p))
    pickle.dump((acc_g, ov_g), open(f"{CK}/{g}.pkl.tmp", "wb")); os.replace(f"{CK}/{g}.pkl.tmp", f"{CK}/{g}.pkl")
    print(g, flush=True)
if os.environ.get("REPORT") != "1":
    sys.exit(0)
for f in sorted(os.listdir(CK)):
    if not f.endswith(".pkl"): continue
    ag, og = pickle.load(open(f"{CK}/{f}", "rb"))
    for k, a in ag.items(): acc[k] = acc.get(k, 0) + a
    for k, x in og.items(): ov.setdefault(k, []).extend(x)
print(f"{SEASON}: {len([f for f in os.listdir(CK) if f.endswith('.pkl')])} of {len(G)} games")
print(f"{SEASON} per game-field: solo top3 | 1st incl ties | has optimum | picks in field top 1% (3 draw sets x 2 field seeds)")
for (size, arm, NF), a in sorted(acc.items(), key=lambda t: (t[0][2], t[0][1], t[0][0])):
    print(f"{SEASON} field {NF:6} {arm:18} {size:6}  solo3 {a[0] / a[4]:.4f}  1st {a[1] / a[4]:.4f}  opt {a[2] / a[4]:.4f}  top1% picks {a[3] / a[4]:.2f}  (n {int(a[4])})")
for (size, arm), v in sorted(ov.items(), key=lambda t: (t[0][1], t[0][0])): print(f"{SEASON} overlap with draw set 0: {arm:18} {size:6} {np.mean(v):.3f}")

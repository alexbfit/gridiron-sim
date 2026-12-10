"""FC1 (Alex: get more boom players in our top lineups; coordinator: cover them). t3x4+8 entered 20 with an exposure cap on FILL-INS only
($4-7K WR/RB/TE not on the lineup's QB team): any fill-in in at most C of 20 entries (copies count). C = 20 (live), 8, 6, 4.
Data: 2024-25 32 Millys (live avg pools, seeds 11/13/17, avg matrix) and 2026 wk 3-13 (PR-41 f100 pools, sims s7/s11/s13).
Metrics per slate: real booms ($4-7K, actual >= max(2x mean, 15)) held by >= 1 entry, max booms in one entry, top-0.1% / top-1% Milly entries,
mean pct. Choose C on 2024, read 2025 and 2026."""
import os, sys, glob, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
CAPS = (20, 8, 6, 4)
def pick(L, k3, Pl, C):
    order = list(select(L, k3, 50)); s = set(order); order += [j for j in np.argsort(-k3) if j not in s]; Wt = [4, 4, 4] + [1] * 8; used, out, nd = {}, [], 0
    for j in order:
        if len(out) >= 20: break
        w = min(Wt[nd] if nd < 11 else 1, 20 - len(out)); qt = next(Pl[i]["team"] for i in L[j] if Pl[i]["pos"] == "QB")
        fi = [i for i in L[j] if Pl[i]["pos"] in ("WR", "RB", "TE") and 4000 <= float(Pl[i]["salary"] or 0) <= 7000 and Pl[i]["team"] != qt]
        w = min([w] + [C - used.get(i, 0) for i in fi])
        if w <= 0: continue
        for i in fi: used[i] = used.get(i, 0) + w
        out += [j] * w; nd += 1
    return np.array(out)
def grade(tag, key, L, M, Pl, ra, fp):
    N = len(fp); asc = np.sort(fp); t01, t1 = np.sort(fp)[::-1][max(int(N * .001) - 1, 0)], np.sort(fp)[::-1][max(int(N * .01) - 1, 0)]
    mean = {i: float(np.mean(M[i])) for i in M}; A = lambda i: ra.get(i, Pl[i].get("act") or 0)
    boom = {i for i in M if Pl[i]["pos"] in ("WR", "RB", "TE") and 4000 <= float(Pl[i]["salary"] or 0) <= 7000 and mean[i] >= 3 and A(i) >= max(2 * mean[i], 15)}
    T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); av = np.array([sum(A(i) for i in c) for c in L]); res = []
    for C in CAPS:
        ix = pick(L, k3, Pl, C); e = av[ix]; held = {i for j in set(ix) for i in L[j]} & boom
        res.append(dict(tag=tag, key=key, cap=C, n=len(ix), nboom=len(boom), held=len(held), maxb=max(len(set(L[j]) & boom) for j in ix), top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), pct=float(np.mean(np.searchsorted(asc, e) / N)), distinct=len(set(ix))))
    return res
R = []
GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    l = pickle.load(open(f, "rb")); cid = os.path.basename(f)[4:-4]; M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}; Pl = l["P"]
    for s in (11, 13, 17):
        g = f"{GL}/genlab_{cid}_{s}_400_avg.pkl"
        if os.path.exists(g): R += grade(str(l["date"])[:4], (cid, s), pickle.load(open(g, "rb"))["cands"], M, Pl, {}, np.asarray(l["pts"]))
    print(cid, flush=True)
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
for d, r in sorted(big.items()):
    W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
    if not 3 <= W <= 13: continue
    z = ssload.field(r); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
    dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
    for sd in ("s7", "s11", "s13"):
        l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb")); M = {i: l["X"][i]["f100"] for i in l["X"]}
        R += grade("2026", (W, sd), pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"], M, l["P"], ra, z["pts"])
D = pd.DataFrame(R); D.to_pickle("/home/user/stk/fc1.pkl")
print(D.groupby(["tag", "cap"])[["nboom", "held", "maxb", "top01", "top1", "pct", "distinct"]].mean().round(3).to_string())
for C in CAPS[1:]:
    for t in ("2024", "2025", "2026"):
        x = D[D.tag == t]; p = x.assign(sl=x.key.map(lambda k: k[0])).groupby(["sl", "cap"])[["top01", "top1", "held"]].mean().unstack()
        print(C, t, " ".join(f"{m} {(p[m][C] - p[m][20]).mean():+.3f} (t {(p[m][C] - p[m][20]).mean() / max((p[m][C] - p[m][20]).std(ddof=1), 1e-9) * np.sqrt(len(p)):.1f})" for m in ("held", "top1", "top01")))

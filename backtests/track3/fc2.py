"""FC2 (coordinator angle 1): keep the stack, add lottery tickets around it. Top QB = QB of the k3 #1 lineup (and #2 QB if TWO).
Entered 20 = distinct lineups with that QB in k3 order, any fill-in ($4-7K WR/RB/TE off the QB team) in at most C of them.
Arms: live t3x4+8; 1qb C 20/8/5 (20 distinct, 1 QB); 2qb C 8 (10 + 10). 2024-25 live avg pools (seeds 11/13/17) + 2026 PR-41 pools (3 sims)."""
import os, sys, glob, gzip, csv, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, select  # noqa
from fc1 import pick as t3cap  # noqa  (C=20 -> live t3x4+8)
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B + "/sabersim"); import ssload  # noqa
def stacksel(L, k3, Pl, nq, C):
    order = np.argsort(-k3); qb = lambda j: next(i for i in L[j] if Pl[i]["pos"] == "QB"); qs = []
    for j in order:
        if qb(j) not in qs: qs.append(qb(j))
        if len(qs) == nq: break
    out = []
    for q in qs:
        used, got, quota = {}, [], 20 // nq
        for j in order:
            if len(got) >= quota: break
            if qb(j) != q: continue
            qt = Pl[q]["team"]; fi = [i for i in L[j] if Pl[i]["pos"] in ("WR", "RB", "TE") and 4000 <= float(Pl[i]["salary"] or 0) <= 7000 and Pl[i]["team"] != qt]
            if any(used.get(i, 0) >= C for i in fi): continue
            for i in fi: used[i] = used.get(i, 0) + 1
            got.append(j)
        out += got
    while len(out) < 20: out.append(out[len(out) % max(len(out), 1)])   # pad with copies if the QB has too few lineups
    return np.array(out[:20])
ARMS = {"live": lambda L, k, P: t3cap(L, k, P, 20), "1qbC20": lambda L, k, P: stacksel(L, k, P, 1, 20), "1qbC8": lambda L, k, P: stacksel(L, k, P, 1, 8),
        "1qbC5": lambda L, k, P: stacksel(L, k, P, 1, 5), "2qbC8": lambda L, k, P: stacksel(L, k, P, 2, 8)}
def grade(tag, key, L, M, Pl, ra, fp):
    N = len(fp); asc = np.sort(fp); s = asc[::-1]; t01, t1 = s[max(int(N * .001) - 1, 0)], s[max(int(N * .01) - 1, 0)]
    A = lambda i: ra.get(i, Pl[i].get("act") or 0); T = tot(L, M); k3 = T.mean(0) + 3 * T.std(0); av = np.array([sum(A(i) for i in c) for c in L]); res = []
    for a, f in ARMS.items():
        e = av[f(L, k3, Pl)]; res.append(dict(tag=tag, key=key, arm=a, top01=int((e >= t01).sum()), top1=int((e >= t1).sum()), pct=float(np.mean(np.searchsorted(asc, e) / N)), best=float(e.max())))
    return res
if __name__ == "__main__":
    R = []; GL = "/home/user/gridiron-sim/backtests/track3/gen/lab"
    for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
        l = pickle.load(open(f, "rb")); cid = os.path.basename(f)[4:-4]; M = {i: np.asarray(l["X"][i]["avg"], float) for i in l["X"]}
        for s in (11, 13, 17):
            g = f"{GL}/genlab_{cid}_{s}_400_avg.pkl"
            if os.path.exists(g): R += grade(str(l["date"])[:4], (cid, s), pickle.load(open(g, "rb"))["cands"], M, l["P"], {}, np.asarray(l["pts"]))
    ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"] >= "2026-09-01"]; big = {}
    for r in ix:
        if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
    for d, r in sorted(big.items()):
        W = (pd.Timestamp(d) - pd.Timestamp("2026-09-13")).days // 7 + 1
        if not 3 <= W <= 13: continue
        z = ssload.field(r); sp = list(csv.DictReader(gzip.open(os.path.join(ssload.ROOT, "players", os.path.basename(r["slate_dir"]) + ".csv.gz"), "rt")))
        dkid = {(p["name"], p["team"]): str(p["dk_id"]) for p in sp}; ra = {dkid[(p["name"], p["team"])]: float(p["actual"]) for p in z["pl"] if (p["name"], p["team"]) in dkid and p.get("actual") is not None and p["actual"] == p["actual"]}
        for sd in ("s7", "s11", "s13"):
            l = pickle.load(open(f"/home/user/lab26_{sd}/lab_{W}.pkl", "rb"))
            R += grade("2026", (W, sd), pickle.load(open(f"/home/user/lab26_{sd}/gen/lab/genlab_{W}_7_400_f100_live.pkl", "rb"))["cands"], {i: l["X"][i]["f100"] for i in l["X"]}, l["P"], ra, z["pts"])
    D = pd.DataFrame(R); D.to_pickle("/home/user/stk/fc2.pkl")
    print(D.groupby(["tag", "arm"])[["top01", "top1", "pct", "best"]].mean().round(3).unstack(0).to_string())
    for a in list(ARMS)[1:]:
        for t in ("2024", "2025", "2026"):
            x = D[D.tag == t].assign(sl=lambda d: d.key.map(lambda k: k[0])).groupby(["sl", "arm"])[["top01", "top1"]].mean().unstack()
            print(a, t, " ".join(f"{m} {(x[m][a] - x[m]['live']).mean():+.3f} (t {(x[m][a] - x[m]['live']).mean() / max((x[m][a] - x[m]['live']).std(ddof=1), 1e-9) * np.sqrt(len(x)):.1f})" for m in ("top1", "top01")))

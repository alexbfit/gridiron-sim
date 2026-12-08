"""T3-70 (Q159): can SaberSim's edge be distilled from data we have without SS? 2026 weeks 3-13 matched players (T3-67).
Per position, regress SS mean on our blend, props (blend if missing), salary, ownership proxy (pool own), sim sd; fit on weeks
3-8, predict 9-13. Compare corr with actual: ours, SS, distilled, 50/50 ours+distilled."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
SS = pickle.load(open(f"{C}/ss_means.pkl", "rb")); rows = []
for W in range(3, 14):
    b, P, M = week(W)
    for i, s in SS[W].items():
        p = P[i]; m = np.asarray(M[i], float)
        rows.append(dict(W=W, pos=p["pos"], ours=p["proj"], props=p.get("props") or p["proj"], hasp=float(bool(p.get("props"))), sal=p["salary"] / 1000, own=p.get("own") or 0, sd=m.std(), ss=s, act=p["act"]))
import collections
for split in ((range(3, 9), range(9, 14)), (range(9, 14), range(3, 9))):
    tr = [r for r in rows if r["W"] in split[0]]; te = [r for r in rows if r["W"] in split[1]]; pred = []
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        X = lambda S: np.array([[1, r["ours"], r["props"], r["hasp"], r["sal"], r["own"], r["sd"]] for r in S])
        a, b_ = [r for r in tr if r["pos"] == pos], [r for r in te if r["pos"] == pos]
        if not b_: continue
        beta = np.linalg.lstsq(X(a), np.array([r["ss"] for r in a]), rcond=None)[0]; pred += list(zip(b_, X(b_) @ beta))
    act_ = np.array([r["act"] for r, _ in pred]); o = np.array([r["ours"] for r, _ in pred]); s = np.array([r["ss"] for r, _ in pred]); d = np.array([q for _, q in pred])
    c = lambda x: np.corrcoef(act_, x)[0, 1]
    print(f"fit wk {split[0].start}-{split[0].stop-1} -> test {split[1].start}-{split[1].stop-1} (n {len(pred)}): corr ours {c(o):.3f} SS {c(s):.3f} distilled {c(d):.3f} avg(ours,SS) {c((o+s)/2):.3f} avg(ours,distilled) {c((o+d)/2):.3f} | corr(distilled, SS) {np.corrcoef(d, s)[0,1]:.3f} corr(ours, SS) {np.corrcoef(o, s)[0,1]:.3f}")
# coefficients on all weeks, and cross-fitted distilled means saved for re-ranking (fold A: fit 9-13 -> 3-8, fold B: fit 3-8 -> 9-13)
names = ("1", "ours", "props", "hasp", "sal", "own", "sd"); dist = {}
for pos in ("QB", "RB", "WR", "TE", "DST"):
    a = [r for r in rows if r["pos"] == pos]; X = np.array([[1, r["ours"], r["props"], r["hasp"], r["sal"], r["own"], r["sd"]] for r in a])
    beta = np.linalg.lstsq(X, np.array([r["ss"] for r in a]), rcond=None)[0]; print(pos, " ".join(f"{n} {b:+.3f}" for n, b in zip(names, beta)))
for trw, tew in ((range(9, 14), range(3, 9)), (range(3, 9), range(9, 14))):
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        a = [r for r in rows if r["pos"] == pos and r["W"] in trw]; X = lambda S: np.array([[1, r["ours"], r["props"], r["hasp"], r["sal"], r["own"], r["sd"]] for r in S])
        beta = np.linalg.lstsq(X(a), np.array([r["ss"] for r in a]), rcond=None)[0]
        for W in tew:
            b, P, M = week(W)
            for i in M:
                if P[i]["pos"] != pos: continue
                p = P[i]; r = dict(ours=p["proj"], props=p.get("props") or p["proj"], hasp=float(bool(p.get("props"))), sal=p["salary"] / 1000, own=p.get("own") or 0, sd=float(np.std(M[i])))
                dist.setdefault(W, {})[i] = max(0.0, float(X([r])[0] @ beta)) if p["proj"] >= 1 else p["proj"]
pickle.dump(dist, open(f"{C}/dist_means.pkl", "wb")); print("saved distilled means", {k: len(v) for k, v in dist.items()})

"""T3-67: our 2026 sim (seed-7 matrix, builder blend) vs SaberSim on the same players, weeks 3-13 main slates. Join by
name + team. Projection accuracy (bias, corr, MAE) of our blend vs SaberSim mean vs a 50/50 average; percentile coverage of
both; spread ratio (our sd / SaberSim proj_std) by position."""
import os, sys, csv, gzip, io, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fields", "sabersim", "nfl")
def nk(s): s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower(); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s); return " ".join(s.split())
idx = [r for r in csv.DictReader(open(f"{R}/millionaire_index.csv")) if r["date"].startswith("2026") and "Main" in r["slate_dir"]]
rows = []; ssmap = {}
import pickle
for W in range(3, 14):
    try: b, P, M = week(W)
    except Exception: continue
    gd = sorted({g["gameday"] for g in b["games"].values()})
    cand = [r for r in idx if r["date"] in gd]
    if not cand: print("no SS slate for wk", W); continue
    f = f"{R}/players/{os.path.basename(cand[0]['slate_dir'])}.csv.gz"; ss = {}
    for p in csv.DictReader(io.TextIOWrapper(gzip.open(f), encoding="utf-8")):
        if p["proj"] and p["p99"]: ss[(nk(p["name"]) if p["pos"] != "DST" else p["team"], p["team"])] = p
    for i in M:
        p = P[i]
        if p["act"] is None or p["proj"] < 3: continue
        key = (nk(p["name"]), p["team"]) if p["pos"] != "DST" else (p["team"], p["team"])
        s = ss.get(key)
        if s is None and p["pos"] == "DST": s = next((v for (k, t), v in ss.items() if t == p["team"] and (v["pos"] == "DST" or v["roster_pos"] == "DST")), None)
        if s is None: continue
        m = np.asarray(M[i], float)
        ssmap.setdefault(W, {})[i] = float(s['proj']); rows.append((W, p["pos"], p["proj"], float(s["proj"]), p["act"], float(s["proj_std"] or 0), m.std(), [np.percentile(m, q) for q in (50, 85, 95, 99)], [float(s[k]) for k in ("p50", "p85", "p95", "p99")]))
print("matched", len(rows)); pickle.dump(ssmap, open(f"{C}/ss_means.pkl", "wb"))
def rep(lab, S):
    a = np.array([r[4] for r in S]); o = np.array([r[2] for r in S]); s = np.array([r[3] for r in S]); h = (o + s) / 2
    qo = np.array([r[7] for r in S]); qs = np.array([r[8] for r in S])
    cov = lambda q: " ".join(f"{(a > q[:, j]).mean():.3f}" for j in range(4))
    print(f"{lab:8} n {len(S):5} | corr ours {np.corrcoef(a, o)[0,1]:.3f} SS {np.corrcoef(a, s)[0,1]:.3f} avg {np.corrcoef(a, h)[0,1]:.3f} | MAE {np.abs(a-o).mean():.2f} / {np.abs(a-s).mean():.2f} / {np.abs(a-h).mean():.2f} | bias {np.mean(a-o):+.2f} / {np.mean(a-s):+.2f} | sd ratio ours/SS {np.median([r[6] / r[5] for r in S if r[5] > 0]):.2f} | >p50/85/95/99 ours {cov(qo)} SS {cov(qs)}")
rep("all", rows)
for pos in ("QB", "RB", "WR", "TE", "DST"): rep(pos, [r for r in rows if r[1] == pos])
for W in sorted({r[0] for r in rows}): rep(f"wk {W}", [r for r in rows if r[0] == W])
import pickle; pickle.dump(rows, open(f"{C}/t367.pkl", "wb"))

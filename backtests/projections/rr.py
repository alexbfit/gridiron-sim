"""Re-rank live 2026 pools (wk 4-13, seeds 7/11/13) with the propped players' draws rescaled to w*props_rbadj + (1-w)*sim."""
import os, sys, pickle, json, csv
sys.path.insert(0, "/home/user/gridiron-sim/backtests"); import paths
import numpy as np
C = paths.cache("weekly"); BARS = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
import pandas as pd
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); from common import norm_name
SS = pd.read_pickle("/home/user/work/ssx.pkl"); SS = SS[SS.season == 2026]
SSm = {(w, k): p for w, k, p in zip(SS.week, SS.key, SS.proj)}
def select(cands, score, N, cap=.35):
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
ARMS = {"w.55": (.55, 0), "w.70": (.70, 0), "w.85": (.85, 0), "w1.0": (1.0, 0), "w.85+ss.5": (.85, .5), "ss1": (None, 1.0)}
out = {}
for W in range(4, 14):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    ext = {}
    if os.path.exists(f"{C}/ext_{W}_7.csv"):
        for r in csv.DictReader(open(f"{C}/ext_{W}_7.csv")): ext[(norm_name(r["Name"]), r["Team"])] = float(r["Proj"])
    else:
        G = pd.read_csv("/home/user/ext/games.csv"); G = G[(G.season == 2026) & (G.week == W)]; imp = {}
        for g in G.itertuples(): imp[g.home_team] = g.total_line/2 + g.spread_line/2; imp[g.away_team] = g.total_line/2 - g.spread_line/2
        for p in P.values():
            if p.get("props"):
                f = min(1.15, max(.85, 1 + .0115 * (imp.get({"LAR": "LA"}.get(p["team"], p["team"]), 22.5) - 22.5))) if p["pos"] == "RB" else 1
                ext[(norm_name(p["name"]), p["team"])] = p["props"] * f
    tg = {}
    for i, p in P.items():
        e = ext.get((norm_name(p["name"]), p["team"])); proj = p["proj"]
        sim = (proj - .55 * e) / .45 if e is not None and proj > 0.3 else None
        ss = SSm.get((W, norm_name(p["name"])))
        tg[i] = (proj, e, sim, ss)
    def target(i, w, s):
        proj, e, sim, ss = tg[i]
        if w is None: base = proj
        elif e is not None and sim is not None: base = w * e + (1 - w) * max(sim, 0)
        else: base = proj
        if s and ss is not None and proj > 0.3: base = (1 - s) * base + s * ss
        return base
    Ms = {}
    for a, (w, s) in ARMS.items():
        Ms[a] = {i: np.asarray(M[i], float) * (target(i, w, s) / max(np.mean(M[i]), .1)) if np.mean(M[i]) > .1 else np.asarray(M[i], float) for i in M}
    for s in (7, 11, 13):
        try: b = pickle.load(open(f"{C}/pool_{W}_{s}.pkl", "rb"))
        except FileNotFoundError: continue
        L = [tuple(c) for c in b["cands"] if len(c) == 9 and all(i in M for i in c)]
        A = np.array([sum(P[i]["act"] or 0 for i in c) for c in L])
        for a in ARMS:
            T = np.stack([sum(Ms[a][i] for i in c) for c in L], 1); k3 = T.mean(0) + 3 * T.std(0)
            for N in (150, 50):
                kept = select(L, k3, N); ka = A[kept]
                out[(W, s, N, a)] = ka
                if N == 50: out[(W, s, 20, a)] = np.r_[np.repeat(ka[:3], 4), ka[3:11]]
    print(W, flush=True)
pickle.dump(out, open("/home/user/work/rr.pkl", "wb"))
def rep(N):
    print(f"--- n{N}  (paired vs w.55 live; mean per week-seed)")
    for a in ARMS:
        if a == "w.55": continue
        keys = [k for k in out if k[2] == N and k[3] == a]
        dmax = np.array([out[k].max() - out[k[:3] + ("w.55",)].max() for k in keys])
        dtop5 = np.array([np.sort(out[k])[-5:].mean() - np.sort(out[k[:3] + ("w.55",)])[-5:].mean() for k in keys])
        dmean = np.array([out[k].mean() - out[k[:3] + ("w.55",)].mean() for k in keys])
        fk = [k for k in keys if k[0] in BARS]
        h1 = sum((out[k] >= BARS[k[0]]["top1"]).sum() for k in fk); h0 = sum((out[k[:3] + ("w.55",)] >= BARS[k[0]]["top1"]).sum() for k in fk)
        t = lambda d: d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
        print(f"{a:10} best {dmax.mean():+.2f} (t {t(dmax):+.1f})  top5 {dtop5.mean():+.2f} (t {t(dtop5):+.1f})  avg {dmean.mean():+.2f} (t {t(dmean):+.1f})  top1% hits {h1} vs {h0}  n={len(keys)}")
for N in (150, 50, 20): rep(N)

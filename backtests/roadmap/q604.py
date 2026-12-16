"""Q604 calibration: expected field dupes (entries x product of own shares, the cover-report formula) vs REAL copies in the 2026 big PA field,
for our live pools (wk 4-13 stored 400 pools seed 7, k3 on track 3's as-of 10k re-sim; wk 14 watch pool + live matrix). Name-set match."""
import os, glob, gzip, json, zipfile, pickle, collections, numpy as np, pandas as pd
from sel_data import LB, DATE, PL, F, parse
from sel import kept, mats
C = "/home/user/gridiron-sim/backtests/cache/weekly"; WP = "/root/gridiron-sim/data/pools"
def field(w):
    if w in LB:
        z = json.load(gzip.open(f"/home/user/lb/leaderboards/nfl/contest_{LB[w]}.json.gz"))["lineups"]
        S = pd.concat([pd.read_csv(f) for f in glob.glob(f"{PL}/{DATE[w]}_dk_*Main*.csv.gz") if "Sun-Mon" not in f]); nm = dict(zip(S.pid, S.name))
        return collections.Counter(frozenset(nm.get(p, "?") for p in r["pids"] if p) for r in z)
    if w == 14:
        zz = zipfile.ZipFile("/mnt/project-files/research/live/wk14/contest-standings-198601993_mainPA_final.zip"); d = pd.read_csv(zz.open(zz.namelist()[0]), usecols=["Lineup"], dtype=str)
    else: d = pd.read_csv(f"{F}/DK-2026-{w}-main_playaction_standings.csv.gz", usecols=["Lineup"], dtype=str)
    return collections.Counter(frozenset(parse(s)) for s in d.Lineup.dropna())
rows = []
for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14):
    FC = field(w); N = sum(FC.values())
    if w == 14:
        p = json.load(open(f"{WP}/DK-2026-14-main.json")); P = p["players"]; L = [tuple(map(str, x["ids"])) for x in p["lineups"]]
    else:
        p = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb")); P = {str(k): v for k, v in p["players"].items()}; L = [tuple(map(str, c)) for c in p["cands"]]
    mf = mats(w)[0][1]; z = json.load(gzip.open(mf)); M = {str(q): np.asarray(s, np.float32) for q, s in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
    T = np.stack([sum(M[i] if i in M else np.full(nd, float(P[i].get("proj") or 0), np.float32) for i in c) for c in L], 1); k3 = T.mean(0) + 3 * T.std(0)
    K = kept(np.argsort(-k3), L); rank = {j: r + 1 for r, j in enumerate(K)}
    for j, c in enumerate(L):
        pred = N * np.prod([max(float(P[i].get("own") or 0), 0) / 100 for i in c]); real = FC.get(frozenset(P[i]["name"] for i in c), 0)
        rows.append(dict(w=w, N=N, j=j, rank=rank.get(j, 0), pred=pred, real=real, proj=sum(float(P[i].get("proj") or 0) for i in c)))
    print(w, N, "pool", len(L), "real>0", sum(r["real"] > 0 for r in rows if r["w"] == w), flush=True)
D = pd.DataFrame(rows); os.makedirs("/mnt/project-files/research/q604", exist_ok=True); D.to_pickle("/mnt/project-files/research/q604/q604.pkl")
for lab, q in (("all pool", D), ("kept #1-#11", D[(D["rank"] >= 1) & (D["rank"] <= 11)]), ("kept #1-#3", D[(D["rank"] >= 1) & (D["rank"] <= 3)])):
    print(f"{lab}: n {len(q)} mean pred {q.pred.mean():.3f} mean real {q.real.mean():.3f} ratio {q.real.sum() / max(q.pred.sum(), 1e-9):.2f}  P(real>=1) {np.mean(q.real >= 1):.3f}")
D["bin"] = pd.cut(D.pred, [0, .01, .03, .1, .3, 1, 3, 1e9])
print(D.groupby("bin", observed=True).agg(n=("real", "size"), pred=("pred", "mean"), real=("real", "mean"), p1=("real", lambda r: np.mean(r >= 1))).round(3).to_string())

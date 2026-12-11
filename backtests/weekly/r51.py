"""Rounds 51/52: single-entry. Pick ONE lineup from the live candidates (seeds 7/11/13) by several rules and grade it
against single-entry players only: R51 = week 13 T-Mobile freeroll (a real single-entry field, 43,634 entries);
R52 = users with exactly one entry in each week's Play-Action (weeks 3-6 tune, 8, 10-13 hold)."""
import os, sys, json, pickle, re, collections, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "backtests", "harness")); sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np, pandas as pd
import hx
import build_lineups as bl
C = paths.cache("weekly")
FIELDS = {W: hx.STANDINGS[W] for W in (3, 4, 5, 6, 8, 10, 11, 12, 13)}
FREEROLL = os.path.join(paths.REPO, "backtests/fields/DK-2026-13-main_tmobilefreeroll_standings_198390202.csv.gz")
def se_scores(path):
    d = pd.read_csv(path, dtype=str, low_memory=False, usecols=["EntryName", "Points"]); d = d[d.Points.notna() & d.EntryName.notna()]
    u = d.EntryName.str.replace(r"\s*\(\d+/\d+\)$", "", regex=True); cnt = u.map(u.value_counts())
    return np.sort(d.Points.astype(float).values[cnt.values == 1])[::-1], len(d)
RULES = ("k3", "proj", "p90", "p50", "k3_top3_proj", "own_low_k3")
res = collections.defaultdict(dict)
for W in (3, 4, 5, 6, 8, 10, 11, 12, 13):
    b7 = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M = b7["players"], b7["matrix"]
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    own = {i: P[i]["own"] or 0 for i in P}
    contests = [("PA-SE", *se_scores(FIELDS[W]))] + ([("freeroll", *se_scores(FREEROLL))] if W == 13 else [])
    for s in (7, 11, 13):
        f = f"{C}/pool_{W}_{s}.pkl"
        if not os.path.exists(f): continue
        b = b7 if s == 7 else pickle.load(open(f, "rb"))
        Ls = []
        for c in b["cands"]:
            c = [i for i in c if i in byid]
            if len(c) != 9: continue
            L = bl.lineup_stats(c, byid, lambda p: p["proj"], own, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); Ls.append(L)
        top3 = sorted(Ls, key=lambda L: -L["k3"])[:3]; med_own = np.median([L["own"] for L in Ls])
        pick = {"k3": max(Ls, key=lambda L: L["k3"]), "proj": max(Ls, key=lambda L: L["proj"]), "p90": max(Ls, key=lambda L: L["p90"]),
                "p50": max(Ls, key=lambda L: L["p50"]), "k3_top3_proj": max(top3, key=lambda L: L["proj"]),
                "own_low_k3": max([L for L in Ls if L["own"] <= med_own], key=lambda L: L["k3"])}
        for cn, sc, n_all in contests:
            for r, L in pick.items():
                rank = int((sc > L["act"] + .005).sum()) + 1
                res[(cn, r)][(W, s)] = (rank / len(sc), L["act"] - sc[0], rank, len(sc))
    print(W, "done", {cn: len(sc) for cn, sc, _ in contests}, flush=True)
for cn in ("PA-SE", "freeroll"):
    for r in RULES:
        v = res[(cn, r)]
        if not v: continue
        for lab, ws in (("tune", (3, 4, 5, 6)), ("hold", (8, 10, 11, 12, 13))):
            x = [v[k] for k in v if k[0] in ws]
            if not x: continue
            pct = np.array([a[0] for a in x]); gap = np.array([a[1] for a in x])
            print(f"{cn:8} {r:13} {lab}: n {len(x):2} median pct rank {np.median(pct):.1%} | top-20% (about cash) {np.mean(pct <= .2):.0%} | top-1% {np.mean(pct <= .01):.0%} | best rank {min(a[2] for a in x)} | mean gap to SE 1st {gap.mean():+.1f}")

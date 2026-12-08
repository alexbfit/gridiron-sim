"""Round 44: diagnostic. Weeks where our live 150 (seed 7) hold the 1st-place QB: overlap with the winner, and per
winner player how often it sits with that QB in the 150 and in the 400 candidates, with projection/ownership rank."""
import os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
sys.path.insert(0, os.path.join(paths.REPO, "backtests", "harness")); sys.path.insert(0, os.path.join(paths.REPO, "jobs"))
import numpy as np
from lib import load_week, field_lineups
import build_lineups as bl
for W in (3, 6, 8, 10, 11, 12):
    base, pools, P, M, S, draws = load_week(W)
    win = next(f for f in field_lineups(W, P) if f[2] == 1); wids = win[0]; wq = next(i for i in wids if P[i]["pos"] == "QB")
    byid = {i: dict(P[i], site_player_id=i, game_info=P[i]["game"]) for i in P}; matrix = {i: np.asarray(M[i], np.float32) for i in M}
    Ls = []
    for c in base["cands"]:
        c = [i for i in c if i in byid]
        if len(c) == 9: L = bl.lineup_stats(c, byid, lambda p: p["proj"], {}, matrix); L["act"] = sum(P[i]["act"] or 0 for i in c); Ls.append(L)
    Ls.sort(key=lambda L: -L["k3"]); cap, used, kept = 53, {}, []
    for L in Ls:
        if len(kept) >= 150: break
        if all(used.get(i, 0) < cap for i in L["ids"]):
            kept.append(L)
            for i in L["ids"]: used[i] = used.get(i, 0) + 1
    withq150 = [L for L in kept if wq in L["ids"]]; withq400 = [L for L in Ls if wq in L["ids"]]
    ov150 = max((len(set(L["ids"]) & set(wids)) for L in withq150), default=0); ov400 = max((len(set(L["ids"]) & set(wids)) for L in withq400), default=0)
    best150 = max((L["act"] for L in withq150), default=0)
    print(f"\nwk {W}: winner {win[1]:.1f}, QB {P[wq]['name']} ({P[wq]['team']}) in {len(withq150)}/150 and {len(withq400)}/400; max overlap 150 {ov150}/9, 400 {ov400}/9; best of ours with QB {best150:.1f}")
    for pos in ("QB", "RB", "WR", "TE", "DST"):
        rk = sorted([i for i in P if P[i]["pos"] == pos], key=lambda i: -P[i]["proj"]); ro = sorted(rk, key=lambda i: -(P[i]["own"] or 0))
        for i in [i for i in wids if P[i]["pos"] == pos]:
            if i == wq: continue
            same = "stack" if P[i]["team"] == P[wq]["team"] else ("bring" if P[i]["team"] == P[wq]["opp"] else "")
            n150 = sum(i in L["ids"] for L in withq150); n400 = sum(i in L["ids"] for L in withq400); any150 = sum(i in L["ids"] for L in kept)
            print(f"   {pos:3} {P[i]['name'][:20]:20} {P[i]['team']:3} {same:5} act {P[i]['act'] or 0:5.1f} proj#{rk.index(i) + 1:<3} own#{ro.index(i) + 1:<3} ${int(P[i]['salary'])}: with QB 150 {n150:3} / 400 {n400:3} | in 150 at all {any150:3} | in matrix {i in M}")

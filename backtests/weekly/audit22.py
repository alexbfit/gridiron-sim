"""Round 22: which builder rules would have excluded the real 1st-place and top-10 lineups (weeks 3-13)?
Rules: QB + 2 same-team pass catchers (--stack 2), bring-back (opponent of QB), QB with own RB blocked, DST facing own
players blocked, max 4 per team, max 1 TE (--max-te 1), salary left."""
import os, sys, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import lib
C = paths.cache("weekly"); bars = {int(k): v for k, v in json.load(open(f"{C}/bars.json")).items()}
cnt = {"1st": collections.Counter(), "top10": collections.Counter()}; n = {"1st": 0, "top10": 0}; left = {"1st": [], "top10": []}
for W in sorted(bars):
    b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P = b["players"]; bn = lib.byname(P)
    for r, t in enumerate(bars[W]["top"][:10]):
        ps = [P[bn[x.strip()]] for x in t["lineup"] if x.strip() in bn]
        if len(ps) < 9: continue
        qb = next(p for p in ps if p["pos"] == "QB"); dst = next(p for p in ps if p["pos"] == "DST")
        mates = [p for p in ps if p["team"] == qb["team"] and p["pos"] in ("WR", "TE")]
        rb_mate = any(p["team"] == qb["team"] and p["pos"] == "RB" for p in ps)
        bring = any(p["team"] == qb["opp"] and p["pos"] != "DST" for p in ps)
        dst_vs = any(p["team"] == dst["opp"] and p["pos"] != "DST" for p in ps)
        teams = collections.Counter(p["team"] for p in ps if p["pos"] != "DST")
        broke = {"stack<2": len(mates) < 2, "no bring-back": not bring, "QB+own RB": rb_mate, "DST vs own player": dst_vs,
                 "5+ one team": max(teams.values()) > 4, "2 TE": sum(p["pos"] == "TE" for p in ps) > 1, "any rule": False}
        broke["any rule"] = any(broke.values())
        sal = sum(p["salary"] for p in ps)
        for k in (["1st"] if r == 0 else []) + ["top10"]:
            n[k] += 1; left[k].append(50000 - sal)
            for rule, v in broke.items(): cnt[k][rule] += v
        if r == 0: print(f"wk {W} winner breaks: {', '.join(k for k, v in broke.items() if v and k != 'any rule') or 'none'}; salary left {50000 - sal:.0f}")
for k in ("1st", "top10"):
    print(f"\n{k} lineups ({n[k]}): " + ", ".join(f"{r} {c}/{n[k]}" for r, c in cnt[k].items()) + f"; median salary left {sorted(left[k])[len(left[k]) // 2]:.0f}")

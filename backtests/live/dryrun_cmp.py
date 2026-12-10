"""Dry-run comparison of two main-slate GPP builds (info only, nothing saved or entered).
  python backtests/live/dryrun_cmp.py A.json B.json --labels 85 100
Prints, per build: QB count and shares, top exposures across the 50 and across the entered t3x4+8 20, lineups #1-#11
(QB stack + bring-back, proj, k3, own), and the overlap between the two builds."""
import argparse, json
from collections import Counter

PLAN = [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2] + list(range(3, 11))


def nm(p): return p.get("player_name") or p.get("name")


def pos(p): return p.get("position") or p.get("pos")


def summary(L):
    ps = L["players"]
    qb = next(p for p in ps if pos(p) == "QB")
    mates = [nm(p) for p in ps if p["team"] == qb["team"] and pos(p) in ("WR", "TE", "RB") and p is not qb]
    opp = [nm(p) for p in ps if p["team"] != qb["team"] and p.get("team") == qb.get("opp")]
    rest = [f"{nm(p)}({pos(p)})" for p in ps if p is not qb and nm(p) not in mates and nm(p) not in opp]
    return f"{nm(qb)} [{qb['team']}] + {', '.join(mates)} | bb {', '.join(opp) or '-'} | {' '.join(rest)} | proj {L['proj']} k3 {L.get('k3')} own {L['own']}"


def lineup_key(L): return frozenset(nm(p) for p in L["players"])


def report(lab, d):
    Ls = d["lineups"]
    print(f"\n===== BUILD {lab}: {len(Ls)} lineups =====")
    qbs = Counter(nm(next(p for p in L["players"] if pos(p) == "QB")) for L in Ls)
    print(f"QBs: {len(qbs)} -> " + ", ".join(f"{q} {c}" for q, c in qbs.most_common()))
    e50 = Counter(nm(p) for L in Ls for p in L["players"])
    e20 = Counter(nm(p) for i in PLAN if i < len(Ls) for p in Ls[i]["players"])
    print("exp50 top15: " + ", ".join(f"{n} {100*c/len(Ls):.0f}%" for n, c in e50.most_common(15)))
    print("entered20 top15: " + ", ".join(f"{n} {5*c:.0f}%" for n, c in e20.most_common(15)))
    for i, L in enumerate(Ls[:11]):
        print(f"#{i+1}{' x4' if i < 3 else ''}: {summary(L)}")
    print("proj mean (50): %.1f | k3 mean (50): %.1f | own mean: %.0f" % (
        sum(L["proj"] for L in Ls) / len(Ls), sum(L.get("k3", 0) for L in Ls) / len(Ls), sum(L["own"] for L in Ls) / len(Ls)))
    lev = d.get("leverage") or []
    if lev:
        print("leverage head: " + json.dumps(lev[:6])[:600])
    return Ls, e20


ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--labels", nargs=2, default=["A", "B"])
a = ap.parse_args()
LA, eA = report(a.labels[0], json.load(open(a.a)))
LB, eB = report(a.labels[1], json.load(open(a.b)))
kA, kB = [lineup_key(L) for L in LA], [lineup_key(L) for L in LB]
print(f"\n===== OVERLAP =====\nsame lineups in the 50s: {len(set(kA) & set(kB))}; in the 11 entered: {len(set(kA[:11]) & set(kB[:11]))}")
names = set(eA) | set(eB)
moves = sorted(((5 * (eB[n] - eA[n]), n) for n in names), key=lambda t: t[0])
print("entered-20 exposure change (" + a.labels[1] + " minus " + a.labels[0] + "), biggest drops: " + ", ".join(f"{n} {d:+.0f}" for d, n in moves[:8]))
print("biggest gains: " + ", ".join(f"{n} {d:+.0f}" for d, n in moves[::-1][:8]))

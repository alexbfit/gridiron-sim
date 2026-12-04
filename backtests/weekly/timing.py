"""Build timing (2026-12-04): the 50 lineups as played each Sunday (9:30 AM build plus the day's swaps, from slate_lineups)
against the replay of the same build on what was known just before kickoff (the stored noon sim and the last sportsbook pull).
The gap is what a full rebuild at noon could be worth. -> cache/weekly/timing.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, collections
import numpy as np
from lib import *
import testbed

def select(cands, key, n=50, cap=18):
    order = np.argsort(-key, kind='mergesort'); c = cap
    while True:
        used, kept = collections.Counter(), []
        for k in order:
            if len(kept) >= n: break
            if all(used[i] < c for i in cands[k]): kept.append(int(k)); used.update(cands[k])
        if len(kept) >= n or c > 50: return kept
        c += 1

rows, detail = [], []
for W in testbed.WEEKS:
    base, pools, P, M, S, draws = load_week(W); has_field = W in BARS
    if has_field: apply_real_points(W, P); fpts = pickle.load(open(f'{OUT}/field_{W}.pkl', 'rb')); N = len(fpts); b = BARS[W]
    slate = hx.slate_of(f"DK-2026-{W:02d}-main")
    L = hx.g(f"slate_lineups?select=idx,player_ids,created_at&slate_id=eq.{slate['slate_id']}&source=eq.claude&contest=eq.gpp&order=idx&limit=60")
    played = [[str(i) for i in x['player_ids']] for x in L][:50]
    act = lambda c: sum((P[i]['act'] or 0) if i in P else 0 for i in c)
    sets = {"played": played}
    for seed, pl in sorted(pools.items()):
        T = totals(pl['cands'], draws, S); k3 = T.mean(1) + 3 * T.std(1)
        sets[f"replay_p90_s{seed}"] = pl['kept']; sets[f"replay_k3_s{seed}"] = [pl['cands'][k] for k in select(pl['cands'], k3)]
    for name, LL in sets.items():
        pts = np.array([act(c) for c in LL])
        for sub, idx in (("all50", slice(0, 50)), ("top20", slice(0, 20)), ("every_other", slice(0, 40, 2))):
            p = pts[idx]; r = dict(week=W, set=name, sub=sub, n=len(p), avg=float(p.mean()), best=float(p.max()), zeros=float(np.mean([sum(1 for i in c if (P.get(i, {}).get('act') or 0) <= 0.5 and P.get(i, {}).get('pos') != 'DST') for c in LL[idx]])))
            if has_field: r.update(gap3=float(p.max() - b['third']), n_top1=int((p >= b['top1']).sum()), n_top10=int((p >= b['top10']).sum()), beat=float(np.mean(np.searchsorted(fpts, p) / N)))
            rows.append(r)
    # who the as-played set had more / less of than the noon replay (seed 7, the ranking live that week = p90)
    ea, eb = collections.Counter(i for c in played for i in c), collections.Counter(i for c in sets["replay_p90_s7"] for i in c)
    diffs = sorted(((ea[i] - eb[i], i) for i in set(ea) | set(eb)), key=lambda x: -abs(x[0]))[:8]
    same = len(set(map(lambda c: tuple(sorted(c)), played)) & set(map(lambda c: tuple(sorted(c)), sets["replay_p90_s7"])))
    swing = sum((ea[i] - eb[i]) * ((P[i]['act'] or 0) if i in P else 0) for i in set(ea) | set(eb)) / 50
    detail.append(dict(week=W, built=str(L[0]['created_at'])[:16] if L else None, props_when=base.get('props_when'), setup=base.get('setup'), same_lineups=same, swing=swing,
                       movers=[dict(name=P[i]['name'], pos=P[i]['pos'], played=ea[i], replay=eb[i], proj=round(P[i]['proj'], 1), act=P[i]['act'], status=P[i].get('status')) for d, i in diffs if i in P]))
json.dump(dict(rows=rows, detail=detail), open(f'{OUT}/timing.json', 'w'))
def wk(name, sub, f): return {r['week']: r[f] for r in rows if r['set'] == name and r['sub'] == sub and f in r}
def avg3(kind, sub, f):
    d = collections.defaultdict(list)
    for s in testbed.SEEDS:
        for w, v in wk(f"replay_{kind}_s{s}", sub, f).items(): d[w].append(v)
    return {w: float(np.mean(v)) for w, v in d.items()}
for sub in ("all50", "top20", "every_other"):
    print(f"\n== {sub}: average points per lineup, by week")
    print("week        " + " ".join(f"{w:>6}" for w in testbed.WEEKS) + "    mean")
    pl = wk("played", sub, "avg")
    for label, d in (("as played", pl), ("noon p90 s7", wk("replay_p90_s7", sub, "avg")), ("noon p90 x3", avg3("p90", sub, "avg")), ("noon k3  x3", avg3("k3", sub, "avg"))):
        print(f"{label:11} " + " ".join(f"{d[w]:6.1f}" for w in testbed.WEEKS) + f"  {np.mean([d[w] for w in testbed.WEEKS]):6.1f}")
    for label, d in (("noon p90 seed 7", wk("replay_p90_s7", sub, "avg")), ("noon p90, 3 seeds", avg3("p90", sub, "avg")), ("noon k3, 3 seeds", avg3("k3", sub, "avg"))):
        dd = np.array([d[w] - pl[w] for w in testbed.WEEKS]); print(f"   {label:18} minus as played: {dd.mean():+5.2f} ± {dd.std(ddof=1) / len(dd) ** .5:4.2f} pts, better in {(dd > 0).sum()}/{len(dd)} weeks")
    for f, nm in (("gap3", "best lineup vs 3rd"), ("n_top1", "top-1% lineups"), ("n_top10", "top-10% lineups"), ("beat", "share of field beaten"), ("zeros", "players scoring 0 per lineup")):
        a = wk("played", sub, f); bq = avg3("p90", sub, f); ws = sorted(set(a) & set(bq)); dd = np.array([bq[w] - a[w] for w in ws])
        print(f"   {nm:28} as played {np.mean([a[w] for w in ws]):7.3f}   noon p90 (3 seeds) {np.mean([bq[w] for w in ws]):7.3f}   diff {dd.mean():+6.3f} ± {dd.std(ddof=1) / len(dd) ** .5:5.3f}  ({(dd > 0).sum()}/{len(dd)})")
print("\n== what changed between the played set and the noon replay (seed 7, p90)")
for d in detail:
    print(f"wk{d['week']:>2} saved {d['built']} | replay lines as of {d['props_when']} ({d['setup']}) | identical lineups {d['same_lineups']}/50 | points from exposure differences {-d['swing']:+.1f} per lineup for the replay")
    print("      " + "; ".join(f"{m['name']} {m['pos']} played {m['played']} / replay {m['replay']} (proj {m['proj']}, scored {m['act']})" for m in d['movers'][:5]))

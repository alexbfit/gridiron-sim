"""Duplicates (2026-12-04): how many real entries were exact copies of our lineups in the Play-Action, and how duplicated
the top of the field is. -> cache/weekly/dupes.json"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, collections
import numpy as np, pandas as pd
from lib import *
import testbed
res = []
for W in FIELD_WEEKS:
    base, pools, P, M, S, draws = load_week(W)
    d = pd.read_csv(hx.STANDINGS[W], dtype=str, low_memory=False, usecols=['Rank', 'Points', 'Lineup'])
    e = d[d.Points.notna() & d.Lineup.notna()]; pts = e.Points.astype(float).values
    keys = [frozenset(x.strip() for x in hx.lineup_names(l)) for l in e.Lineup.values]
    cnt = collections.Counter(keys); N = len(keys)
    order = np.argsort(-pts); top = lambda k: [cnt[keys[i]] for i in order[:k]]
    names = lambda c: frozenset(P[i]['name'].strip() for i in c if i in P)
    slate = hx.slate_of(f"DK-2026-{W:02d}-main")
    L = hx.g(f"slate_lineups?select=idx,player_ids&slate_id=eq.{slate['slate_id']}&source=eq.claude&contest=eq.gpp&order=idx&limit=60")
    played = [[str(i) for i in x['player_ids']] for x in L][:50]
    T = totals(pools[7]['cands'], draws, S); k3 = T.mean(1) + 3 * T.std(1); o = np.argsort(-k3)
    r = dict(week=W, entries=N, distinct=len(cnt), share_dup=float(np.mean([cnt[k] > 1 for k in keys])), max_copies=max(cnt.values()),
             top3=top(3), top20_mean=float(np.mean(top(20))), top20_dup=int(sum(c > 1 for c in top(20))), top1pct_dup=float(np.mean([c > 1 for c in top(N // 100)])), top1pct_mean=float(np.mean(top(N // 100))),
             played=[cnt.get(names(c), 0) for c in played], played_me=None,
             cand_top50=[cnt.get(names(pools[7]['cands'][k]), 0) for k in o[:50]], cand_all=float(np.mean([cnt.get(names(c), 0) > 0 for c in pools[7]['cands']])))
    res.append(r)
    pl = np.array(r['played']); c50 = np.array(r['cand_top50'])
    print(f"wk{W:>2} entries {N:,} distinct {len(cnt):,} | field entries that are copies {r['share_dup']:.1%}, most copied x{r['max_copies']} | top 3 copies {r['top3']} | top 20: {r['top20_dup']} duplicated, mean {r['top20_mean']:.1f} | top 1%: {r['top1pct_dup']:.1%} duplicated"
          f" | our 50 as played: {int((pl > 1).sum())} had other copies (max x{pl.max()}), #1-10 mean {pl[:10].mean():.1f}, #1-20 mean {pl[:20].mean():.1f} | replay top 50 by k3: {int((c50 > 0).sum())} exist in the field (max x{c50.max()})", flush=True)
json.dump(res, open(f'{OUT}/dupes.json', 'w'))
pl = np.array([x for r in res for x in r['played']]); print(f"\nall weeks: as-played lineups found in the field {np.mean(pl >= 1):.0%} (ours counts as 1 if entered), with someone else's copy {np.mean(pl > 1):.1%}, mean copies {pl.mean():.2f}")
print("top-3 lineups duplicated:", sum(c > 1 for r in res for c in r['top3']), "of", 3 * len(res), "| top-20 duplicated:", sum(r['top20_dup'] for r in res), "of", 20 * len(res))

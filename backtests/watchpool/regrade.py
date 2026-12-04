import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
WPOOL = paths.cache('watchpool')
import sys, json, glob, os

import hx, watch_pool as wp
for f in sorted(glob.glob(f'{WPOOL}/DK-2026-*-main.json')):
    d = json.load(open(f)); W = d['week']; s = hx.slate_of(d['slate_key'])
    actual = {str(r['site_player_id']): r['actual'] for r in hx.allrows(f"slate_results?select=site_player_id,actual&slate_id=eq.{s['slate_id']}")}
    st = hx.STANDINGS.get(W); scores, fpts = wp.read_standings(st) if st else (None, None)
    ours = hx.allrows(f"slate_lineups?select=idx,player_ids&slate_id=eq.{s['slate_id']}&source=eq.claude&contest=eq.gpp&order=idx")
    wp.grade_pool(d, actual, scores, fpts, entered=[L['player_ids'] for L in ours if L.get('player_ids')], source=os.path.basename(st) if st else None)
    json.dump(d, open(f, 'w'), separators=(",", ":")); open(f'{WPOOL}/report_{W}.txt', 'w').write(wp.report(d))
    g = d['graded']; print(W, g['all'], '| sunday', {k: v for k, v in (g.get('sunday_50') or {}).items()}, flush=True)

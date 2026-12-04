"""News-reader replay (2026-12-04): rebuild a Sunday with the news reader's adjustments at the applied bar
(Sunday run, confidence >= 0.7) put back in, to compare with the plain replay (no news).
Usage: newsrun.py <week> <seed> <arm>     arm: nall = boosts + cuts + sets + excludes | ncut = cuts + excludes + sets only
-> cache/weekly/var_<arm>_<week>_<seed>.pkl (via pool2.py) and news_flags_<arm>_<week>.txt"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import json, pickle, shlex, subprocess
W, SEED, ARM = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
notes = json.load(open(f'{OUT}/news_notes.json')); keys = json.load(open(f'{OUT}/slate_keys.json'))
P = pickle.load(open(f'{OUT}/pool_{W}_7.pkl', 'rb'))['players']
mine = [n for n in notes if keys.get(n['slate_id']) == f"DK-2026-{W:02d}-main" and n['run'] == 'sun' and (n['confidence'] or 0) >= 0.7 and n['adjustment'] in ('scale', 'set', 'exclude') and str(n['site_player_id']) in P]
latest = {}
for n in sorted(mine, key=lambda n: n['id']): latest[str(n['site_player_id'])] = n
flags, log = [], []
for i, n in latest.items():
    p = P[i]; base = p['proj']
    if n['adjustment'] == 'exclude': flags += ["--exclude", p['name']]; log.append(f"exclude {p['name']}"); continue
    if n['value'] is None or base <= 0: continue
    new = base * n['value'] if n['adjustment'] == 'scale' else float(n['value'])
    if ARM == 'ncut' and new >= base: continue
    flags += ["--set", f"{p['name']}={new:.2f}"]; log.append(f"{p['name']} {base:.1f} -> {new:.1f} ({n['adjustment']} {n['value']}, conf {n['confidence']}, scored {p['act']})")
open(f'{OUT}/news_flags_{ARM}_{W}.txt', 'w').write("\n".join(log) + "\n")
print(f"wk{W} {ARM}: {len(log)} adjustments", flush=True)
sys.exit(subprocess.call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pool2.py'), str(W), str(SEED), ARM] + [shlex.quote(f) for f in flags]))   # pool2 joins and re-splits its extra arguments

import sys, json, gzip, pickle, os, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
I = pd.read_csv('/mnt/project-files/data/sabersim/scrape-2026-12-15/contests_index_nfl_2026-12-07_to_12-20.csv', dtype={'contest_id': str})
I = I[(I.game_type != 'Classic') & I.is_final].sort_values('entries')
U = "https://firebasestorage.googleapis.com/v0/b/sabersimui-contests/o/dk%2Ffinal%2Fcontest_{}.json?alt=media"
def get(cid):
    out = f'lb/{cid}.pkl'
    if os.path.exists(out): return cid, 'have'
    for t in range(3):
        try:
            b = urllib.request.urlopen(U.format(cid), timeout=300).read(); break
        except Exception as e: err = e
    else: return cid, f'fail {err}'
    if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
    J = json.loads(b).get('lineups') or []
    rec = dict(pts=[l['points'] for l in J], pay=[l.get('payout') or 0 for l in J], user=[l.get('username') for l in J],
               lu=[tuple((p or '').replace('CPT', '') for p in (l.get('pids') or [])) for l in J])
    pickle.dump(rec, open(out + '.tmp', 'wb')); os.replace(out + '.tmp', out); return cid, len(J)
with ThreadPoolExecutor(6) as ex:
    for i, (cid, r) in enumerate(ex.map(get, I.contest_id)):
        if i % 25 == 0 or str(r).startswith('fail'): print(i, cid, r, flush=True)
print('done')

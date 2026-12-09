"""The live sim's own usage shares (jobs/simulate.player_params: decay .90, snap trend, bench haircut, depth chart), as of week W."""
import sys, numpy as np, functools
sys.path.insert(0, '/home/user/gridiron-sim/jobs')
import simulate as LIVE, box, info, pandas as pd
from collections import defaultdict
@functools.lru_cache(None)
def live_usage(S, W, gameday):
    ctx = box.ctx_asof(S, W, [])
    logs = ctx['logs']; gbk = {(r['team'], r['season'], r['week']): r for r in ctx['team']}
    cur = {}
    for r in sorted(logs, key=lambda r: (r['season'], r['week'])): cur[r['player_id']] = r['team']
    s = pd.concat([info.snaps(S - 1), info.snaps(S)]); s = s[(s.season < S) | (s.week < W)]
    snaps = {(g, int(a), int(b)): (None, float(p)) for g, a, b, p in zip(s.gsis, s.season, s.week, s.offense_pct) if g == g}
    inf = info.week_info(S, W, gameday)
    depth = {g: (v['dpos'], v['depth']) for g, v in inf.items() if isinstance(v, dict) and 'depth' in v}
    pp = LIVE.player_params(logs, gbk, S, cur, snaps=snaps, depth=depth)
    return {pid: (v['tgt_share'], v['carry_share']) for pid, v in pp.items()}
if __name__ == '__main__':
    u = live_usage(2026, 10, '2026-11-08')
    print(len(u)); print(sorted(u.items(), key=lambda kv: -kv[1][0])[:8])

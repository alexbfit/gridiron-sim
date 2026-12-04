"""Backfill: the watch pool as it would have been built before kickoff, 2026 week W. -> wpool/DK-2026-WW-main.json (graded)"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
WPOOL = paths.cache('watchpool')
import sys, json, shlex, shutil, time, os, datetime as dt

import hx, build_lineups as bl, ext_projections as xp, watch_pool as wp
W = int(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 1000; KEY = f"DK-2026-{W:02d}-main"
OUT = WPOOL; t0 = time.time()
slate0 = hx.slate_of(KEY); rest = hx.HistRest(slate0)
flags, info = xp.choose(rest, KEY, out_dir=OUT)
pf = f"{OUT}/ext_{W}.csv"
if info.get("file"): shutil.copy(info["file"], pf); flags = flags.replace(info["file"], pf)
base = bl.parse_args(shlex.split(wp.SUNDAY_FLAGS + " --slate-key " + KEY + " " + flags))
client = bl.get_client()
slate, rows, ext, own_model, matrix = bl.load_board(client, KEY)
lineups, players, arms = wp.build_pool(base, slate, rows, ext, own_model, matrix, n=N, seed=7)
doc = {"slate_key": KEY, "season": 2026, "week": W, "built_at": dt.datetime.now(dt.timezone.utc).isoformat(), "kickoff": None, "built_before_kickoff": False, "backfill": True,
       "setup": info.get("setup"), "props_as_of": rest.when, "flags": wp.SUNDAY_FLAGS + " " + flags, "rank_key": "k3", "n": len(lineups), "arms": arms,
       "players": wp.used_players(players, lineups), "lineups": lineups, "graded": None}
actual = {str(r['site_player_id']): r['actual'] for r in hx.allrows(f"slate_results?select=site_player_id,actual&slate_id=eq.{slate['slate_id']}")}
st = hx.STANDINGS.get(W)
scores, fpts = wp.read_standings(st) if st else (None, None)
ours = hx.allrows(f"slate_lineups?select=idx,player_ids&slate_id=eq.{slate['slate_id']}&source=eq.claude&contest=eq.gpp&order=idx")
wp.grade_pool(doc, actual, scores, fpts, entered=[L['player_ids'] for L in ours if L.get('player_ids')], source=os.path.basename(st) if st else None)
json.dump(doc, open(f"{OUT}/{KEY}.json", "w"), separators=(",", ":"))
print(wp.report(doc)); print(f"[{time.time()-t0:.0f}s]", flush=True)
